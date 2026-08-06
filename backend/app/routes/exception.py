"""
routes/exception.py
--------------------
POST /exception       -> report a delivery exception
GET  /exception        -> list all exceptions
PUT  /exception/{id}   -> update exception status (admin only)
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db

router = APIRouter(prefix="/exception", tags=["Exceptions"])


@router.post("", response_model=schemas.ExceptionOut, status_code=201)
def report_exception(
    exception_in: schemas.ExceptionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    new_exception = models.Exception_(
        tracking_id=exception_in.tracking_id,
        exception_type=exception_in.exception_type,
        description=exception_in.description,
        status="reported",
    )
    db.add(new_exception)
    db.commit()
    db.refresh(new_exception)
    return new_exception


@router.get("", response_model=List[schemas.ExceptionOut])
def list_exceptions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return db.query(models.Exception_).all()


@router.put("/{exception_id}", response_model=schemas.ExceptionOut)
def update_exception_status(
    exception_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    exception_obj = db.query(models.Exception_).filter(models.Exception_.exception_id == exception_id).first()
    if not exception_obj:
        raise HTTPException(status_code=404, detail="Exception not found")
    exception_obj.status = status
    db.commit()
    db.refresh(exception_obj)
    return exception_obj