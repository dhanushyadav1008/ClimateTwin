from sqlalchemy.orm import Session

from database.models import (
    State,
    District,
    Alert,
)


def get_state_alerts(db: Session, state_code: str):
    """
    Returns every alert raised for districts within a state, newest
    (by triggered_on date) first.
    """

    # Find state
    state = (
        db.query(State)
        .filter(State.code == state_code.upper())
        .first()
    )

    if state is None:
        return None

    alerts = (
        db.query(Alert, District)
        .join(District, Alert.district_id == District.district_id)
        .filter(District.state_id == state.state_id)
        .order_by(Alert.triggered_on.desc())
        .all()
    )

    return {
        "state": state.name,
        "state_code": state.code,
        "alert_count": len(alerts),
        "alerts": [
            {
                "alert_id": alert.id,
                "district": district.name,
                "district_id": district.district_id,
                "type": alert.type.value,
                "severity": alert.severity.value,
                "triggered_on": alert.triggered_on.isoformat(),
                "message": alert.message,
            }
            for alert, district in alerts
        ],
    }
