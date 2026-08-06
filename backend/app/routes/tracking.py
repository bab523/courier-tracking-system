"""
routes/tracking.py
-------------------
GET /track/{tracking_id} -> public tracking lookup
PUT /tracking             -> add a new tracking update
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(tags=["Tracking"])


@router.get("/track/{tracking_id}", response_model=List[schemas.TrackingOut])
def track_shipment(tracking_id: str, db: Session = Depends(get_db)):
    shipment = db.query(models.Shipment).filter(models.Shipment.tracking_id == tracking_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Tracking ID not found")

    updates = (
        db.query(models.Tracking)
        .filter(models.Tracking.tracking_id == tracking_id)
        .order_by(models.Tracking.updated_time.desc())
        .all()
    )
    return updates


@router.put("/tracking", response_model=schemas.TrackingOut)
def update_tracking(
    update: schemas.TrackingUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin", "courier")),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.tracking_id == update.tracking_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Tracking ID not found")

    new_update = models.Tracking(
        tracking_id=update.tracking_id,
        current_location=update.current_location,
        status=update.status,
    )
    db.add(new_update)
    shipment.status = update.status

    db.commit()
    db.refresh(new_update)
    return new_update