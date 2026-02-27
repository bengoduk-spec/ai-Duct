from __future__ import annotations

import logging
from pathlib import Path


def get_job_logger(job_id: str, logs_dir: Path) -> logging.Logger:
    logs_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(f"job.{job_id}")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger

    log_path = logs_dir / f"{job_id}.log"
    handler = logging.FileHandler(log_path, encoding="utf-8")
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False
    return logger
