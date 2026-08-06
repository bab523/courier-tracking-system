"""
routes/shipment.py
-------------------
Full CRUD for shipments.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from ..utils import generate_tracking_id

router = APIRouter(prefix="/shipment", tags=["Shipments"])


@router.post("", response_model=schemas.ShipmentOut, status_code=201)
def book_shipment(
    shipment: schemas.ShipmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    new_shipment = models.Shipment(
        tracking_id=generate_tracking_id(),
        sender_name=shipment.sender_name,
        receiver_name=shipment.receiver_name,
        pickup_address=shipment.pickup_address,
        delivery_address=shipment.delivery_address,
        weight=shipment.weight,
        service_type=shipment.service_type,
        status="booked",
    )
    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)
    return new_shipment


@router.get("", response_model=schemas.ShipmentListOut)
def list_shipments(
    search: str = None,
    status: str = None,
    page: int = 1,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    query = db.query(models.Shipment)

    if search:
        query = query.filter(
            (models.Shipment.tracking_id.ilike(f"%{search}%")) |
            (models.Shipment.sender_name.ilike(f"%{search}%")) |
            (models.Shipment.receiver_name.ilike(f"%{search}%"))
        )
    if status:
        query = query.filter(models.Shipment.status == status)

    total = query.count()
    results = query.offset((page - 1) * limit).limit(limit).all()

    return {"total": total, "page": page, "limit": limit, "results": results}


@router.get("/{shipment_id}", response_model=schemas.ShipmentOut)
def get_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.shipment_id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@router.put("/{shipment_id}", response_model=schemas.ShipmentOut)
def update_shipment(
    shipment_id: int,
    updates: schemas.ShipmentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.shipment_id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    if updates.status is not None:
        shipment.status = updates.status
    if updates.courier_id is not None:
        shipment.courier_id = updates.courier_id

    db.commit()
    db.refresh(shipment)
    return shipment


@router.delete("/{shipment_id}", status_code=204)
def delete_shipment(
    shipment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.shipment_id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    db.delete(shipment)
    db.commit()
    return None