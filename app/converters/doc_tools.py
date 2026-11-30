"""Offline DOCX/TXT conversion utilities with LibreOffice/Word COM + pure-Python fallback."""

from __future__ import annotations

import html as html_lib
import io
import os
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

from docx import Document
from docx.shared import Inches
from openpyxl import Workbook, load_workbook
from pdf2docx import Converter as Pdf2DocxConverter
from PIL import Image, ImageOps
from pptx import Presentation
from pptx.util import Inches as PptxInches, Pt as PptxPt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .pdf_tools import pdf_to_images


DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PPTX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _find_libreoffice() -> str | None:
    """Locate soffice.exe if LibreOffice is installed locally."""
    in_path = shutil.which("soffice")
    if in_path:
        return in_path
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def _try_libreoffice_to_pdf(docx_path: Path, out_dir: Path) -> Path | None:
    soffice = _find_libreoffice()
    if not soffice:
        return None
    try:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(docx_path)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
        )
        pdf_path = out_dir / f"{docx_path.stem}.pdf"
        return pdf_path if pdf_path.exists() else None
    except Exception:
        return None


def _try_word_com_to_pdf(docx_path: Path, pdf_path: Path) -> bool:
    """Use local Microsoft Word COM automation on Windows if installed."""
    ps_script = (
        "$ErrorActionPreference = 'Stop'; "
        "$word = $null; $doc = $null; "
        "try { "
        "$word = New-Object -ComObject Word.Application; "
        "$word.Visible = $false; "
        f"$doc = $word.Documents.Open('{str(docx_path)}', $false, $true); "
        f"$doc.SaveAs2('{str(pdf_path)}', 17); "
        "} finally { "
        "if ($doc) { $doc.Close($false) }; "
        "if ($word) { $word.Quit() } "
        "}"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=45,
        )
        return pdf_path.exists()
    except Exception:
        return False


def _pure_python_docx_to_pdf(docx_bytes: bytes) -> bytes:
    """Fallback pure-Python DOCX -> PDF renderer using python-docx + ReportLab."""
    doc = Document(io.BytesIO(docx_bytes))
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=48,
        rightMargin=48,
        topMargin=50,
        bottomMargin=50,
    )
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "DocxBody",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        spaceAfter=6,
    )
    h1_style = ParagraphStyle("DocxH1", parent=styles["Heading1"], fontSize=16, leading=20, spaceAfter=8)
    h2_style = ParagraphStyle("DocxH2", parent=styles["Heading2"], fontSize=13, leading=17, spaceAfter=6)

    story = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            story.append(Spacer(1, 6))
            continue
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading 1" in style_name or "title" in style_name:
            story.append(Paragraph(safe, h1_style))
        elif "heading" in style_name:
            story.append(Paragraph(safe, h2_style))
        else:
            story.append(Paragraph(safe, body_style))

    for tbl in doc.tables:
        rows = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
        if rows:
            t = Table(rows, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(Spacer(1, 6))
            story.append(t)
            story.append(Spacer(1, 8))

    # Include embedded images if any
    for rel in doc.part.rels.values():
        if "image" in rel.target_ref:
            try:
                img_data = rel.target_part.blob
                with Image.open(io.BytesIO(img_data)) as im:
                    w, h = im.size
                max_w = 460
                scale = min(1.0, max_w / max(1, w))
                story.append(Spacer(1, 6))
                story.append(RLImage(io.BytesIO(img_data), width=w * scale, height=h * scale))
            except Exception:
                continue

    if not story:
        story.append(Paragraph("(Dokumen kosong)", body_style))

    pdf.build(story)
    return buf.getvalue()


def docx_to_pdf(docx_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Convert DOCX to PDF offline (LibreOffice -> Word COM -> pure-Python fallback)."""
    stem = Path(filename).stem
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        in_path = tmp_dir / f"{stem}.docx"
        out_path = tmp_dir / f"{stem}.pdf"
        in_path.write_bytes(docx_bytes)

        lo_pdf = _try_libreoffice_to_pdf(in_path, tmp_dir)
        if lo_pdf and lo_pdf.exists():
            return f"{stem}.pdf", lo_pdf.read_bytes(), "application/pdf"

        if _try_word_com_to_pdf(in_path, out_path):
            return f"{stem}.pdf", out_path.read_bytes(), "application/pdf"

    fallback_bytes = _pure_python_docx_to_pdf(docx_bytes)
    return f"{stem}.pdf", fallback_bytes, "application/pdf"


def docx_to_images(
    docx_bytes: bytes,
    filename: str,
    target_ext: str = "png",
    dpi: int = 150,
) -> tuple[str, bytes, str]:
    """Convert DOCX to PNG/JPG/WebP images via offline PDF rendering."""
    pdf_name, pdf_bytes, _ = docx_to_pdf(docx_bytes, filename)
    return pdf_to_images(pdf_bytes, pdf_name, target_ext=target_ext, dpi=dpi)


def pdf_to_docx(pdf_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Convert PDF to editable DOCX offline using pdf2docx."""
    stem = Path(filename).stem
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        in_pdf = tmp_dir / f"{stem}.pdf"
        out_docx = tmp_dir / f"{stem}.docx"
        in_pdf.write_bytes(pdf_bytes)

        cv = Pdf2DocxConverter(str(in_pdf))
        try:
            cv.convert(str(out_docx))
        finally:
            cv.close()

        return f"{stem}.docx", out_docx.read_bytes(), DOCX_MEDIA_TYPE


def images_to_docx(files: list[tuple[str, bytes]]) -> tuple[str, bytes, str]:
    """Embed one or multiple images into a DOCX document."""
    if not files:
        raise ValueError("Tidak ada gambar yang dikirim.")

    doc = Document()
    for idx, (_, data) in enumerate(files):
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
            img.save(img_buf, format="PNG")
            img_buf.seek(0)

        if idx > 0:
            doc.add_page_break()
        doc.add_picture(img_buf, width=Inches(6.2))

    out_buf = io.BytesIO()
    doc.save(out_buf)
    out_name = f"{Path(files[0][0]).stem}.docx" if len(files) == 1 else "gabungan_foto.docx"
    return out_name, out_buf.getvalue(), DOCX_MEDIA_TYPE


def docx_to_txt(docx_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Extract text from a DOCX file."""
    doc = Document(io.BytesIO(docx_bytes))
    lines = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            lines.append("\t".join(cell.text.strip() for cell in row.cells))
    out_text = "\n".join(lines)
    return f"{Path(filename).stem}.txt", out_text.encode("utf-8"), "text/plain; charset=utf-8"


def txt_to_docx(txt_bytes: bytes, filename: str) -> tuple[str, bytes, str]:
    """Convert a plain text (.txt) file into DOCX."""
    text = txt_bytes.decode("utf-8", errors="replace")
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    out_buf = io.BytesIO()
    doc.save(out_buf)
    return f"{Path(filename).stem}.docx", out_buf.getvalue(), DOCX_MEDIA_TYPE


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip = False
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style"):
            self._skip = True
        elif tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"):
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip and data:
            self.chunks.append(data)


def _strip_rtf(rtf_text: str) -> str:
    """Lightweight offline RTF-to-plain-text extractor."""
    pattern = re.compile(r"\\([a-z]{1,32})(-?\d{1,10})?[ ]?|\\'([0-9a-fA-F]{2})|\\([^a-z])|([{}])|[\r\n]+")
    out: list[str] = []
    stack: list[bool] = []
    ignorable = False
    destinations = {"fonttbl", "colortbl", "stylesheet", "info", "pict", "object"}
    for m in pattern.finditer(rtf_text):
        word, _arg, hex_c, char, brace = m.groups()
        if brace == "{":
            stack.append(ignorable)
        elif brace == "}":
            ignorable = stack.pop() if stack else False
        elif word:
            if word in destinations:
                ignorable = True
            elif not ignorable:
                if word in ("par", "line"):
                    out.append("\n")
                elif word == "tab":
                    out.append("\t")
        elif hex_c and not ignorable:
            out.append(bytes.fromhex(hex_c).decode("cp1252", errors="replace"))
        elif char and not ignorable:
            out.append(char)
        else:
            start, end = m.span()
            if not ignorable and rtf_text[start:end] not in ("\r", "\n"):
                out.append(rtf_text[start:end])
    # Fallback simpler clean if regex missed plain runs
    plain = "".join(out).strip()
    if not plain:
        plain = re.sub(r"\\[a-z]+\d* ?|[{}]", "", rtf_text)
    return plain.strip()


def _extract_plain_text(doc_bytes: bytes, src_ext: str) -> str:
    """Extract readable plain text from PDF, DOCX, TXT, HTML, MD, or RTF."""
    ext = src_ext.lower().lstrip(".")
    if ext == "pdf":
        import fitz

        doc = fitz.open(stream=doc_bytes, filetype="pdf")
        text = "\n\n".join(page.get_text("text") for page in doc)
        doc.close()
        return text.strip()
    if ext == "docx":
        doc = Document(io.BytesIO(doc_bytes))
        lines = [p.text for p in doc.paragraphs]
        for tbl in doc.tables:
            for row in tbl.rows:
                lines.append("\t".join(c.text.strip() for c in row.cells))
        return "\n".join(lines).strip()
    if ext == "pptx":
        prs = Presentation(io.BytesIO(doc_bytes))
        slides_text: list[str] = []
        for idx, slide in enumerate(prs.slides, start=1):
            parts = [f"--- Slide {idx} ---"]
            for shape in slide.shapes:
                if shape.has_text_frame:
                    t = "\n".join(p.text for p in shape.text_frame.paragraphs if p.text.strip())
                    if t:
                        parts.append(t)
                elif shape.has_table:
                    for row in shape.table.rows:
                        parts.append("\t".join(c.text.strip() for c in row.cells))
            slides_text.append("\n".join(parts))
        return "\n\n".join(slides_text).strip()
    if ext == "xlsx":
        wb = load_workbook(io.BytesIO(doc_bytes), data_only=True)
        sheets_text: list[str] = []
        for name in wb.sheetnames:
            ws = wb[name]
            rows = [f"--- Sheet: {name} ---"]
            for row in ws.iter_rows(values_only=True):
                vals = ["" if v is None else str(v) for v in row]
                if any(vals):
                    rows.append("\t".join(vals))
            sheets_text.append("\n".join(rows))
        return "\n\n".join(sheets_text).strip()
    raw = doc_bytes.decode("utf-8", errors="replace")
    if ext in ("html", "htm"):
        parser = _HTMLTextExtractor()
        parser.feed(raw)
        return re.sub(r"\n{3,}", "\n\n", "".join(parser.chunks)).strip()
    if ext == "rtf":
        return _strip_rtf(raw)
    if ext == "md":
        cleaned = re.sub(r"^#{1,6}\s*", "", raw, flags=re.MULTILINE)
        cleaned = re.sub(r"\*\*(.*?)\*\*|\*(.*?)\*|`(.*?)`", lambda m: m.group(1) or m.group(2) or m.group(3) or "", cleaned)
        return cleaned.strip()
    return raw.strip()


def _text_to_rtf(text: str) -> bytes:
    escaped = text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    lines = "\\par\n".join(escaped.splitlines())
    rtf = "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Arial;}}\\fs22\n" + lines + "\n}"
    return rtf.encode("utf-8")


def _text_to_html(text: str, title: str) -> bytes:
    paras = "\n".join(
        f"<p>{html_lib.escape(line)}</p>" if line.strip() else "<br/>"
        for line in text.splitlines()
    )
    doc = (
        f"<!DOCTYPE html><html lang='id'><head><meta charset='UTF-8'>"
        f"<title>{html_lib.escape(title)}</title>"
        f"<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:820px;margin:40px auto;padding:0 20px;line-height:1.6;color:#111;}}</style>"
        f"</head><body><h1>{html_lib.escape(title)}</h1>{paras}</body></html>"
    )
    return doc.encode("utf-8")


def _text_to_markdown(text: str, title: str) -> bytes:
    md = f"# {title}\n\n{text}\n"
    return md.encode("utf-8")


def _text_to_pptx(text: str, title: str) -> bytes:
    prs = Presentation()
    prs.slide_width = PptxInches(13.333)
    prs.slide_height = PptxInches(7.5)
    blank_layout = prs.slide_layouts[6]

    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        lines = ["(Dokumen kosong)"]

    chunk_size = 12
    for i in range(0, len(lines), chunk_size):
        slide = prs.slides.add_slide(blank_layout)
        tb = slide.shapes.add_textbox(PptxInches(0.75), PptxInches(0.65), PptxInches(11.8), PptxInches(6.2))
        tf = tb.text_frame
        tf.word_wrap = True
        if i == 0:
            p0 = tf.paragraphs[0]
            p0.text = title
            p0.font.size = PptxPt(26)
            p0.font.bold = True
        for j, ln in enumerate(lines[i : i + chunk_size]):
            p = tf.paragraphs[0] if (i > 0 and j == 0) else tf.add_paragraph()
            p.text = ln
            p.font.size = PptxPt(15)

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


def _text_to_xlsx(text: str, title: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = (title[:28] or "Sheet1").replace("/", "_")
    for line in text.splitlines():
        if "\t" in line:
            ws.append(line.split("\t"))
        elif "," in line and len(line.split(",")) > 1:
            ws.append([c.strip() for c in line.split(",")])
        else:
            ws.append([line])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def convert_document_cross(
    doc_bytes: bytes,
    filename: str,
    src_ext: str,
    dst_ext: str,
) -> tuple[str, bytes, str]:
    """
    Universal offline document-to-document converter supporting:
    PDF, DOCX, PPTX, XLSX, TXT, HTML, MD, RTF in any direction.
    """
    from .pdf_tools import txt_to_pdf

    src = src_ext.lower().lstrip(".")
    dst = dst_ext.lower().lstrip(".")
    stem = Path(filename).stem

    if src == "docx" and dst == "pdf":
        return docx_to_pdf(doc_bytes, filename)
    if src == "pdf" and dst == "docx":
        return pdf_to_docx(doc_bytes, filename)

    text = _extract_plain_text(doc_bytes, src)

    if dst == "pdf":
        return txt_to_pdf(text.encode("utf-8"), f"{stem}.txt")
    if dst == "docx":
        return txt_to_docx(text.encode("utf-8"), f"{stem}.txt")
    if dst == "pptx":
        return f"{stem}.pptx", _text_to_pptx(text, stem), PPTX_MEDIA_TYPE
    if dst == "xlsx":
        return f"{stem}.xlsx", _text_to_xlsx(text, stem), XLSX_MEDIA_TYPE
    if dst == "txt":
        return f"{stem}.txt", text.encode("utf-8"), "text/plain; charset=utf-8"
    if dst == "html":
        return f"{stem}.html", _text_to_html(text, stem), "text/html; charset=utf-8"
    if dst == "md":
        return f"{stem}.md", _text_to_markdown(text, stem), "text/markdown; charset=utf-8"
    if dst == "rtf":
        return f"{stem}.rtf", _text_to_rtf(text), "application/rtf"

    raise ValueError(f"Konversi {src.upper()} -> {dst.upper()} tidak didukung.")


def doc_to_images_any(
    doc_bytes: bytes,
    filename: str,
    src_ext: str,
    target_ext: str = "png",
    dpi: int = 150,
) -> tuple[str, bytes, str]:
    """Convert PDF, DOCX, TXT, HTML, MD, or RTF to PNG/JPG/WebP images."""
    src = src_ext.lower().lstrip(".")
    if src == "pdf":
        return pdf_to_images(doc_bytes, filename, target_ext=target_ext, dpi=dpi)
    if src == "docx":
        return docx_to_images(doc_bytes, filename, target_ext=target_ext, dpi=dpi)
    pdf_name, pdf_bytes, _ = convert_document_cross(doc_bytes, filename, src, "pdf")
    return pdf_to_images(pdf_bytes, pdf_name, target_ext=target_ext, dpi=dpi)

