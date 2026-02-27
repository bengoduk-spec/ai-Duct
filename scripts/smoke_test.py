from __future__ import annotations

from pathlib import Path
import sys

import fitz

ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.modules.detector import run_detection
from app.modules.exporter import export_csv
from app.modules.pdf_converter import convert_pdf_to_images
from app.modules.takeoff_builder import build_takeoff


def build_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page(width=800, height=600)
    page.draw_rect(fitz.Rect(100, 250, 700, 300), color=(0, 0, 0), width=2)
    page.insert_text((110, 240), "Supply Duct", fontsize=14)
    doc.save(path)
    doc.close()


def main() -> None:
    job_id = "smoke"
    data = BACKEND_ROOT / "data"

    upload = data / "uploads" / job_id
    convert_dir = data / "converted" / job_id
    export_dir = data / "exports" / job_id
    for p in [upload, convert_dir, export_dir]:
        p.mkdir(parents=True, exist_ok=True)

    pdf_path = upload / "input.pdf"
    build_sample_pdf(pdf_path)

    pages = convert_pdf_to_images(pdf_path, convert_dir, dpi=250)
    detections = run_detection(pages[0].image_path, 0)
    rows = build_takeoff(job_id, "input.pdf", detections, calibration={0: 1.0}, user_edits=[])
    export_csv(rows, export_dir / "takeoff.csv")
    print(f"pages={len(pages)} detections={len(detections)} rows={len(rows)}")


if __name__ == "__main__":
    main()
