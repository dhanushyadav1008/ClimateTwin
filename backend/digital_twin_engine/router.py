"""
TwinQueryAPI — the only interface through which Backend/Frontend talks
to the Digital Twin Engine's internals (DataUnifier, TwinStateManager, etc).

Slice 3 scope: expose unified ClimateSnapshot data + a manual trigger to
run DataUnifier. Compare, timeline, and alert endpoints come in later slices.
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from database.session import get_db
from database.models import ClimateSnapshot, District, State
from digital_twin_engine.data_unifier import unify_district_data

router = APIRouter(prefix="/twin", tags=["digital-twin-engine"])


@router.post("/{state_code}/refresh")
def refresh_snapshots(state_code: str, db: Session = Depends(get_db)):
    """
    Triggers DataUnifier to (re)build ClimateSnapshot rows from all
    currently loaded RawClimateRecord rows for the given state.
    MVP: manual trigger. Production: called automatically after ETL Load.
    """
    state = db.query(State).filter_by(code=state_code.upper()).first()
    if not state:
        raise HTTPException(status_code=404, detail=f"State code '{state_code}' not found")

    result = unify_district_data(db)  # district_id=None unifies all districts
    return {"state": state.name, **result}


@router.get("/{state_code}/districts")
def list_district_summaries(state_code: str, db: Session = Depends(get_db)):
    """
    Returns every district in the state with its MOST RECENT snapshot —
    this is the exact payload the Interactive Map will consume: one
    marker per district, showing current conditions at a glance.

    Full historical timeline per district is a separate endpoint
    (GET /twin/{state}/districts/{district}), not duplicated here.
    """
    state = db.query(State).filter_by(code=state_code.upper()).first()
    if not state:
        raise HTTPException(status_code=404, detail=f"State code '{state_code}' not found")

    districts = db.query(District).filter_by(state_id=state.state_id).order_by(District.name).all()

    summaries = []
    for d in districts:
        latest = (
            db.query(ClimateSnapshot)
            .filter_by(district_id=d.district_id)
            .order_by(ClimateSnapshot.date.desc())
            .first()
        )

        summaries.append({
            "district_id": d.district_id,
            "district_name": d.name,
            "geojson_ref": d.geojson_ref,
            "latest_snapshot": None if latest is None else {
                "date": latest.date.isoformat(),
                "rainfall_mm": latest.rainfall_mm,
                "temperature_c": latest.temperature_c,
                "humidity_pct": latest.humidity_pct,
                "aqi": latest.aqi,
                "flood_risk": latest.flood_risk.value if latest.flood_risk else None,
                "is_predicted": latest.is_predicted,
                "confidence_score": latest.confidence_score,
                "data_quality_score": latest.data_quality_score,
            },
        })

    return {
        "state": state.name,
        "state_code": state.code,
        "district_count": len(summaries),
        "districts": summaries,
    }


@router.get("/{state_code}/districts/{district_name}")
def get_district_snapshots(state_code: str, district_name: str, db: Session = Depends(get_db)):
    """
    Returns all ClimateSnapshot rows for one district — the current
    unified view of that district's climate data.
    """
    state = db.query(State).filter_by(code=state_code.upper()).first()
    if not state:
        raise HTTPException(status_code=404, detail=f"State code '{state_code}' not found")

    district = (
        db.query(District)
        .filter_by(state_id=state.state_id, name=district_name)
        .first()
    )
    if not district:
        raise HTTPException(
            status_code=404,
            detail=f"District '{district_name}' not found in {state.name}",
        )

    snapshots = (
        db.query(ClimateSnapshot)
        .filter_by(district_id=district.district_id)
        .order_by(ClimateSnapshot.date)
        .all()
    )

    return {
        "state": state.name,
        "district": district.name,
        "snapshot_count": len(snapshots),
        "snapshots": [
            {
                "date": s.date.isoformat(),
                "rainfall_mm": s.rainfall_mm,
                "temperature_c": s.temperature_c,
                "humidity_pct": s.humidity_pct,
                "aqi": s.aqi,
                "flood_risk": s.flood_risk.value if s.flood_risk else None,
                "is_predicted": s.is_predicted,
                "confidence_score": s.confidence_score,
                "data_quality_score": s.data_quality_score,
                "source_flags": s.source_flags,
                "last_updated": s.last_updated.isoformat() if s.last_updated else None,
            }
            for s in snapshots
        ],
    }
