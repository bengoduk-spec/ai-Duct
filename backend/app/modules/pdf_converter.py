from __future__ import annotations

from pathlib import Path
from typing import List

import fitz

from app.schemas import PageInfo


def convert_pdf_to_images(pdf_path: Path, out_dir: Path, dpi: int = 250) -> List[PageInfo]:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    scale = dpi / 72.0
    mat = fitz.Matrix(scale, scale)
    pages: List[PageInfo] = []

    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        out_path = out_dir / f"page_{i}.png"
        pix.save(out_path)
        pages.append(
            PageInfo(
                page_index=i,
                image_path=str(out_path),
                width_px=pix.width,
                height_px=pix.height,
                dpi=dpi,
            )
        )
    doc.close()
    return pages
