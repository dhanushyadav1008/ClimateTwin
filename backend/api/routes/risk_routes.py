"""
Risk API — latest flood-risk assessment for a district.

GET /api/v1/risk/{state_code}/{district_name} returns the latest flood
risk category, susceptibility index, rainfall, confidence, and data
quality score from the most recent ClimateSnapshot for that district.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.risk_service import get_district_risk

router = APIRouter(
    prefix="/api/v1/risk",
    tags=["Risk"],
)


@router.get("/{state_code}/{district_name}")
def district_risk(state_code: str, district_name: str, db: Session = Depends(get_db)):
    result = get_district_risk(db, state_code, district_name)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found"
        )

    if result.get("error") == "district_not_found":
        raise HTTPException(
            status_code=404,
            detail="District not found"
        )

    if result.get("error") == "no_snapshot_data":
        raise HTTPException(
            status_code=404,
            detail="No climate snapshot data available for this district"
        )

    return result
