"""
District routes — Slice 2 verification endpoint.

GET /api/v1/districts returns every district currently loaded, along with
a raw-record count, so we can confirm via the API (not just direct DB
queries) that the ETL pipeline actually populated the database correctly.
"""

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from database.session import get_db
from database.models import District, State, RawClimateRecord
from services.district_analytics_service import get_district_analytics
router = APIRouter(prefix="/api/v1", tags=["districts"])


@router.get("/districts")
def list_districts(db: Session = Depends(get_db)):
    """
    Returns all districts currently in the database, with their state
    and a count of raw climate records loaded for each — proves the
    ETL pipeline's Load stage actually worked, end to end.
    """
    results = (
        db.query(
            District.district_id,
            District.name.label("district_name"),
            State.name.label("state_name"),
            State.code.label("state_code"),
            func.count(RawClimateRecord.id).label("raw_record_count"),
        )
        .join(State, District.state_id == State.state_id)
        .outerjoin(RawClimateRecord, RawClimateRecord.district_id == District.district_id)
        .group_by(District.district_id)
        .order_by(District.name)
        .all()
    )

    return {
        "count": len(results),
        "districts": [
            {
                "district_id": r.district_id,
                "district_name": r.district_name,
                "state_name": r.state_name,
                "state_code": r.state_code,
                "raw_record_count": r.raw_record_count,
            }
            for r in results
        ],
    }
@router.get("/districts/{state_code}/{district_name}")
def district_analytics(
    state_code: str,
    district_name: str,
    db: Session = Depends(get_db),
):
    """
    Returns aggregated analytics for a district.
    """

    result = get_district_analytics(
        db,
        state_code,
        district_name,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found",
        )

    if result.get("error") == "district_not_found":
        raise HTTPException(
            status_code=404,
            detail="District not found",
        )

    return result
