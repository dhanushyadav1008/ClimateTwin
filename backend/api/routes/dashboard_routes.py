from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.dashboard_service import get_dashboard_summary

router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
)


@router.get("/{state_code}")
def dashboard(state_code: str, db: Session = Depends(get_db)):
    result = get_dashboard_summary(db, state_code)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found"
        )

    return result
