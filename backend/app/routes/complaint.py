"""
routes/complaint.py
--------------------
POST /complaint       -> raise a complaint
GET  /complaint        -> list all complaints
PUT  /complaint/{id}   -> update complaint status (admin only)
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/complaint", tags=["Complaints"])


@router.post("", response_model=schemas.ComplaintOut, status_code=201)
def raise_complaint(
    complaint: schemas.ComplaintCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    new_complaint = models.Complaint(
        tracking_id=complaint.tracking_id,
        user_email=complaint.user_email or current_user.email,
        subject=complaint.subject,
        description=complaint.description,
        status="open",
    )
    db.add(new_complaint)
    db.commit()
    db.refresh(new_complaint)
    return new_complaint


@router.get("", response_model=List[schemas.ComplaintOut])
def list_complaints(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return db.query(models.Complaint).all()


@router.put("/{complaint_id}", response_model=schemas.ComplaintOut)
def update_complaint_status(
    complaint_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    complaint = db.query(models.Complaint).filter(models.Complaint.complaint_id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    complaint.status = status
    db.commit()
    db.refresh(complaint)
    return complaint