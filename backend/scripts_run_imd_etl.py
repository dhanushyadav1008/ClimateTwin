"""
run_imd_etl.py — orchestrates the full Extract -> Transform -> Validate -> Load
pipeline for the IMD sample dataset.

Usage:
    python3 backend/scripts_run_imd_etl.py
(or via scripts/run_etl.sh from repo root)
"""

import logging
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))

from backend.etl.extract.imd_extractor import extract_imd_csv
from backend.etl.transform.normalize import transform_imd_rows
from backend.etl.validate.validators import validate_rows
from backend.etl.load.loader import load_rows
from backend.database.session import SessionLocal
from backend.database.models import SourceEnum

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_LOG_DIR = os.path.join(_THIS_DIR, "etl", "logs")
os.makedirs(_LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(_LOG_DIR, "etl_run.log")),
    ],
)

logger = logging.getLogger("etl.run")

RAW_CSV_PATH = os.path.join(_THIS_DIR, "..", "data", "raw", "imd", "maharashtra_rainfall_sample.csv")
RAW_CSV_PATH = os.path.abspath(RAW_CSV_PATH)


def run():
    logger.info("=== IMD ETL Pipeline Start ===")

    raw_rows = extract_imd_csv(RAW_CSV_PATH)
    transformed_rows = transform_imd_rows(raw_rows)
    valid_rows, rejected_rows = validate_rows(transformed_rows)

    if rejected_rows:
        logger.warning(f"{len(rejected_rows)} rows rejected during validation:")
        for r in rejected_rows:
            logger.warning(f"  - {r['district']} {r['date']}: {r['rejection_reason']}")

    db = SessionLocal()
    try:
        summary = load_rows(db, valid_rows, source=SourceEnum.IMD, source_version="sample_v1_2024-07")
    finally:
        db.close()

    logger.info("=== IMD ETL Pipeline Complete ===")
    logger.info(
        f"Summary: extracted={len(raw_rows)}, transformed={len(transformed_rows)}, "
        f"valid={len(valid_rows)}, rejected={len(rejected_rows)}, "
        f"inserted={summary['inserted']}, skipped_existing={summary['skipped_existing']}"
    )
    return summary


if __name__ == "__main__":
    run()
