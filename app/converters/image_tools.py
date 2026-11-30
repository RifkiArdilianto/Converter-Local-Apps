"""Offline image-to-image conversion and manipulation utilities."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps


SUPPORTED_IMAGE_FORMATS = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "bmp": "BMP",
    "tiff": "TIFF",
    "tif": "TIFF",
    "gif": "GIF",
    "ico": "ICO",
}


def _prepare_for_format(img: Image.Image, pil_format: str) -> Image.Image:
    """Ensure image mode is compatible with the target PIL format."""
    img = ImageOps.exif_transpose(img)
    if pil_format in ("JPEG", "BMP"):
        if img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            if "A" in img.getbands():
                background.paste(img, mask=img.split()[-1])
            else:
                background.paste(img)
            return background
        if img.mode != "RGB":
            return img.convert("RGB")
    elif pil_format == "ICO":
        if img.mode != "RGBA":
            img = img.convert("RGBA")
        # ICO works best at <= 256x256
        if img.width > 256 or img.height > 256:
            img.thumbnail((256, 256), Image.Resampling.LANCZOS)
    elif pil_format == "GIF":
        if img.mode not in ("P", "L", "RGB", "RGBA"):
            img = img.convert("RGBA")
    return img


def convert_single_image(
    data: bytes,
    filename: str,
    target_ext: str,
    quality: int = 90,
    scale_percent: int = 100,
    grayscale: bool = False,
    rotate_deg: int = 0,
    flip_mode: str = "none",
) -> tuple[str, bytes, str]:
    """Convert a single image and return (out_filename, out_bytes, media_type)."""
    ext = target_ext.lower().lstrip(".")
    if ext not in SUPPORTED_IMAGE_FORMATS:
        raise ValueError(f"Format target tidak didukung: {target_ext}")

    pil_format = SUPPORTED_IMAGE_FORMATS[ext]
    with Image.open(io.BytesIO(data)) as raw_img:
        img = ImageOps.exif_transpose(raw_img)

        if rotate_deg in (90, 180, 270):
            img = img.rotate(-rotate_deg, expand=True)

        if flip_mode == "horizontal":
            img = ImageOps.mirror(img)
        elif flip_mode == "vertical":
            img = ImageOps.flip(img)

        if scale_percent and 10 <= scale_percent < 100:
            new_w = max(1, int(img.width * scale_percent / 100))
            new_h = max(1, int(img.height * scale_percent / 100))
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        if grayscale:
            if "A" in img.getbands():
                alpha = img.split()[-1]
                gray = img.convert("L").convert("RGBA")
                gray.putalpha(alpha)
                img = gray
            else:
                img = img.convert("L")

        img = _prepare_for_format(img, pil_format)

        buf = io.BytesIO()
        save_kwargs: dict = {}
        if pil_format in ("JPEG", "WEBP"):
            save_kwargs["quality"] = max(5, min(100, int(quality)))
            if pil_format == "JPEG":
                save_kwargs["optimize"] = True
        elif pil_format == "PNG":
            save_kwargs["optimize"] = True
        elif pil_format == "ICO":
            save_kwargs["sizes"] = [(min(256, img.width), min(256, img.height))]

        img.save(buf, format=pil_format, **save_kwargs)

    stem = Path(filename).stem
    out_name = f"{stem}.{ext}"
    media_type = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
    return out_name, buf.getvalue(), media_type


def convert_images_batch(
    files: list[tuple[str, bytes]],
    target_ext: str,
    quality: int = 90,
    scale_percent: int = 100,
    grayscale: bool = False,
    rotate_deg: int = 0,
    flip_mode: str = "none",
) -> tuple[str, bytes, str]:
    """Convert one or multiple images. Returns single file or ZIP archive."""
    if len(files) == 1:
        name, data = files[0]
        return convert_single_image(
            data=data,
            filename=name,
            target_ext=target_ext,
            quality=quality,
            scale_percent=scale_percent,
            grayscale=grayscale,
            rotate_deg=rotate_deg,
            flip_mode=flip_mode,
        )

    zip_buf = io.BytesIO()
    used_names: dict[str, int] = {}
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files:
            out_name, out_bytes, _ = convert_single_image(
                data=data,
                filename=name,
                target_ext=target_ext,
                quality=quality,
                scale_percent=scale_percent,
                grayscale=grayscale,
                rotate_deg=rotate_deg,
                flip_mode=flip_mode,
            )
            count = used_names.get(out_name, 0)
            used_names[out_name] = count + 1
            if count > 0:
                p = Path(out_name)
                out_name = f"{p.stem}_{count}{p.suffix}"
            zf.writestr(out_name, out_bytes)

    return f"converted_{target_ext.lower()}.zip", zip_buf.getvalue(), "application/zip"


def _enhance_bgr_hd(
    bgr: np.ndarray,
    upscale: int = 2,
    sharpen_level: int = 55,
) -> np.ndarray:
    """Denoise, upscale (Lanczos4), and apply unsharp-mask sharpening to a BGR image."""
    scale = max(1, min(4, int(upscale)))
    h, w = bgr.shape[:2]
    # Cap max edge at 6000px to keep memory usage safe on laptops
    max_edge = max(w * scale, h * scale)
    if max_edge > 6000:
        eff_scale = 6000.0 / max(w, h)
    else:
        eff_scale = float(scale)

    cleaned = cv2.bilateralFilter(bgr, d=5, sigmaColor=35, sigmaSpace=35)
    if eff_scale > 1.01:
        new_w = max(1, int(w * eff_scale))
        new_h = max(1, int(h * eff_scale))
        up = cv2.resize(cleaned, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    else:
        up = cleaned

    amount = max(0.0, min(1.8, (sharpen_level / 100.0) * 1.6))
    if amount > 0:
        blurred = cv2.GaussianBlur(up, (0, 0), sigmaX=1.4)
        up = cv2.addWeighted(up, 1.0 + amount, blurred, -amount, 0)
    return up


def enhance_images_hd(
    files: list[tuple[str, bytes]],
    upscale: int = 2,
    sharpen_level: int = 55,
) -> tuple[str, bytes, str]:
    """Upscale and sharpen one or multiple images to HD."""
    outputs: list[tuple[str, bytes, str]] = []
    for name, data in files:
        with Image.open(io.BytesIO(data)) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            if img.mode != "RGB":
                img = img.convert("RGB")
            rgb = np.array(img)
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        hd_bgr = _enhance_bgr_hd(bgr, upscale=upscale, sharpen_level=sharpen_level)
        hd_rgb = cv2.cvtColor(hd_bgr, cv2.COLOR_BGR2RGB)
        out_img = Image.fromarray(hd_rgb)
        buf = io.BytesIO()
        out_img.save(buf, format="PNG", optimize=True)
        out_name = f"{Path(name).stem}_HD.png"
        outputs.append((out_name, buf.getvalue(), "image/png"))

    if len(outputs) == 1:
        return outputs[0]

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for out_name, out_bytes, _ in outputs:
            zf.writestr(out_name, out_bytes)
    return "foto_HD.zip", zip_buf.getvalue(), "application/zip"
