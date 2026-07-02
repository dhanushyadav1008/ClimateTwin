"""
DataUnifier — core module of the Digital Twin Engine.

Responsibility: read validated RawClimateRecord rows and produce one
canonical ClimateSnapshot per (district, date), resolving conflicts
when multiple sources report the same field, and computing a
data_quality_score that separates source trust from data completeness.

This module does NOT do ETL (doesn't extract/validate raw data) and
does NOT do prediction — it only unifies what's already been loaded.
"""

import logging
from collections import defaultdict

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))

from backend.database.models import RawClimateRecord, ClimateSnapshot, SourceEnum
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("dte.data_unifier")

# Source trust weights — fixed, config-driven. NASA_POWER is intentionally
# lowest since it's a supplementary gap-filler per project architecture,
# never a primary source.
SOURCE_TRUST_WEIGHTS = {
    SourceEnum.IMD: 0.75,
    SourceEnum.NRSC: 0.80,
    SourceEnum.CPCB: 0.75,
    SourceEnum.CWC: 0.70,
    SourceEnum.NASA_POWER: 0.60,
}

# When 2+ sources agree on a field, trust is boosted toward this ceiling.
MULTI_SOURCE_AGREEMENT_BONUS_CEILING = 0.95

CORE_FIELDS = ["rainfall_mm", "temperature_c", "humidity_pct"]

# Source priority order for conflict resolution — first source in this list
# wins when two sources disagree on the same field for the same district/date.
SOURCE_PRIORITY = [SourceEnum.IMD, SourceEnum.NRSC, SourceEnum.CPCB,
                    SourceEnum.CWC, SourceEnum.NASA_POWER]


def _compute_completeness_score(merged_fields: dict) -> float:
    """Fraction of core fields that are non-null."""
    present = sum(1 for f in CORE_FIELDS if merged_fields.get(f) is not None)
    return round(present / len(CORE_FIELDS), 3)


def _compute_trust_score(sources_used: set) -> float:
    """
    Single source: that source's fixed trust weight.
    Multiple sources: weighted average, boosted toward the agreement
    ceiling — reflects that independent corroboration increases confidence.
    """
    if not sources_used:
        return 0.0

    weights = [SOURCE_TRUST_WEIGHTS[s] for s in sources_used]
    avg = sum(weights) / len(weights)

    if len(sources_used) == 1:
        return round(avg, 3)

    # Multi-source agreement bonus: pull average toward the ceiling,
    # proportional to how many sources agree (more sources = more pull).
    agreement_factor = min(len(sources_used) / 3, 1.0)  # caps at 3+ sources
    boosted = avg + (MULTI_SOURCE_AGREEMENT_BONUS_CEILING - avg) * agreement_factor
    return round(min(boosted, MULTI_SOURCE_AGREEMENT_BONUS_CEILING), 3)


def _merge_records_for_key(records: list[RawClimateRecord]) -> dict:
    """
    Merges all raw records for one (district_id, date) into a single
    unified field set, applying source-priority conflict resolution
    and tracking which source contributed each field.
    """
    merged = {f: None for f in CORE_FIELDS}
    merged["aqi"] = None
    source_flags = {}
    sources_used = set()

    # Iterate in priority order so higher-priority sources fill fields first;
    # lower-priority sources only fill gaps (never overwrite).
    records_by_source = {r.source: r for r in records}

    for source in SOURCE_PRIORITY:
        record = records_by_source.get(source)
        if record is None:
            continue

        sources_used.add(source)
        for field in CORE_FIELDS + ["aqi"]:
            value = getattr(record, field, None)
            if merged.get(field) is None and value is not None:
                merged[field] = value
                source_flags[field] = source.value

    return {
        "fields": merged,
        "source_flags": source_flags,
        "sources_used": sources_used,
    }


def unify_district_data(db: Session, district_id: int = None) -> dict:
    """
    Reads all RawClimateRecord rows (optionally filtered to one district),
    groups them by (district_id, date), merges each group into a
    ClimateSnapshot, and upserts into the climate_snapshots table.

    Returns a summary dict of what was created/updated.
    """
    query = db.query(RawClimateRecord)
    if district_id is not None:
        query = query.filter(RawClimateRecord.district_id == district_id)

    raw_records = query.all()

    if not raw_records:
        logger.warning("No raw climate records found to unify.")
        return {"snapshots_created": 0, "snapshots_updated": 0, "keys_processed": 0}

    # Group by (district_id, date)
    grouped = defaultdict(list)
    for r in raw_records:
        grouped[(r.district_id, r.date)].append(r)

    created, updated = 0, 0

    for (d_id, record_date), records in grouped.items():
        merge_result = _merge_records_for_key(records)
        fields = merge_result["fields"]
        source_flags = merge_result["source_flags"]
        sources_used = merge_result["sources_used"]

        trust_score = _compute_trust_score(sources_used)
        completeness_score = _compute_completeness_score(fields)
        data_quality_score = round(trust_score * completeness_score, 3)

        existing = (
            db.query(ClimateSnapshot)
            .filter_by(district_id=d_id, date=record_date)
            .first()
        )

        if existing:
            existing.rainfall_mm = fields["rainfall_mm"]
            existing.temperature_c = fields["temperature_c"]
            existing.humidity_pct = fields["humidity_pct"]
            existing.aqi = fields["aqi"]
            existing.source_flags = source_flags
            existing.data_quality_score = data_quality_score
            existing.is_predicted = False
            updated += 1
        else:
            snapshot = ClimateSnapshot(
                district_id=d_id,
                date=record_date,
                rainfall_mm=fields["rainfall_mm"],
                temperature_c=fields["temperature_c"],
                humidity_pct=fields["humidity_pct"],
                aqi=fields["aqi"],
                is_predicted=False,
                confidence_score=None,  # only set for AI-predicted snapshots
                data_quality_score=data_quality_score,
                source_flags=source_flags,
            )
            db.add(snapshot)
            try:
                db.flush()
                created += 1
            except IntegrityError:
                db.rollback()
                logger.warning(f"Snapshot race/conflict for district={d_id} date={record_date}, skipping.")
                continue

    db.commit()
    logger.info(
        f"DataUnifier complete: {created} snapshots created, {updated} updated, "
        f"{len(grouped)} district-date keys processed."
    )
    return {
        "snapshots_created": created,
        "snapshots_updated": updated,
        "keys_processed": len(grouped),
    }
