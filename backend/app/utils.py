"""
utils.py
--------
Small helper functions.
"""

import random
import string
import uuid


def generate_tracking_id() -> str:
    return f"TRK-{uuid.uuid4().hex[:8].upper()}"


def generate_otp(length: int = 4) -> str:
    return "".join(random.choices(string.digits, k=length))