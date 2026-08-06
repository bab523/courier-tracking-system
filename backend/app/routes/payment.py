"""
routes/payment.py
------------------
POST /payment          -> record a payment (simulated, no real gateway)
GET  /payment/{tracking_id} -> check payment status for a shipment
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/payment", tags=["Payments"])


@router.post("", response_model=schemas.PaymentOut, status_code=201)
def make_payment(
    payment: schemas.PaymentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    new_payment = models.Payment(
        tracking_id=payment.tracking_id,
        amount=payment.amount,
        method=payment.method,
        status="paid",  # simulated — treat every submitted payment as successful
    )
    db.add(new_payment)
    db.commit()
    db.refresh(new_payment)
    return new_payment


@router.get("/{tracking_id}", response_model=schemas.PaymentOut)
def get_payment_status(
    tracking_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    payment = db.query(models.Payment).filter(models.Payment.tracking_id == tracking_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="No payment found for this shipment")
    return payment