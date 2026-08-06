"""
schemas.py
----------
Pydantic schemas = the "shape" of JSON data going IN and OUT of the API.
"""

from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List
from datetime import datetime


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Optional[str] = "customer"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CourierCreate(BaseModel):
    name: str
    phone: str
    vehicle: Optional[str] = None


class CourierOut(CourierCreate):
    courier_id: int

    model_config = ConfigDict(from_attributes=True)


class ShipmentCreate(BaseModel):
    sender_name: str
    receiver_name: str
    pickup_address: str
    delivery_address: str
    weight: float
    service_type: str


class ShipmentUpdate(BaseModel):
    status: Optional[str] = None
    courier_id: Optional[int] = None


class ShipmentOut(BaseModel):
    shipment_id: int
    tracking_id: str
    sender_name: str
    receiver_name: str
    pickup_address: str
    delivery_address: str
    weight: float
    service_type: str
    status: str
    courier_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ShipmentListOut(BaseModel):
    total: int
    page: int
    limit: int
    results: List[ShipmentOut]


class TrackingUpdate(BaseModel):
    tracking_id: str
    current_location: str
    status: str


class TrackingOut(BaseModel):
    id: int
    tracking_id: str
    current_location: str
    status: str
    updated_time: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionRequest(BaseModel):
    tracking_id: str
    distance_km: Optional[float] = None
    weight: Optional[float] = None
    service_type: Optional[str] = None


class PredictionOut(BaseModel):
    prediction_id: int
    tracking_id: str
    eta: Optional[str] = None
    delay_probability: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)


class ProofCreate(BaseModel):
    tracking_id: str
    otp: Optional[str] = None
    remarks: Optional[str] = None


class ProofOut(BaseModel):
    proof_id: int
    tracking_id: str
    otp: Optional[str] = None
    photo: Optional[str] = None
    remarks: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class AssignCourierRequest(BaseModel):
    tracking_id: str
    courier_id: int


class ComplaintCreate(BaseModel):
    tracking_id: Optional[str] = None
    user_email: Optional[str] = None
    subject: str
    description: str


class ComplaintOut(BaseModel):
    complaint_id: int
    tracking_id: Optional[str] = None
    user_email: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExceptionCreate(BaseModel):
    tracking_id: Optional[str] = None
    exception_type: str
    description: Optional[str] = None


class ExceptionOut(BaseModel):
    exception_id: int
    tracking_id: Optional[str] = None
    exception_type: Optional[str] = None
    description: Optional[str] = None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentCreate(BaseModel):
    tracking_id: Optional[str] = None
    amount: float
    method: Optional[str] = "cod"


class PaymentOut(BaseModel):
    payment_id: int
    tracking_id: Optional[str] = None
    amount: float
    method: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)