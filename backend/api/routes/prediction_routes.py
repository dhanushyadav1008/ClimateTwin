"""
Prediction API — model prediction history for a district.

GET /api/v1/predictions/{state_code}/{district_name} returns predicted
rainfall, predicted flood risk, confidence, prediction date, and model
version for every ModelPrediction on record for that district.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.prediction_service import get_district_predictions

router = APIRouter(
    prefix="/api/v1/predictions",
    tags=["Predictions"],
)


@router.get("/{state_code}/{district_name}")
def district_predictions(state_code: str, district_name: str, db: Session = Depends(get_db)):
    result = get_district_predictions(db, state_code, district_name)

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
