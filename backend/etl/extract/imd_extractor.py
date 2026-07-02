"""
IMD Extractor — Extract stage of the ETL pipeline.

Responsibility: read the raw source file exactly as-is (no cleaning,
no validation) and hand back raw rows. Keeping extraction "dumb" means
source-format changes (e.g. IMD changes their CSV columns) only ever
touch this one file.
"""

import csv
import logging
import os

logger = logging.getLogger("etl.extract.imd")


def extract_imd_csv(filepath: str) -> list[dict]:
    """
    Reads an IMD-format rainfall CSV and returns raw rows as dicts.

    Expected columns: district, date, rainfall_mm, temperature_c, humidity_pct
    No transformation or validation happens here — this stage only proves
    the file exists and is readable, and hands back exactly what's in it.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"IMD source file not found: {filepath}")

    rows = []
    with open(filepath, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(dict(row))

    logger.info(f"Extracted {len(rows)} raw rows from {filepath}")
    return rows
