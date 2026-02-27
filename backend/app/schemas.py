from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field


class PageInfo(BaseModel):
    page_index: int
    image_path: str
    width_px: int
    height_px: int
    dpi: int


class Detection(BaseModel):
    cls: str = Field(alias="class")
    bbox: Tuple[float, float, float, float]
    confidence: float
    page_index: int
    raw_features: Optional[Dict] = None

    model_config = {"populate_by_name": True}


class CalibrationRequest(BaseModel):
    page_index: int
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    known_mm: float


class InferenceRequest(BaseModel):
    page_indexes: List[int]
    options: Dict = Field(default_factory=dict)


class UserEdit(BaseModel):
    detection_index: int
    overrides: Dict


class TakeoffRequest(BaseModel):
    detections: List[Detection]
    user_edits: List[UserEdit] = Field(default_factory=list)


class TakeoffRow(BaseModel):
    job_id: str
    pdf_filename: str
    page_index: int
    system_name: str = ""
    level_name: str = ""
    item_type: str = "RECT_DUCT"
    width_mm: float = 0
    height_mm: float = 0
    length_mm: float = 0
    quantity: int = 1
    confidence: float = 0
    flags: str = ""
    bbox_x1: float
    bbox_y1: float
    bbox_x2: float
    bbox_y2: float
    user_modified: bool = False
    notes: str = ""


class JobInfo(BaseModel):
    job_id: str
    base_path: str


class JobState(BaseModel):
    job_id: str
    pdf_filename: Optional[str] = None
    pages: List[PageInfo] = Field(default_factory=list)
    calibrations: Dict[int, float] = Field(default_factory=dict)


class LogEntry(BaseModel):
    level: Literal["INFO", "WARNING", "ERROR"] = "INFO"
    message: str
