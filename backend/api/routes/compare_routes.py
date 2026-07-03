"""
Compare API — side-by-side comparison of two districts.

GET /api/v1/compare?state_code=..&district1=..&district2=.. returns
average rainfall, temperature, humidity, record counts, and latest
flood risk for each of the two districts, within the same state.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.session import get_db
from services.compare_service import compare_districts

router = APIRouter(
    prefix="/api/v1/compare",
    tags=["Compare"],
)


@router.get("")
def compare(
    state_code: str = Query(..., description="State code, e.g. MH"),
    district1: str = Query(..., description="First district name"),
    district2: str = Query(..., description="Second district name"),
    db: Session = Depends(get_db),
):
    result = compare_districts(db, state_code, district1, district2)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found"
        )

    if result.get("error") == "district_not_found":
        raise HTTPException(
            status_code=404,
            detail="One or both districts not found"
        )

    return result
