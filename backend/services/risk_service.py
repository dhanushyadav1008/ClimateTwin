from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def get_district_risk(db: Session, state_code: str, district_name: str):
    """
    Returns the latest flood-risk snapshot for a district — flood risk
    category, susceptibility index, rainfall, confidence, and data
    quality — based on the most recent ClimateSnapshot record.
    """

    # Find state
    state = (
        db.query(State)
        .filter(State.code == state_code.upper())
        .first()
    )

    if state is None:
        return None

    # Find district
    district = (
        db.query(District)
        .filter(
            District.state_id == state.state_id,
            func.lower(District.name) == district_name.lower(),
        )
        .first()
    )

    if district is None:
        return {
            "error": "district_not_found"
        }

    latest_snapshot = (
        db.query(ClimateSnapshot)
        .filter(ClimateSnapshot.district_id == district.district_id)
        .order_by(ClimateSnapshot.date.desc())
        .first()
    )

    if latest_snapshot is None:
        return {
            "error": "no_snapshot_data"
        }

    return {
        "state": state.name,
        "state_code": state.code,
        "district": district.name,
        "district_id": district.district_id,
        "snapshot_date": latest_snapshot.date.isoformat(),
        "flood_risk": latest_snapshot.flood_risk.value if latest_snapshot.flood_risk else None,
        "flood_susceptibility_index": latest_snapshot.flood_susceptibility_index,
        "rainfall_mm": latest_snapshot.rainfall_mm,
        "confidence_score": latest_snapshot.confidence_score,
        "data_quality_score": latest_snapshot.data_quality_score,
    }
