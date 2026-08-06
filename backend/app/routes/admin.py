"""
routes/admin.py
----------------
GET /dashboard -> summary stats.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models, auth
from ..database import get_db

router = APIRouter(tags=["Admin"])


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_role("admin")),
):
    total_shipments = db.query(func.count(models.Shipment.shipment_id)).scalar()
    total_couriers = db.query(func.count(models.Courier.courier_id)).scalar()
    total_users = db.query(func.count(models.User.id)).scalar()

    status_counts = (
        db.query(models.Shipment.status, func.count(models.Shipment.shipment_id))
        .group_by(models.Shipment.status)
        .all()
    )

    return {
        "total_shipments": total_shipments,
        "total_couriers": total_couriers,
        "total_users": total_users,
        "shipments_by_status": {status: count for status, count in status_counts},
    }