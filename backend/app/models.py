"""
models.py
---------
SQLAlchemy ORM models. Each class = one table in PostgreSQL.
"""

from sqlalchemy import (
    Column, Integer, String, Float, ForeignKey, DateTime, Text
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="customer")


class Courier(Base):
    __tablename__ = "couriers"

    courier_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False)
    vehicle = Column(String(50), nullable=True)

    shipments = relationship("Shipment", back_populates="courier")


class Shipment(Base):
    __tablename__ = "shipments"

    shipment_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), unique=True, index=True, nullable=False)
    sender_name = Column(String(100), nullable=False)
    receiver_name = Column(String(100), nullable=False)
    pickup_address = Column(Text, nullable=False)
    delivery_address = Column(Text, nullable=False)
    weight = Column(Float, nullable=False)
    service_type = Column(String(30), nullable=False)
    status = Column(String(30), nullable=False, default="booked")
    courier_id = Column(Integer, ForeignKey("couriers.courier_id"), nullable=True)
    otp = Column(String(10), nullable=True)

    courier = relationship("Courier", back_populates="shipments")
    tracking_updates = relationship("Tracking", back_populates="shipment")
    prediction = relationship("AIPrediction", back_populates="shipment", uselist=False)
    proof = relationship("ProofOfDelivery", back_populates="shipment", uselist=False)


class Tracking(Base):
    __tablename__ = "tracking"

    id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=False)
    current_location = Column(String(150), nullable=False)
    status = Column(String(30), nullable=False)
    updated_time = Column(DateTime(timezone=True), server_default=func.now())

    shipment = relationship("Shipment", back_populates="tracking_updates")


class AIPrediction(Base):
    __tablename__ = "ai_predictions"

    prediction_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=False)
    eta = Column(String(50), nullable=True)
    delay_probability = Column(Float, nullable=True)

    shipment = relationship("Shipment", back_populates="prediction")


class ProofOfDelivery(Base):
    __tablename__ = "proof_of_delivery"

    proof_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=False)
    otp = Column(String(10), nullable=True)
    photo = Column(String(255), nullable=True)
    remarks = Column(Text, nullable=True)

    shipment = relationship("Shipment", back_populates="proof")


class Complaint(Base):
    __tablename__ = "complaints"

    complaint_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=True)
    user_email = Column(String(120), nullable=True)
    subject = Column(String(150), nullable=True)
    description = Column(Text, nullable=True)
    status = Column(String(30), default="open")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Exception_(Base):
    __tablename__ = "exceptions"

    exception_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=True)
    exception_type = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    status = Column(String(30), default="reported")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Payment(Base):
    __tablename__ = "payments"

    payment_id = Column(Integer, primary_key=True, index=True)
    tracking_id = Column(String(30), ForeignKey("shipments.tracking_id"), nullable=True)
    amount = Column(Float, nullable=False)
    method = Column(String(30), default="cod")
    status = Column(String(30), default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())