"""Render PDF pages to PNG images."""

from pathlib import Path

import fitz


def pdf_to_images(pdf_path: Path, out_dir: Path, zoom: float = 2.0) -> list[Path]:
    """
    Render each PDF page to a PNG. Returns paths sorted by slide order.
    """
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
