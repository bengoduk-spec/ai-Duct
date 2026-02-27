from __future__ import annotations

import math
from typing import Tuple


def set_calibration(p1: Tuple[float, float], p2: Tuple[float, float], known_mm: float) -> float:
    px_len = math.dist(p1, p2)
    if px_len <= 0:
        raise ValueError("Reference line length in pixels must be > 0")
    return known_mm / px_len


def px_to_mm(px: float, mm_per_pixel: float) -> float:
    return px * mm_per_pixel
