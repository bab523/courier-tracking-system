"""
main.py
-------
Entry point. Run with: uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
# from .database import Base, engine
from . import models  # noqa: F401
from .routes import login, shipment, tracking, courier, admin, proof, ai, chatbot, complaint, exception, payment


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Courier Tracking System API",
    description="Backend for the Courier Tracking System (Member 2 scope).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(login.router)
app.include_router(complaint.router)
app.include_router(exception.router)
app.include_router(payment.router)
app.include_router(shipment.router)
app.include_router(tracking.router)
app.include_router(courier.router)
app.include_router(admin.router)
app.include_router(proof.router)
app.include_router(ai.router)
app.include_router(chatbot.router)


@app.get("/", tags=["Health Check"])
def root():
    return {"message": "Courier Tracking System API is running"}