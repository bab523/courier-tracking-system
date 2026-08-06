"""
routes/chatbot.py
------------------
A simple rule-based chatbot for courier support.
POST /chatbot -> takes a user message, returns a reply.

This is intentionally NOT connected to a paid AI service (like OpenAI).
It uses keyword matching and looks up real data from your database
when someone asks about a tracking ID.
"""

import re
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from .. import models
from ..database import get_db

router = APIRouter(tags=["Chatbot"])


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


TRACKING_ID_PATTERN = re.compile(r"TRK-[A-Z0-9]{6,}", re.IGNORECASE)


@router.post("/chatbot", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    text = request.message.strip().lower()

    # 1. Check if the message contains a tracking ID -> look it up for real
    match = TRACKING_ID_PATTERN.search(request.message.upper())
    if match:
        tracking_id = match.group(0)
        shipment = db.query(models.Shipment).filter(
            models.Shipment.tracking_id == tracking_id
        ).first()
        if shipment:
            return ChatResponse(
                reply=(
                    f"Shipment {tracking_id} is currently '{shipment.status}'. "
                    f"It's headed from {shipment.sender_name} to {shipment.receiver_name}. "
                    f"You can see the full location history in the Tracking tab."
                )
            )
        else:
            return ChatResponse(
                reply=f"I couldn't find any shipment with tracking ID {tracking_id}. "
                      f"Please double check the ID and try again."
            )

    # 2. Greetings
    if any(word in text for word in ["hi", "hello", "hey", "namaste"]):
        return ChatResponse(
            reply="Hi! I'm the Courier Assistant. I can help you track a shipment, "
                  "tell you how to book one, or answer questions about delivery times. "
                  "What do you need?"
        )

    # 3. How to book
    if "book" in text or ("shipment" in text and "how" in text):
        return ChatResponse(
            reply="To book a shipment, go to the Shipments tab and click "
                  "'+ New Shipment'. Fill in sender, receiver, addresses, weight, "
                  "and service type — you'll get a tracking ID right away."
        )

    # 4. Tracking help (no ID given)
    if "track" in text:
        return ChatResponse(
            reply="Sure — just send me your tracking ID (it looks like TRK-XXXXXXXX) "
                  "and I'll look up its current status for you."
        )

    # 5. Delivery time / ETA
    if "eta" in text or "delivery time" in text or "how long" in text:
        return ChatResponse(
            reply="Delivery time depends on the service type and distance. "
                  "Try the ETA Predictor tab — enter your tracking ID and distance "
                  "to get an estimated delivery time and delay risk."
        )

    # 6. Contact / human help
    if "human" in text or "agent" in text or "support" in text or "contact" in text:
        return ChatResponse(
            reply="For anything I can't help with, please reach our support team "
                  "at support@couriertracking.example or call our helpline."
        )

    # 7. Fallback
    return ChatResponse(
        reply="I'm not sure I understood that. Try asking me to 'track TRK-XXXXXXXX', "
              "'how to book a shipment', or 'what's my delivery time'."
    )