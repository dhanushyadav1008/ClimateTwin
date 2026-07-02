"""
Load stage — writes validated rows into the database.

Responsibility: upsert State/District reference rows, then insert
RawClimateRecord rows. Uses the composite unique constraint
(district_id, source, date) to safely re-run this pipeline without
creating duplicates — critical since ETL will be re-run manually
multiple times during development.
"""

import logging
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "../../.."))

from backend.database.models import State, District, RawClimateRecord, SourceEnum

logger = logging.getLogger("etl.load")



def _get_or_create_state(db: Session, name: str, code: str) -> State:
    state = db.query(State).filter_by(code=code).first()
    if state:
        return state
    state = State(name=name, code=code)
    db.add(state)
    db.flush()  # assigns state_id without committing yet
    logger.info(f"Created new state: {name} ({code})")
    return state


def _get_or_create_district(db: Session, state: State, name: str, geojson_ref: str | None = None) -> District:
    district = db.query(District).filter_by(state_id=state.state_id, name=name).first()
    if district:
        if geojson_ref and not district.geojson_ref:
            district.geojson_ref = geojson_ref
            db.flush()
        return district
    district = District(state_id=state.state_id, name=name, geojson_ref=geojson_ref)
    db.add(district)
    db.flush()
    logger.info(f"Created new district: {name}, {state.name}")
    return district


def load_rows(db: Session, valid_rows: list[dict], source: SourceEnum = SourceEnum.IMD,
              source_version: str = "sample_v1") -> dict:
    """
    Loads validated rows into states, districts, and raw_climate_records.

    Returns a summary dict: {"inserted": N, "skipped_existing": N, "districts_touched": [...]} 
    """
    inserted = 0
    skipped_existing = 0
    districts_touched = set()

    for row in valid_rows:
        state_name = row.get("state_name", "Maharashtra")
        state_code = row.get("state_code", "MH")
        district_name = row.get("district_name", row.get("district"))
        state = _get_or_create_state(db, name=state_name, code=state_code)
        district = _get_or_create_district(db, state, district_name, row.get("geojson_ref"))
        districts_touched.add(district.name)

        record = RawClimateRecord(
            district_id=district.district_id,
            source=source,
            source_version=source_version,
            date=row["date"],
            rainfall_mm=row.get("rainfall_mm"),
            temperature_c=row.get("temperature_c"),
            humidity_pct=row.get("humidity_pct"),
            raw_payload=row_to_json_safe(row.get("raw_payload", row)),
        )
        db.add(record)

        try:
            db.flush()  # triggers the unique constraint check per-row
            inserted += 1
        except IntegrityError:
            db.rollback()
            state = _get_or_create_state(db, name=state_name, code=state_code)
            district = _get_or_create_district(db, state, district_name, row.get("geojson_ref"))
            skipped_existing += 1
            logger.info(
                f"Skipped duplicate record: {district_name} {row['date']} "
                f"(already exists for source={source.value})"
            )

    db.commit()
    logger.info(
        f"Load complete: {inserted} inserted, {skipped_existing} skipped (already existed), "
        f"districts touched: {sorted(districts_touched)}"
    )
    return {
        "inserted": inserted,
        "skipped_existing": skipped_existing,
        "districts_touched": sorted(districts_touched),
    }


def row_to_json_safe(row: dict) -> dict:
    """Converts a transformed row (with date objects) into a JSON-serializable dict for raw_payload audit trail."""
    return {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()}
