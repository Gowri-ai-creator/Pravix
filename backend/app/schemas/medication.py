"""
PRAVIX — Medication Pydantic Schemas

Request/response shapes for prescriptions and dispensing.

GUARDRAIL: PrescriptionCreate requires doctor_id — no optional/nullable.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.app.models.enums import PrescriptionStatus


# --- Prescription ---

class PrescriptionCreate(BaseModel):
    """
    Schema for creating a prescription.
    doctor_id is REQUIRED — enforces the guardrail that only doctors prescribe.
    """
    patient_id: int
    doctor_id: int       # REQUIRED — guardrail
    medicine_id: int
    dose: Optional[str] = None
    duration: Optional[str] = None
    quantity: Optional[int] = None


class PrescriptionUpdate(BaseModel):
    """Schema for updating prescription status (e.g. authorized, dispensed)."""
    status: PrescriptionStatus


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    medicine_id: int
    dose: Optional[str] = None
    duration: Optional[str] = None
    quantity: Optional[int] = None
    status: PrescriptionStatus
    timestamp: datetime
