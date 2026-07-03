"""
Alert API — active climate alerts for a state.

GET /api/v1/alerts/{state_code} returns every alert raised across all
districts in the state, newest first.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.alert_service import get_state_alerts

router = APIRouter(
    prefix="/api/v1/alerts",
    tags=["Alerts"],
)


@router.get("/{state_code}")
def state_alerts(state_code: str, db: Session = Depends(get_db)):
    result = get_state_alerts(db, state_code)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found"
        )

    return result
