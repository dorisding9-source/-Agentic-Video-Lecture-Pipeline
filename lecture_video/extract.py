"""Render PDF pages to PNG images."""

from __future__ import annotations

import sys
from pathlib import Path

# Optional local wheel tree (e.g. `pip install pymupdf -t vendor`)
_VENDOR = Path(__file__).resolve().parent.parent / "vendor"
if _VENDOR.is_dir():
    sys.path.insert(0, str(_VENDOR))


def pdf_to_images(pdf_path: Path, out_dir: Path, zoom: float = 2.0) -> list[Path]:
    """
    Render each PDF page to a PNG. Returns paths sorted by slide order.
    Uses PyMuPDF (fitz) when available; otherwise pypdfium2.
    """
    pdf_path = Path(pdf_path)
    out_dir = Path(out_dir)
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return _pdf_to_images_pdfium(pdf_path, out_dir, zoom)

    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    matrix = fitz.Matrix(zoom, zoom)
    paths: list[Path] = []
    try:
        for i in range(len(doc)):
            page = doc.load_page(i)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            path = out_dir / f"slide_{i + 1:04d}.png"
            pix.save(path.as_posix())
            paths.append(path)
    finally:
        doc.close()
    return paths


def _pdf_to_images_pdfium(pdf_path: Path, out_dir: Path, zoom: float = 2.0) -> list[Path]:
    import pypdfium2 as pdfium

    try:
        import PIL  # noqa: F401
    except ImportError as e:
        raise RuntimeError(
            "Rendering with pypdfium2 requires Pillow to write PNGs (pypdfium2 v5+ removed "
            "bitmap.save). Install: pip install Pillow"
        ) from e

    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = pdfium.PdfDocument(str(pdf_path))
    paths: list[Path] = []
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            bitmap = page.render(scale=zoom)
            path = out_dir / f"slide_{i + 1:04d}.png"
            bitmap.to_pil().save(str(path))
            paths.append(path)
    finally:
        pdf.close()
    return paths
