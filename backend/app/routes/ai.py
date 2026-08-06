"""
routes/ai.py
------------
POST /predict -> ETA + delay probability. Falls back to a formula
if model.pkl isn't in app/ai_model/ yet.
"""

import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(tags=["AI Prediction"])

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "ai_model", "model.pkl")
_model = None


def load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        import joblib
        _model = joblib.load(MODEL_PATH)
    return _model


def fallback_prediction(distance_km: float, weight: float, service_type: str):
    base_hours = (distance_km or 50) / 40
    if service_type == "express":
        base_hours *= 0.5
    delay_probability = min(0.9, 0.05 + (weight or 1) * 0.01)
    return round(base_hours, 1), round(delay_probability, 2)


@router.post("/predict", response_model=schemas.PredictionOut, status_code=201)
def predict(
    request: schemas.PredictionRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    shipment = db.query(models.Shipment).filter(
        models.Shipment.tracking_id == request.tracking_id
    ).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    model = load_model()

    if model is not None:
        features = [[
            request.distance_km or 0,
            request.weight or shipment.weight,
        ]]
        result = model.predict(features)
        eta_hours = float(result[0][0]) if hasattr(result[0], "__len__") else float(result[0])
        delay_probability = float(result[0][1]) if hasattr(result[0], "__len__") else 0.1
    else:
        eta_hours, delay_probability = fallback_prediction(
            request.distance_km, request.weight or shipment.weight, request.service_type
        )

    prediction = models.AIPrediction(
        tracking_id=request.tracking_id,
        eta=f"{eta_hours} hours",
        delay_probability=delay_probability,
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    return prediction