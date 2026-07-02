import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database.session import get_db
from database.models import State

router = APIRouter(prefix="/api/v1", tags=["states"])


@router.get("/states")
def list_states(db: Session = Depends(get_db)):
    states = (
        db.query(State)
        .order_by(State.name)
        .all()
    )

    return {
        "count": len(states),
        "states": [
            {
                "state_id": s.state_id,
                "name": s.name,
                "code": s.code,
            }
            for s in states
        ],
    }
