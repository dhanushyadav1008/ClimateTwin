"""
Map API — per-district map data for a state.

GET /api/v1/map/{state_code} returns every district in the state with
its id, name, latest rainfall, latest temperature, latest flood risk,
and geojson reference — the payload the Interactive Map renders.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.session import get_db
from services.map_service import get_state_map_data

router = APIRouter(
    prefix="/api/v1/map",
    tags=["Map"],
)


@router.get("/{state_code}")
def state_map(state_code: str, db: Session = Depends(get_db)):
    result = get_state_map_data(db, state_code)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="State not found"
        )

    return result
