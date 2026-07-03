from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def get_dashboard_summary(db: Session, state_code: str):

    state = (
        db.query(State)
        .filter(State.code == state_code.upper())
        .first()
    )

    if state is None:
        return None

    district_ids = (
        db.query(District.district_id)
        .filter(District.state_id == state.state_id)
        .subquery()
    )

    total_districts = (
        db.query(func.count(District.district_id))
        .filter(District.state_id == state.state_id)
        .scalar()
    )

    total_records = (
        db.query(func.count(ClimateSnapshot.id))
        .filter(ClimateSnapshot.district_id.in_(district_ids))
        .scalar()
    )

    avg_rainfall = (
        db.query(func.avg(ClimateSnapshot.rainfall_mm))
        .filter(ClimateSnapshot.district_id.in_(district_ids))
        .scalar()
    )

    avg_temperature = (
        db.query(func.avg(ClimateSnapshot.temperature_c))
        .filter(ClimateSnapshot.district_id.in_(district_ids))
        .scalar()
    )

    avg_humidity = (
        db.query(func.avg(ClimateSnapshot.humidity_pct))
        .filter(ClimateSnapshot.district_id.in_(district_ids))
        .scalar()
    )

    latest_date = (
        db.query(func.max(ClimateSnapshot.date))
        .filter(ClimateSnapshot.district_id.in_(district_ids))
        .scalar()
    )

    return {
        "state": state.name,
        "state_code": state.code,
        "districts": total_districts,
        "records": total_records,
        "average_rainfall_mm": round(avg_rainfall or 0,2),
        "average_temperature_c": round(avg_temperature or 0,2),
        "average_humidity_pct": round(avg_humidity or 0,2),
        "latest_data": str(latest_date)
    }
