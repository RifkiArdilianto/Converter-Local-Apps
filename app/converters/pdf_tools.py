"""Offline PDF manipulation, compression, and conversion utilities."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import cv2
import fitz  # PyMuPDF
import numpy as np
from PIL import Image, ImageOps
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas


def parse_page_range(spec: str, total_pages: int) -> list[int]:
    """Parse 1-based page range string like '1-3,5' into 0-based sorted indices."""
    if not spec or not spec.strip():
        return list(range(total_pages))
    indices: list[int] = []
    seen: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a_str, b_str = part.split("-", 1)
            start = max(1, int(a_str.strip()))
            end = min(total_pages, int(b_str.strip()))
            if start <= end:
                for p in range(start - 1, end):
                    if p not in seen:
                        seen.add(p)
                        indices.append(p)
        else:
            p = int(part) - 1
            if 0 <= p < total_pages and p not in seen:
                seen.add(p)
                indices.append(p)
    return indices


def images_to_pdf(
    files: list[tuple[str, bytes]],
    page_mode: str = "auto",
) -> tuple[str, bytes, str]:
    """Combine one or more images into a single PDF."""
    if not files:
        raise ValueError("Tidak ada file gambar yang dikirim.")

    doc = fitz.open()
    for _, data in files:
        with Image.open(io.BytesIO(data)) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            if img.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                if "A" in img.getbands():
                    bg.paste(img, mask=img.split()[-1])
                else:
                    bg.paste(img)
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")

            img_buf = io.BytesIO()
            img.save(img_buf, format="JPEG", quality=92, optimize=True)
            img_bytes = img_buf.getvalue()
            w, h = img.size

        if page_mode == "a4":
            pw, ph = (595, 842) if h >= w else (842, 595)
            page = doc.new_page(width=pw, height=ph)
            margin = 24
            avail_w = pw - 2 * margin
            avail_h = ph - 2 * margin
            ratio = min(avail_w / w, avail_h / h)
            draw_w = w * ratio
            draw_h = h * ratio
            x0 = (pw - draw_w) / 2
            y0 = (ph - draw_h) / 2
            page.insert_image(fitz.Rect(x0, y0, x0 + draw_w, y0 + draw_h), stream=img_bytes)
        else:
            page = doc.new_page(width=w, height=h)
            page.insert_image(fitz.Rect(0, 0, w, h), stream=img_bytes)

    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    out_name = f"{Path(files[0][0]).stem}.pdf" if len(files) == 1 else "gabungan_foto.pdf"
    return out_name, out_bytes, "application/pdf"


def pdf_to_images(
    pdf_bytes: bytes,
    filename: str,
    target_ext: str = "png",
    dpi: int = 150,
    quality: int = 90,
) -> tuple[str, bytes, str]:
    """Render PDF pages to images (JPG, PNG, WebP). Single image or ZIP."""
    ext = target_ext.lower().lstrip(".")
    pil_fmt = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}.get(ext)
    if not pil_fmt:
        raise ValueError(f"Format gambar tidak didukung: {target_ext}")

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    zoom = max(72, min(300, int(dpi))) / 72.0
    mat = fitz.Matrix(zoom, zoom)

    rendered: list[tuple[str, bytes]] = []
    stem = Path(filename).stem
    for idx, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        buf = io.BytesIO()
        save_kw = {"quality": quality, "optimize": True} if pil_fmt in ("JPEG", "WEBP") else {"optimize": True}
        img.save(buf, format=pil_fmt, **save_kw)
        rendered.append((f"{stem}_page_{idx}.{ext}", buf.getvalue()))
    doc.close()

    if len(rendered) == 1:
        media = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}"
        return rendered[0][0], rendered[0][1], media

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in rendered:
            zf.writestr(name, data)
    return f"{stem}_{ext}.zip", zip_buf.getvalue(), "application/zip"


def compress_pdf(
    pdf_bytes: bytes,
    filename: str,
    scale: int = 50,
) -> tuple[str, bytes, str]:
    """
    Compress PDF with adjustable scale (10 = maximum compression/smallest size,
    95 = light compression/highest quality).
    Re-encodes embedded images and deflates streams offline using PyMuPDF.
    """
    scale = max(10, min(95, int(scale)))
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    # Map scale (10..95) -> JPEG quality (22..90) and max image edge (700..2600 px)
    jpeg_quality = int(20 + (scale / 100.0) * 72)
    max_dim = int(650 + (scale / 100.0) * 2000)

    processed_xrefs: set[int] = set()
    for page in doc:
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref in processed_xrefs:
                continue
            processed_xrefs.add(xref)
            try:
                base = doc.extract_image(xref)
                raw = base.get("image")
                if not raw:
                    continue
                with Image.open(io.BytesIO(raw)) as pil_img:
                    if pil_img.mode in ("RGBA", "LA", "P"):
                        bg = Image.new("RGB", pil_img.size, (255, 255, 255))
                        if pil_img.mode == "P":
                            pil_img = pil_img.convert("RGBA")
                        if "A" in pil_img.getbands():
                            bg.paste(pil_img, mask=pil_img.split()[-1])
                        else:
                            bg.paste(pil_img)
                        pil_img = bg
                    elif pil_img.mode != "RGB":
                        pil_img = pil_img.convert("RGB")

                    if max(pil_img.width, pil_img.height) > max_dim:
                        pil_img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

                    out_img = io.BytesIO()
                    pil_img.save(out_img, format="JPEG", quality=jpeg_quality, optimize=True)
                    new_bytes = out_img.getvalue()
                    if len(new_bytes) < len(raw):
                        page.replace_image(xref, stream=new_bytes)
            except Exception:
                continue

    out_bytes = doc.tobytes(
        garbage=4,
        deflate=True,
        deflate_images=True,
        deflate_fonts=True,
        clean=True,
    )
    doc.close()

    # Fallback if recompressed version wasn't smaller (e.g. pure vector/text PDF)
    if len(out_bytes) > len(pdf_bytes):
        doc2 = fitz.open(stream=pdf_bytes, filetype="pdf")
        alt_bytes = doc2.tobytes(garbage=4, deflate=True, clean=True)
        doc2.close()
        out_bytes = alt_bytes if len(alt_bytes) <= len(pdf_bytes) else pdf_bytes

    stem = Path(filename).stem
    return f"{stem}_compressed.pdf", out_bytes, "application/pdf"


def merge_pdfs(files: list[tuple[str, bytes]]) -> tuple[str, bytes, str]:
    """Merge multiple PDF files into one."""
    if len(files) < 2:
        raise ValueError("Pilih minimal 2 file PDF untuk digabungkan.")
    merged = fitz.open()
    for _, data in files:
        src = fitz.open(stream=data, filetype="pdf")
        merged.insert_pdf(src)
        src.close()
    out_bytes = merged.tobytes(garbage=3, deflate=True)
    merged.close()
    return "gabungan.pdf", out_bytes, "application/pdf"


def split_pdf(
    pdf_bytes: bytes,
    filename: str,
    page_range: str = "",
) -> tuple[str, bytes, str]:
    """Extract specific page range as PDF, or split all pages into a ZIP."""
    src = fitz.open(stream=pdf_bytes, filetype="pdf")
    total = len(src)
    stem = Path(filename).stem

    if page_range and page_range.strip():
        indices = parse_page_range(page_range, total)
        if not indices:
            src.close()
            raise ValueError("Rentang halaman tidak valid.")
        out_doc = fitz.open()
        for idx in indices:
            out_doc.insert_pdf(src, from_page=idx, to_page=idx)
        out_bytes = out_doc.tobytes(garbage=3, deflate=True)
        out_doc.close()
        src.close()
        return f"{stem}_extracted.pdf", out_bytes, "application/pdf"

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx in range(total):
            one = fitz.open()
            one.insert_pdf(src, from_page=idx, to_page=idx)
            zf.writestr(f"{stem}_page_{idx + 1}.pdf", one.tobytes(garbage=2, deflate=True))
            one.close()
    src.close()
    return f"{stem}_split.zip", zip_buf.getvalue(), "application/zip"


def rotate_pdf(
    pdf_bytes: bytes,
    filename: str,
    angle: int = 90,
    page_range: str = "",
) -> tuple[str, bytes, str]:
    """Rotate selected or all pages of a PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    indices = parse_page_range(page_range, len(doc))
    for idx in indices:
        page = doc[idx]
        page.set_rotation((page.rotation + angle) % 360)
    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return f"{Path(filename).stem}_rotated.pdf", out_bytes, "application/pdf"


def delete_pdf_pages(
    pdf_bytes: bytes,
    filename: str,
    page_range: str,
) -> tuple[str, bytes, str]:
    """Delete specified pages from a PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    indices = parse_page_range(page_range, len(doc))
    if not indices or len(indices) >= len(doc):
        doc.close()
        raise ValueError("Rentang halaman yang dihapus tidak valid atau menghapus seluruh dokumen.")
    for idx in sorted(indices, reverse=True):
        doc.delete_page(idx)
    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return f"{Path(filename).stem}_edited.pdf", out_bytes, "application/pdf"


def watermark_pdf(
    pdf_bytes: bytes,
    filename: str,
    text: str = "CONFIDENTIAL",
) -> tuple[str, bytes, str]:
    """Stamp a diagonal watermark text onto every page."""
    wm_text = (text or "CONFIDENTIAL").strip()
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    for page in doc:
        rect = page.rect
        font_size = max(24, min(64, int(rect.width / 10)))
        tw = fitz.TextWriter(rect)
        center = fitz.Point(rect.width * 0.15, rect.height * 0.62)
        tw.append(center, wm_text, fontsize=font_size)
        tw.write_text(page, color=(0.75, 0.08, 0.08), opacity=0.25, morph=(center, fitz.Matrix(-35)))
    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return f"{Path(filename).stem}_watermark.pdf", out_bytes, "application/pdf"


def protect_pdf(
    pdf_bytes: bytes,
    filename: str,
    password: str,
) -> tuple[str, bytes, str]:
    """Encrypt PDF with a password."""
    if not password:
        raise ValueError("Password tidak boleh kosong.")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    out_bytes = doc.tobytes(
        encryption=fitz.PDF_ENCRYPT_AES_256,
        user_pw=password,
        owner_pw=password,
        permissions=fitz.PDF_PERM_PRINT | fitz.PDF_PERM_COPY,
    )
    doc.close()
    return f"{Path(filename).stem}_protected.pdf", out_bytes, "application/pdf"


def unlock_pdf(
    pdf_bytes: bytes,
    filename: str,
    password: str,
) -> tuple[str, bytes, str]:
    """Remove password protection from an encrypted PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    if doc.needs_pass:
        if not doc.authenticate(password or ""):
            doc.close()
            raise ValueError("Password salah atau tidak dapat membuka PDF.")
    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return f"{Path(filename).stem}_unlocked.pdf", out_bytes, "application/pdf"


def pdf_to_txt(pdf_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Extract all text from a PDF into a .txt file."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    parts = [page.get_text("text") for page in doc]
    doc.close()
    text = "\n\n--- Halaman Berikutnya ---\n\n".join(parts)
    return f"{Path(filename).stem}.txt", text.encode("utf-8"), "text/plain; charset=utf-8"


def txt_to_pdf(txt_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Convert plain text (.txt) into a formatted A4 PDF."""
    text = txt_bytes.decode("utf-8", errors="replace")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    margin_x = 48
    margin_y = 54
    max_width = width - 2 * margin_x
    font_name = "Helvetica"
    font_size = 10.5
    line_height = 15

    c.setFont(font_name, font_size)
    y = height - margin_y

    for raw_line in text.splitlines():
        if not raw_line.strip():
            y -= line_height
            if y < margin_y:
                c.showPage()
                c.setFont(font_name, font_size)
                y = height - margin_y
            continue

        words = raw_line.split(" ")
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip() if current else word
            if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
                current = candidate
            else:
                c.drawString(margin_x, y, current)
                y -= line_height
                if y < margin_y:
                    c.showPage()
                    c.setFont(font_name, font_size)
                    y = height - margin_y
                current = word
        if current:
            c.drawString(margin_x, y, current)
            y -= line_height
            if y < margin_y:
                c.showPage()
                c.setFont(font_name, font_size)
                y = height - margin_y

    c.save()
    return f"{Path(filename).stem}.pdf", buf.getvalue(), "application/pdf"


def enhance_pdf_hd(
    pdf_bytes: bytes,
    filename: str,
    dpi: int = 240,
    sharpen_level: int = 60,
) -> tuple[str, bytes, str]:
    """Enhance/sharpen scanned or blurry PDF pages to crisp HD PDF."""
    src = fitz.open(stream=pdf_bytes, filetype="pdf")
    out_doc = fitz.open()
    zoom = max(150, min(300, int(dpi))) / 72.0
    mat = fitz.Matrix(zoom, zoom)
    amount = max(0.0, min(1.8, (sharpen_level / 100.0) * 1.5))

    for page in src:
        pix = page.get_pixmap(matrix=mat, alpha=False)
        rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        cleaned = cv2.bilateralFilter(bgr, d=5, sigmaColor=30, sigmaSpace=30)
        if amount > 0:
            blurred = cv2.GaussianBlur(cleaned, (0, 0), sigmaX=1.2)
            cleaned = cv2.addWeighted(cleaned, 1.0 + amount, blurred, -amount, 0)
        hd_rgb = cv2.cvtColor(cleaned, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(hd_rgb)
        img_buf = io.BytesIO()
        pil_img.save(img_buf, format="JPEG", quality=93, optimize=True)

        rect = page.rect
        new_page = out_doc.new_page(width=rect.width, height=rect.height)
        new_page.insert_image(rect, stream=img_buf.getvalue())

    out_bytes = out_doc.tobytes(garbage=3, deflate=True)
    out_doc.close()
    src.close()
    return f"{Path(filename).stem}_HD.pdf", out_bytes, "application/pdf"
