"""
PRAVIX — Patient Pydantic Schemas

Request/response shapes for Patient API endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from backend.app.models.enums import Gender


# --- Patient ---

class PatientCreate(BaseModel):
    """Schema for creating a new patient."""
    name: str
    age: Optional[int] = None
    gender: Optional[Gender] = None
    language_pref: str = "en"
    contact: Optional[str] = None
    user_id: Optional[int] = None


class PatientUpdate(BaseModel):
    """Schema for updating patient info."""
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[Gender] = None
    language_pref: Optional[str] = None
    contact: Optional[str] = None


class PatientOut(BaseModel):
    """Schema for returning patient data."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    name: str
    age: Optional[int] = None
    gender: Optional[Gender] = None
    language_pref: str
    contact: Optional[str] = None
    created_at: datetime


# --- Consent ---

class ConsentCreate(BaseModel):
    patient_id: int
    consent_type: str
    granted: bool = False


class ConsentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    consent_type: str
    granted: bool
    timestamp: datetime


# --- Medical History ---

class MedicalHistoryCreate(BaseModel):
    patient_id: int
    condition: str
    notes: Optional[str] = None


class MedicalHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    condition: str
    notes: Optional[str] = None
    recorded_at: datetime


# --- Allergy ---

class AllergyCreate(BaseModel):
    patient_id: int
    allergy_name: str


class AllergyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    allergy_name: str
