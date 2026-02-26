# Local AI Ductwork Takeoff

Local-first pipeline for ductwork takeoff:
1. Upload PDF
2. Convert pages to PNG
3. Run baseline detection (OpenCV hybrid)
4. Build takeoff table
5. Export CSV/JSON

## Repo layout
- `backend/` FastAPI app + pipeline modules
- `frontend/` React + Vite UI
- `shared/` shared schema/type definitions
- `scripts/smoke_test.py` end-to-end smoke check

## Backend setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Frontend setup
```bash
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173

## Implemented backend endpoints
- `POST /api/jobs`
- `POST /api/jobs/{job_id}/upload_pdf`
- `POST /api/jobs/{job_id}/convert`
- `GET /api/jobs/{job_id}/pages`
- `POST /api/jobs/{job_id}/calibration`
- `POST /api/jobs/{job_id}/run_inference`
- `POST /api/jobs/{job_id}/takeoff`
- `GET /api/jobs/{job_id}/export/csv`
- `GET /api/jobs/{job_id}/export/json`
- `GET /api/jobs/{job_id}/logs`

## Data directories
Generated in `backend/data`:
- `uploads/{job_id}/input.pdf`
- `converted/{job_id}/page_n.png`
- `inference/{job_id}/detections_page_n.json`
- `exports/{job_id}/takeoff.csv|json`
- `logs/{job_id}.log`

## Smoke test
```bash
python scripts/smoke_test.py
```
This script creates a synthetic sample PDF, converts first page, runs detection, and exports CSV.

## Notes
- Current detector is an OpenCV baseline (`rect_duct_run` only).
- GPU availability is logged; inference falls back to CPU-safe processing.
- UI includes overlay colors by confidence and a live logs panel.
