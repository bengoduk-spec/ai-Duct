from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from app.schemas import TakeoffRow


def export_csv(rows: List[TakeoffRow], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        out_path.write_text("", encoding="utf-8")
        return out_path

    fields = list(rows[0].model_dump().keys())
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row.model_dump())
    return out_path


def export_json(rows: List[TakeoffRow], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [r.model_dump() for r in rows]
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path
