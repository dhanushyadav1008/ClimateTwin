"""
Transform stage — normalizes raw extracted rows into a consistent shape.

Responsibility: type coercion, column renaming, unit normalization.
Does NOT decide whether data is *valid* (that's the Validate stage) —
it just standardizes format so validation and loading have a consistent
shape to work with.
"""

import logging
from datetime import date, datetime

logger = logging.getLogger("etl.transform")


def _parse_float_or_none(value: str):
    """Empty string / missing value -> None, otherwise float. No silent zero-filling."""
    if value is None or str(value).strip() == "":
        return None
    return float(value)


def _parse_date(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def transform_imd_rows(raw_rows: list[dict]) -> list[dict]:
    """
    Converts raw string-typed CSV rows into normalized, typed records.

    Input row shape:  {"district": "Pune", "date": "2024-07-01", "rainfall_mm": "12.4", ...}
    Output row shape: {"district": "Pune", "date": date(2024,7,1), "rainfall_mm": 12.4, ...}
    """
    transformed = []
    skipped = 0

    for i, row in enumerate(raw_rows):
        try:
            transformed.append({
                "district": row["district"].strip(),
                "date": _parse_date(row["date"]),
                "rainfall_mm": _parse_float_or_none(row.get("rainfall_mm")),
                "temperature_c": _parse_float_or_none(row.get("temperature_c")),
                "humidity_pct": _parse_float_or_none(row.get("humidity_pct")),
            })
        except (ValueError, KeyError) as e:
            # A row that can't even be parsed structurally is logged and
            # dropped here — this is a transform-level failure (malformed
            # input), distinct from a validate-level failure (parseable
            # but semantically wrong, e.g. negative rainfall).
            logger.warning(f"Row {i} failed to parse and was skipped: {row} ({e})")
            skipped += 1

    logger.info(f"Transformed {len(transformed)} rows, skipped {skipped} malformed rows")
    return transformed
