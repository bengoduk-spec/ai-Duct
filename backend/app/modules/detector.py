from __future__ import annotations

from typing import List

import cv2

from app.schemas import Detection


def run_detection(image_path: str, page_index: int, min_area: int = 5000) -> List[Detection]:
    image = cv2.imread(image_path)
    if image is None:
        return []

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)

    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    detections: List[Detection] = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < min_area:
            continue
        x, y, w, h = cv2.boundingRect(c)
        aspect = max(w / max(h, 1), h / max(w, 1))
        if aspect < 2.0:
            continue

        conf = min(0.99, 0.5 + min(area / 50000, 0.35) + min(aspect / 20, 0.14))
        detections.append(
            Detection(
                **{
                    "class": "rect_duct_run",
                    "bbox": (float(x), float(y), float(x + w), float(y + h)),
                    "confidence": float(conf),
                    "page_index": page_index,
                    "raw_features": {"area": float(area), "aspect_ratio": float(aspect)},
                }
            )
        )

    detections.sort(key=lambda d: d.confidence, reverse=True)
    return detections
