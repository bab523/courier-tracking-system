"""
routes/courier.py
------------------
CRUD for couriers, plus POST /assign-courier.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(tags=["Couriers"])


@router.post("/courier", response_model=schemas.CourierOut, status_code=201)
def create_courier(
    courier: schemas.CourierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    new_courier = models.Courier(**courier.model_dump())
    db.add(new_courier)
    db.commit()
    db.refresh(new_courier)
    return new_courier


@router.get("/courier", response_model=List[schemas.CourierOut])
def list_couriers(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return db.query(models.Courier).all()


@router.post("/assign-courier", response_model=schemas.ShipmentOut)
def assign_courier(
    request: schemas.AssignCourierRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    shipment = db.query(models.Shipment).filter(
        models.Shipment.tracking_id == request.tracking_id
    ).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    courier = db.query(models.Courier).filter(
        models.Courier.courier_id == request.courier_id
    ).first()
    if not courier:
        raise HTTPException(status_code=404, detail="Courier not found")

    shipment.courier_id = courier.courier_id
    shipment.status = "assigned"
    db.commit()
    db.refresh(shipment)
    return shipment