"""FastAPI server for 100% offline local Document & Image Converter."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image

from .converters.doc_tools import (
    convert_document_cross,
    doc_to_images_any,
    docx_to_images,
    docx_to_pdf,
    docx_to_txt,
    images_to_docx,
    pdf_to_docx,
    txt_to_docx,
)
from .converters.image_tools import convert_images_batch, enhance_images_hd
from .converters.pdf_tools import (
    compress_pdf,
    delete_pdf_pages,
    enhance_pdf_hd,
    images_to_pdf,
    merge_pdfs,
    pdf_to_images,
    pdf_to_txt,
    protect_pdf,
    rotate_pdf,
    split_pdf,
    txt_to_pdf,
    unlock_pdf,
    watermark_pdf,
)


if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    ROOT_DIR = Path(sys._MEIPASS)
    STATIC_DIR = ROOT_DIR / "app" / "static"
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent
    STATIC_DIR = Path(__file__).resolve().parent / "static"

CONFIG_FILE = ROOT_DIR / "app.config.json"
USER_DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "DocumentConverter"
USER_BRANDING_FILE = USER_DATA_DIR / "branding.json"
USER_LOGO_PNG = USER_DATA_DIR / "custom_logo.png"
USER_LOGO_ICO = USER_DATA_DIR / "custom_logo.ico"

app = FastAPI(title="ARDTZYY CONVERTER // Offline Document Converter", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _load_default_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "app_name": "ARDTZYY CONVERTER",
        "exe_name": "ARDTZYY-Converter",
        "subtitle": "100% LOKAL & OFFLINE // DATA TIDAK KELUAR DARI LAPTOP",
    }


def _get_branding() -> dict:
    cfg = _load_default_config()
    if USER_BRANDING_FILE.exists():
        try:
            saved = json.loads(USER_BRANDING_FILE.read_text(encoding="utf-8"))
            cfg.update({k: v for k, v in saved.items() if v})
        except Exception:
            pass
    has_custom_logo = USER_LOGO_PNG.exists()
    return {
        "app_name": cfg.get("app_name", "ARDTZYY CONVERTER"),
        "subtitle": cfg.get("subtitle", "100% LOKAL & OFFLINE // DATA TIDAK KELUAR DARI LAPTOP"),
        "has_custom_logo": has_custom_logo,
    }


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "mode": "offline-local"}


@app.get("/api/branding")
async def get_branding() -> dict:
    return _get_branding()


@app.get("/api/branding/logo")
async def get_branding_logo() -> FileResponse:
    if USER_LOGO_PNG.exists():
        return FileResponse(USER_LOGO_PNG, media_type="image/png")
    return FileResponse(STATIC_DIR / "logo.png", media_type="image/png")


@app.post("/api/branding")
async def update_branding(
    app_name: str = Form(""),
    subtitle: str = Form(""),
    reset: bool = Form(False),
    logo: Optional[UploadFile] = File(None),
) -> dict:
    if reset:
        for p in (USER_BRANDING_FILE, USER_LOGO_PNG, USER_LOGO_ICO):
            if p.exists():
                p.unlink()
        return _get_branding()

    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    current = _get_branding()
    new_name = app_name.strip() or current["app_name"]
    new_sub = subtitle.strip() or current["subtitle"]
    USER_BRANDING_FILE.write_text(
        json.dumps({"app_name": new_name, "subtitle": new_sub}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if logo is not None and logo.filename:
        raw = await logo.read()
        with Image.open(io.BytesIO(raw)) as im:
            rgba = im.convert("RGBA")
            rgba.save(USER_LOGO_PNG, format="PNG")
            rgba.resize((256, 256), Image.Resampling.LANCZOS).save(
                USER_LOGO_ICO,
                format="ICO",
                sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
            )

    return _get_branding()


@app.post("/api/install-shortcut")
async def install_start_menu_shortcut() -> dict[str, str]:
    """Create or update Windows Start Menu shortcut using current branding name & logo."""
    branding = _get_branding()
    safe_name = "".join(c for c in branding["app_name"] if c not in '<>:"/\\|?*').strip() or "Document Converter"
    ico_path = USER_LOGO_ICO if USER_LOGO_ICO.exists() else (STATIC_DIR / "logo.ico")

    if getattr(sys, "frozen", False):
        target_path = sys.executable
        work_dir = str(Path(sys.executable).parent)
        args = ""
    else:
        exe_candidate = ROOT_DIR / "dist" / "ARDTZYY-Converter.exe"
        if exe_candidate.exists():
            target_path = str(exe_candidate)
            work_dir = str(exe_candidate.parent)
            args = ""
        else:
            target_path = sys.executable
            work_dir = str(ROOT_DIR)
            args = f'"{ROOT_DIR / "run_app.py"}"'

    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        raise HTTPException(status_code=400, detail="Folder APPDATA Windows tidak ditemukan.")

    lnk_path = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / f"{safe_name}.lnk"
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$lnk = $ws.CreateShortcut('{str(lnk_path)}'); "
        f"$lnk.TargetPath = '{target_path}'; "
        f"$lnk.WorkingDirectory = '{work_dir}'; "
        f"$lnk.Arguments = '{args}'; "
        f"$lnk.IconLocation = '{str(ico_path)}'; "
        f"$lnk.Description = '{safe_name} - Offline Document Converter'; "
        "$lnk.Save()"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal membuat shortcut: {exc}") from exc

    return {"status": "ok", "shortcut": str(lnk_path), "app_name": safe_name}


@app.post("/api/convert")
async def convert_endpoint(
    tool_id: str = Form(...),
    files: list[UploadFile] = File(...),
    quality: int = Form(90),
    scale: int = Form(50),
    resize_percent: int = Form(100),
    dpi: int = Form(150),
    grayscale: bool = Form(False),
    rotate_deg: int = Form(0),
    flip_mode: str = Form("none"),
    page_mode: str = Form("auto"),
    page_range: str = Form(""),
    watermark_text: str = Form("CONFIDENTIAL"),
    password: str = Form(""),
    upscale: int = Form(2),
    sharpen: int = Form(55),
    target_format: Optional[str] = Form(None),
) -> Response:
    """Unified offline conversion endpoint for all tool cards."""
    if not files:
        raise HTTPException(status_code=400, detail="Minimal 1 file harus diunggah.")

    loaded: list[tuple[str, bytes]] = []
    total_input_size = 0
    for f in files:
        content = await f.read()
        total_input_size += len(content)
        loaded.append((f.filename or "file", content))

    first_name, first_bytes = loaded[0]

    try:
        img_exts = {"jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif", "ico"}
        doc_exts = {"pdf", "docx", "pptx", "xlsx", "txt", "html", "md", "rtf"}

        # Dynamic <src>-to-<dst> matrix matching
        if "-to-" in tool_id and tool_id not in ("img-to-pdf", "merge-img-to-pdf", "img-to-docx", "merge-img-to-docx"):
            src_part, dst_part = tool_id.split("-to-", 1)
            if src_part in img_exts and dst_part in img_exts:
                out_name, out_bytes, media_type = convert_images_batch(
                    loaded,
                    target_ext=dst_part,
                    quality=quality,
                    scale_percent=resize_percent,
                    grayscale=grayscale,
                    rotate_deg=rotate_deg,
                    flip_mode=flip_mode,
                )
            elif src_part in doc_exts and dst_part in {"jpg", "jpeg", "png", "webp"}:
                out_name, out_bytes, media_type = doc_to_images_any(
                    first_bytes,
                    first_name,
                    src_ext=src_part,
                    target_ext=dst_part,
                    dpi=dpi,
                )
            elif src_part in doc_exts and dst_part in doc_exts:
                out_name, out_bytes, media_type = convert_document_cross(
                    first_bytes,
                    first_name,
                    src_ext=src_part,
                    dst_ext=dst_part,
                )
            else:
                raise HTTPException(status_code=404, detail=f"Tool tidak dikenal: {tool_id}")

        elif tool_id == "img-hd":
            out_name, out_bytes, media_type = enhance_images_hd(loaded, upscale=upscale, sharpen_level=sharpen)
        elif tool_id in ("img-compress", "img-resize", "img-grayscale", "img-rotate"):
            ext = (target_format or Path(first_name).suffix.lstrip(".") or "jpg").lower()
            if ext not in ("jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif", "ico"):
                ext = "jpg"
            out_name, out_bytes, media_type = convert_images_batch(
                loaded,
                target_ext=ext,
                quality=quality if tool_id == "img-compress" else 92,
                scale_percent=resize_percent if tool_id == "img-resize" else 100,
                grayscale=True if tool_id == "img-grayscale" else grayscale,
                rotate_deg=rotate_deg if tool_id == "img-rotate" else 0,
                flip_mode=flip_mode,
            )

        # 2. Image -> Document
        elif tool_id in ("img-to-pdf", "merge-img-to-pdf"):
            out_name, out_bytes, media_type = images_to_pdf(loaded, page_mode=page_mode)
        elif tool_id in ("img-to-docx", "merge-img-to-docx"):
            out_name, out_bytes, media_type = images_to_docx(loaded)

        # 3. Document -> Image
        elif tool_id == "pdf-to-jpg":
            out_name, out_bytes, media_type = pdf_to_images(first_bytes, first_name, "jpg", dpi=dpi, quality=quality)
        elif tool_id == "pdf-to-png":
            out_name, out_bytes, media_type = pdf_to_images(first_bytes, first_name, "png", dpi=dpi, quality=quality)
        elif tool_id == "pdf-to-webp":
            out_name, out_bytes, media_type = pdf_to_images(first_bytes, first_name, "webp", dpi=dpi, quality=quality)
        elif tool_id == "docx-to-png":
            out_name, out_bytes, media_type = docx_to_images(first_bytes, first_name, "png", dpi=dpi)
        elif tool_id == "docx-to-jpg":
            out_name, out_bytes, media_type = docx_to_images(first_bytes, first_name, "jpg", dpi=dpi)

        # 4. Document -> Document & PDF Tools
        elif tool_id == "compress-pdf":
            out_name, out_bytes, media_type = compress_pdf(first_bytes, first_name, scale=scale)
        elif tool_id == "pdf-hd":
            out_name, out_bytes, media_type = enhance_pdf_hd(first_bytes, first_name, dpi=dpi, sharpen_level=sharpen)
        elif tool_id == "merge-pdf":
            out_name, out_bytes, media_type = merge_pdfs(loaded)
        elif tool_id == "split-pdf":
            out_name, out_bytes, media_type = split_pdf(first_bytes, first_name, page_range=page_range)
        elif tool_id == "rotate-pdf":
            out_name, out_bytes, media_type = rotate_pdf(first_bytes, first_name, angle=rotate_deg or 90, page_range=page_range)
        elif tool_id == "delete-pdf-pages":
            out_name, out_bytes, media_type = delete_pdf_pages(first_bytes, first_name, page_range=page_range)
        elif tool_id == "watermark-pdf":
            out_name, out_bytes, media_type = watermark_pdf(first_bytes, first_name, text=watermark_text)
        elif tool_id == "protect-pdf":
            out_name, out_bytes, media_type = protect_pdf(first_bytes, first_name, password=password)
        elif tool_id == "unlock-pdf":
            out_name, out_bytes, media_type = unlock_pdf(first_bytes, first_name, password=password)
        elif tool_id == "pdf-to-docx":
            out_name, out_bytes, media_type = pdf_to_docx(first_bytes, first_name)
        elif tool_id == "docx-to-pdf":
            out_name, out_bytes, media_type = docx_to_pdf(first_bytes, first_name)
        elif tool_id == "pdf-to-txt":
            out_name, out_bytes, media_type = pdf_to_txt(first_bytes, first_name)
        elif tool_id == "txt-to-pdf":
            out_name, out_bytes, media_type = txt_to_pdf(first_bytes, first_name)
        elif tool_id == "docx-to-txt":
            out_name, out_bytes, media_type = docx_to_txt(first_bytes, first_name)
        elif tool_id == "txt-to-docx":
            out_name, out_bytes, media_type = txt_to_docx(first_bytes, first_name)
        else:
            raise HTTPException(status_code=404, detail=f"Tool tidak dikenal: {tool_id}")

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    encoded_name = urllib.parse.quote(out_name)
    headers = {
        "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}",
        "X-Original-Size": str(total_input_size),
        "X-Output-Size": str(len(out_bytes)),
        "X-Output-Filename": encoded_name,
    }
    return Response(content=out_bytes, media_type=media_type, headers=headers)
