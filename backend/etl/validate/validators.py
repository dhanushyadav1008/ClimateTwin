"""
Validate stage — semantic correctness checks on transformed data.

Responsibility: reject/flag rows that are structurally fine but
physically or logically wrong (negative rainfall, impossible humidity,
exact duplicates). This is where "is this data trustworthy" gets decided,
feeding directly into ClimateSnapshot.data_quality_score later.
"""

import logging

logger = logging.getLogger("etl.validate")

RAINFALL_MIN, RAINFALL_MAX = 0.0, 1000.0       # mm/day — 1000mm/day is an extreme upper bound
TEMP_MIN, TEMP_MAX = -10.0, 55.0                # Celsius — realistic bounds for India
HUMIDITY_MIN, HUMIDITY_MAX = 0.0, 100.0         # percent


def validate_rows(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Splits transformed rows into (valid_rows, rejected_rows).

    Each rejected row is annotated with a "rejection_reason" so failures
    are debuggable, not just silently dropped.
    """
    valid_rows = []
    rejected_rows = []
    seen_keys = set()

    for row in rows:
        reasons = []

        # Duplicate check: same district+date seen twice in this batch
        dedup_key = (row["district"], row["date"])
        if dedup_key in seen_keys:
            reasons.append("duplicate_district_date")
        else:
            seen_keys.add(dedup_key)

        # Range checks — only applied when value is present (None is allowed,
        # it means "no data", handled separately via data_quality_score later)
        if row["rainfall_mm"] is not None:
            if not (RAINFALL_MIN <= row["rainfall_mm"] <= RAINFALL_MAX):
                reasons.append(f"rainfall_mm_out_of_range({row['rainfall_mm']})")

        if row["temperature_c"] is not None:
            if not (TEMP_MIN <= row["temperature_c"] <= TEMP_MAX):
                reasons.append(f"temperature_out_of_range({row['temperature_c']})")

        if row["humidity_pct"] is not None:
            if not (HUMIDITY_MIN <= row["humidity_pct"] <= HUMIDITY_MAX):
                reasons.append(f"humidity_out_of_range({row['humidity_pct']})")

        if reasons:
            rejected = dict(row)
            rejected["rejection_reason"] = ", ".join(reasons)
            rejected_rows.append(rejected)
        else:
            valid_rows.append(row)

    logger.info(f"Validation: {len(valid_rows)} valid, {len(rejected_rows)} rejected")
    for r in rejected_rows:
        logger.warning(f"Rejected row: {r['district']} {r['date']} — {r['rejection_reason']}")

    return valid_rows, rejected_rows
