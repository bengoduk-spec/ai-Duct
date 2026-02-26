from __future__ import annotations

from typing import Dict, List

from app.modules.scale_and_measure import px_to_mm
from app.schemas import Detection, TakeoffRow, UserEdit


def _major_axis_length_px(bbox: tuple[float, float, float, float]) -> float:
    x1, y1, x2, y2 = bbox
    return max(abs(x2 - x1), abs(y2 - y1))


def build_takeoff(
    job_id: str,
    pdf_filename: str,
    detections: List[Detection],
    calibration: Dict[int, float],
    user_edits: List[UserEdit],
    review_threshold: float = 0.95,
) -> List[TakeoffRow]:
    edit_map = {edit.detection_index: edit.overrides for edit in user_edits}
    rows: List[TakeoffRow] = []

    for idx, det in enumerate(detections):
        x1, y1, x2, y2 = det.bbox
        mm_per_px = calibration.get(det.page_index, 1.0)
        length_mm = px_to_mm(_major_axis_length_px(det.bbox), mm_per_px)
        flags = []
        if det.confidence < 0.70:
            flags.append("LOW_CONFIDENCE_RED")
        elif det.confidence <= 0.85:
            flags.append("LOW_CONFIDENCE_AMBER")
        if det.confidence < review_threshold:
            flags.append("REVIEW_REQUIRED")

        row = TakeoffRow(
            job_id=job_id,
            pdf_filename=pdf_filename,
            page_index=det.page_index,
            confidence=det.confidence,
            flags="|".join(flags),
            bbox_x1=x1,
            bbox_y1=y1,
            bbox_x2=x2,
            bbox_y2=y2,
            length_mm=round(length_mm, 2),
        )

        overrides = edit_map.get(idx, {})
        if overrides:
            for key, value in overrides.items():
                if hasattr(row, key):
                    setattr(row, key, value)
            row.user_modified = True

        rows.append(row)

    return rows
