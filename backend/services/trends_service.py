from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def get_district_trends(db: Session, state_code: str, district_name: str):
    """
    Returns the full time series of climate readings for a district —
    date, rainfall, temperature, humidity, and flood risk — ordered
    oldest to newest, for use in trend charts.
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

    snapshots = (
        db.query(ClimateSnapshot)
        .filter(ClimateSnapshot.district_id == district.district_id)
        .order_by(ClimateSnapshot.date)
        .all()
    )

    return {
        "state": state.name,
        "state_code": state.code,
        "district": district.name,
        "district_id": district.district_id,
        "record_count": len(snapshots),
        "trends": [
            {
                "date": s.date.isoformat(),
                "rainfall_mm": s.rainfall_mm,
                "temperature_c": s.temperature_c,
                "humidity_pct": s.humidity_pct,
                "flood_risk": s.flood_risk.value if s.flood_risk else None,
            }
            for s in snapshots
        ],
    }
