"""
routes/proof.py
----------------
POST /proof                      -> submit proof of delivery
GET  /proof/{tracking}           -> fetch proof of delivery
POST /proof/generate-otp/{id}    -> generate OTP before delivery
"""

import os
import shutil
import uuid
import random

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/proof", tags=["Proof of Delivery"])

UPLOAD_DIR = "uploads/proof_photos"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/generate-otp/{tracking_id}")
def generate_otp(
    tracking_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin", "courier")),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.tracking_id == tracking_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    otp_code = str(random.randint(100000, 999999))
    shipment.otp = otp_code
    db.commit()

    return {"tracking_id": tracking_id, "otp": otp_code}


@router.post("", response_model=schemas.ProofOut, status_code=201)
def submit_proof(
    tracking_id: str = Form(...),
    otp: str = Form(None),
    remarks: str = Form(None),
    photo: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin", "courier")),
):
    shipment = db.query(models.Shipment).filter(models.Shipment.tracking_id == tracking_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    if shipment.otp is None or otp != shipment.otp:
        raise HTTPException(status_code=400, detail="Invalid or missing OTP")

    photo_path = None
    if photo is not None:
        ext = os.path.splitext(photo.filename)[1]
        filename = f"{uuid.uuid4().hex}{ext}"
        photo_path = os.path.join(UPLOAD_DIR, filename)
        with open(photo_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)

    new_proof = models.ProofOfDelivery(
        tracking_id=tracking_id,
        otp=otp,
        photo=photo_path,
        remarks=remarks,
    )
    db.add(new_proof)
    shipment.status = "delivered"
    shipment.otp = None  # clear OTP so it can't be reused

    db.commit()
    db.refresh(new_proof)
    return new_proof


@router.get("/{tracking_id}", response_model=schemas.ProofOut)
def get_proof(
    tracking_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    proof = db.query(models.ProofOfDelivery).filter(
        models.ProofOfDelivery.tracking_id == tracking_id
    ).first()
    if not proof:
        raise HTTPException(status_code=404, detail="No proof of delivery found")
    return proof