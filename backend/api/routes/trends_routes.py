"""
Trends API — time-series climate readings for a district.

GET /api/v1/trends/{state_code}/{district_name} returns date, rainfall,
temperature, humidity, and flood risk for every ClimateSnapshot on record
for that district, ordered oldest to newest — the source data for trend
charts on the frontend.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.trends_service import get_district_trends

router = APIRouter(
    prefix="/api/v1/trends",
    tags=["Trends"],
)


@router.get("/{state_code}/{district_name}")
def district_trends(state_code: str, district_name: str, db: Session = Depends(get_db)):
    result = get_district_trends(db, state_code, district_name)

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

    return result
