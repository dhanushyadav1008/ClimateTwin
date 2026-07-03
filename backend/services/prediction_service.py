from sqlalchemy.orm import Session
from sqlalchemy import func

from database.models import (
    State,
    District,
    ModelPrediction,
    ModelRegistry,
)


def get_district_predictions(db: Session, state_code: str, district_name: str):
    """
    Returns the model prediction history for a district — predicted
    rainfall, predicted flood risk, confidence, prediction date, and
    the model version that produced each prediction — newest first.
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

    predictions = (
        db.query(ModelPrediction, ModelRegistry)
        .join(ModelRegistry, ModelPrediction.model_id == ModelRegistry.model_id)
        .filter(ModelPrediction.district_id == district.district_id)
        .order_by(ModelPrediction.date.desc())
        .all()
    )

    return {
        "state": state.name,
        "state_code": state.code,
        "district": district.name,
        "district_id": district.district_id,
        "prediction_count": len(predictions),
        "predictions": [
            {
                "prediction_date": pred.date.isoformat(),
                "predicted_rainfall_mm": pred.rainfall_pred_mm,
                "predicted_flood_risk": pred.flood_risk_pred.value if pred.flood_risk_pred else None,
                "confidence_score": pred.confidence_score,
                "model_version": model.version,
                "model_name": model.name,
                "predicted_on": pred.predicted_on.isoformat() if pred.predicted_on else None,
            }
            for pred, model in predictions
        ],
    }
