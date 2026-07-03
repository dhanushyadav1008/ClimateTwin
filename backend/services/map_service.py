from sqlalchemy.orm import Session

from database.models import (
    State,
    District,
    ClimateSnapshot,
)


def get_state_map_data(db: Session, state_code: str):
    """
    Returns every district in a state with its latest rainfall,
    temperature, flood risk, and geojson reference — the payload the
    Interactive Map view renders as markers/regions.
    """

    # Find state
    state = (
        db.query(State)
        .filter(State.code == state_code.upper())
        .first()
    )

    if state is None:
        return None

    districts = (
        db.query(District)
        .filter(District.state_id == state.state_id)
        .order_by(District.name)
        .all()
    )

    features = []
    for district in districts:
        latest_snapshot = (
            db.query(ClimateSnapshot)
            .filter(ClimateSnapshot.district_id == district.district_id)
            .order_by(ClimateSnapshot.date.desc())
            .first()
        )

        features.append({
            "district_id": district.district_id,
            "district_name": district.name,
            "latest_rainfall_mm": latest_snapshot.rainfall_mm if latest_snapshot else None,
            "latest_temperature_c": latest_snapshot.temperature_c if latest_snapshot else None,
            "latest_flood_risk": (
                latest_snapshot.flood_risk.value
                if latest_snapshot and latest_snapshot.flood_risk
                else None
            ),
            "geojson_ref": district.geojson_ref,
        })

    return {
        "state": state.name,
        "state_code": state.code,
        "district_count": len(features),
        "districts": features,
    }
