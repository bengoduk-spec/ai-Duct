from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Dict, List

import torch
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.modules.detector import run_detection
from app.modules.exporter import export_csv, export_json
from app.modules.logger import get_job_logger
from app.modules.pdf_converter import convert_pdf_to_images
from app.modules.scale_and_measure import set_calibration
from app.modules.takeoff_builder import build_takeoff
from app.schemas import (
    CalibrationRequest,
    Detection,
    InferenceRequest,
    JobState,
    TakeoffRequest,
    TakeoffRow,
)

app = FastAPI(title="Local AI Ductwork Takeoff")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
JOBS: Dict[str, JobState] = {}
LAST_ROWS: Dict[str, List[TakeoffRow]] = {}

app.mount("/data", StaticFiles(directory=DATA), name="data")


@app.post("/api/jobs")
def create_job() -> dict:
    job_id = str(uuid.uuid4())
    for p in ["uploads", "converted", "inference", "exports", "logs"]:
        (DATA / p / job_id).mkdir(parents=True, exist_ok=True)
    state = JobState(job_id=job_id)
    JOBS[job_id] = state
    logger = get_job_logger(job_id, DATA / "logs")
    logger.info("Job created")
    return {"job_id": job_id}


@app.post("/api/jobs/{job_id}/upload_pdf")
async def upload_pdf(job_id: str, file: UploadFile = File(...)) -> dict:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    out = DATA / "uploads" / job_id / "input.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(await file.read())
    state.pdf_filename = file.filename
    get_job_logger(job_id, DATA / "logs").info("Uploaded PDF: %s", file.filename)
    return {"path": str(out)}


@app.post("/api/jobs/{job_id}/convert")
def convert(job_id: str, dpi: int = 250) -> List[dict]:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    pdf_path = DATA / "uploads" / job_id / "input.pdf"
    if not pdf_path.exists():
        raise HTTPException(400, "Upload PDF first")
    pages = convert_pdf_to_images(pdf_path, DATA / "converted" / job_id, dpi=dpi)
    state.pages = pages
    get_job_logger(job_id, DATA / "logs").info("Converted %s pages at %s dpi", len(pages), dpi)
    return [p.model_dump() for p in pages]


@app.get("/api/jobs/{job_id}/pages")
def get_pages(job_id: str) -> List[dict]:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    return [p.model_dump() for p in state.pages]


@app.post("/api/jobs/{job_id}/calibration")
def calibration(job_id: str, req: CalibrationRequest) -> dict:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    mm_per_pixel = set_calibration(req.p1, req.p2, req.known_mm)
    state.calibrations[req.page_index] = mm_per_pixel
    get_job_logger(job_id, DATA / "logs").info(
        "Calibration set page=%s mm_per_pixel=%.6f", req.page_index, mm_per_pixel
    )
    return {"mm_per_pixel": mm_per_pixel}


@app.post("/api/jobs/{job_id}/run_inference")
def inference(job_id: str, req: InferenceRequest) -> List[dict]:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    logger = get_job_logger(job_id, DATA / "logs")
    gpu = torch.cuda.is_available()
    logger.info("GPU available: %s", gpu)

    all_dets: List[Detection] = []
    for p_idx in req.page_indexes:
        match = next((p for p in state.pages if p.page_index == p_idx), None)
        if not match:
            continue
        start = time.time()
        dets = run_detection(match.image_path, p_idx)
        elapsed = time.time() - start
        flagged = sum(1 for d in dets if d.confidence < req.options.get("review_threshold", 0.95))
        logger.info("Page %s inference time: %.2fs", p_idx, elapsed)
        logger.info("%s detections below threshold flagged", flagged)
        all_dets.extend(dets)

    out_dir = DATA / "inference" / job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    for idx in req.page_indexes:
        page_dets = [d.model_dump(by_alias=True) for d in all_dets if d.page_index == idx]
        (out_dir / f"detections_page_{idx}.json").write_text(json.dumps(page_dets, indent=2), encoding="utf-8")

    return [d.model_dump(by_alias=True) for d in all_dets]


@app.post("/api/jobs/{job_id}/takeoff")
def takeoff(job_id: str, req: TakeoffRequest) -> List[dict]:
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(404, "Job not found")
    rows = build_takeoff(
        job_id=job_id,
        pdf_filename=state.pdf_filename or "input.pdf",
        detections=req.detections,
        calibration=state.calibrations,
        user_edits=req.user_edits,
    )
    LAST_ROWS[job_id] = rows
    get_job_logger(job_id, DATA / "logs").info("Built takeoff rows=%s", len(rows))
    return [r.model_dump() for r in rows]


@app.get("/api/jobs/{job_id}/export/csv")
def download_csv(job_id: str):
    rows = LAST_ROWS.get(job_id, [])
    out = export_csv(rows, DATA / "exports" / job_id / "takeoff.csv")
    return FileResponse(out, filename="takeoff.csv", media_type="text/csv")


@app.get("/api/jobs/{job_id}/export/json")
def download_json(job_id: str):
    rows = LAST_ROWS.get(job_id, [])
    out = export_json(rows, DATA / "exports" / job_id / "takeoff.json")
    return FileResponse(out, filename="takeoff.json", media_type="application/json")


@app.get("/api/jobs/{job_id}/logs")
def get_logs(job_id: str):
    log_path = DATA / "logs" / f"{job_id}.log"
    if not log_path.exists():
        raise HTTPException(404, "Log not found")
    return PlainTextResponse(log_path.read_text(encoding="utf-8"))
