from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def _district_summary(db: Session, state, district_name: str):
    """
    Internal helper — builds one district's comparison block
    (rainfall, temperature, humidity, records, latest risk).
    Returns None if the district doesn't exist in the given state.
    """

    district = (
        db.query(District)
        .filter(
            District.state_id == state.state_id,
            func.lower(District.name) == district_name.lower(),
        )
        .first()
    )

    if district is None:
        return None

    stats = (
        db.query(
            func.count(ClimateSnapshot.id).label("records"),
            func.avg(ClimateSnapshot.rainfall_mm).label("avg_rainfall"),
            func.avg(ClimateSnapshot.temperature_c).label("avg_temperature"),
            func.avg(ClimateSnapshot.humidity_pct).label("avg_humidity"),
        )
        .filter(ClimateSnapshot.district_id == district.district_id)
        .one()
    )

    latest_snapshot = (
        db.query(ClimateSnapshot)
        .filter(ClimateSnapshot.district_id == district.district_id)
        .order_by(ClimateSnapshot.date.desc())
        .first()
    )

    return {
        "district": district.name,
        "district_id": district.district_id,
        "records": stats.records,
        "average_rainfall_mm": round(stats.avg_rainfall or 0, 2),
        "average_temperature_c": round(stats.avg_temperature or 0, 2),
        "average_humidity_pct": round(stats.avg_humidity or 0, 2),
        "latest_flood_risk": (
            latest_snapshot.flood_risk.value
            if latest_snapshot and latest_snapshot.flood_risk
            else None
        ),
    }


def compare_districts(db: Session, state_code: str, district1: str, district2: str):
    """
    Returns a side-by-side comparison of two districts within the same
    state: average rainfall, temperature, humidity, record counts, and
    latest flood risk for each.
    """

    # Find state
    state = (
        db.query(State)
        .filter(State.code == state_code.upper())
        .first()
    )

    if state is None:
        return None

    summary_1 = _district_summary(db, state, district1)
    summary_2 = _district_summary(db, state, district2)

    if summary_1 is None or summary_2 is None:
        return {
            "error": "district_not_found"
        }

    return {
        "state": state.name,
        "state_code": state.code,
        "comparison": [summary_1, summary_2],
    }
