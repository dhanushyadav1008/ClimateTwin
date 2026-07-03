from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def get_district_analytics(db: Session, state_code: str, district_name: str):
    """
    Returns aggregated climate statistics for a district.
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

    # Aggregate statistics
    stats = (
        db.query(
            func.count(ClimateSnapshot.id).label("records"),
            func.avg(ClimateSnapshot.rainfall_mm).label("avg_rainfall"),
            func.min(ClimateSnapshot.rainfall_mm).label("min_rainfall"),
            func.max(ClimateSnapshot.rainfall_mm).label("max_rainfall"),
            func.avg(ClimateSnapshot.temperature_c).label("avg_temperature"),
            func.min(ClimateSnapshot.temperature_c).label("min_temperature"),
            func.max(ClimateSnapshot.temperature_c).label("max_temperature"),
            func.avg(ClimateSnapshot.humidity_pct).label("avg_humidity"),
            func.min(ClimateSnapshot.humidity_pct).label("min_humidity"),
            func.max(ClimateSnapshot.humidity_pct).label("max_humidity"),
            func.min(ClimateSnapshot.date).label("start_date"),
            func.max(ClimateSnapshot.date).label("end_date"),
        )
        .filter(
            ClimateSnapshot.district_id == district.district_id
        )
        .one()
    )

    return {
        "state": state.name,
        "state_code": state.code,
        "district": district.name,
        "district_id": district.district_id,
        "records": stats.records,
        "rainfall_mm": {
            "average": round(stats.avg_rainfall or 0, 2),
            "minimum": round(stats.min_rainfall or 0, 2),
            "maximum": round(stats.max_rainfall or 0, 2),
        },
        "temperature_c": {
            "average": round(stats.avg_temperature or 0, 2),
            "minimum": round(stats.min_temperature or 0, 2),
            "maximum": round(stats.max_temperature or 0, 2),
        },
        "humidity_pct": {
            "average": round(stats.avg_humidity or 0, 2),
            "minimum": round(stats.min_humidity or 0, 2),
            "maximum": round(stats.max_humidity or 0, 2),
        },
        "data_range": {
            "start": str(stats.start_date),
            "end": str(stats.end_date),
        },
    }
