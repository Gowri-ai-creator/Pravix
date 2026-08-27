"""
PRAVIX — Clinical Pydantic Schemas

Request/response shapes for vitals, symptoms, triage, and consultations.
"""

from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.enums import RiskLevel, ConsultationStatus


# --- Vital Record ---

class VitalRecordCreate(BaseModel):
    """Schema for recording patient vitals with strict range validation."""
    patient_id: int
    temperature: Optional[float] = Field(None, ge=30.0, le=45.0, description="Temperature in °C (30.0 - 45.0)")
    pulse: Optional[int] = Field(None, ge=30, le=220, description="Pulse rate in bpm (30 - 220)")
    spo2: Optional[int] = Field(None, ge=0, le=100, description="SpO2 saturation % (0 - 100)")
    bp_systolic: Optional[int] = Field(None, ge=50, le=250, description="Systolic BP in mmHg (50 - 250)")
    bp_diastolic: Optional[int] = Field(None, ge=30, le=150, description="Diastolic BP in mmHg (30 - 150)")


class VitalRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    temperature: Optional[float] = None
    pulse: Optional[int] = None
    spo2: Optional[int] = None
    bp_systolic: Optional[int] = None
    bp_diastolic: Optional[int] = None
    recorded_at: datetime


# --- Symptom Record ---

class SymptomRecordCreate(BaseModel):
    """Schema for submitting patient symptoms."""
    patient_id: int
    symptom_text: str
    duration_days: Optional[int] = None
    language: str = "en"


class SymptomRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    symptom_text: str
    extracted_symptoms: Optional[Any] = None  # JSON
    duration_days: Optional[int] = None
    language: str
    recorded_at: datetime


# --- Triage Result ---

class TriageResultCreate(BaseModel):
    patient_id: int
    risk_level: RiskLevel
    rule_trace: Optional[Any] = None  # JSON


class TriageResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    risk_level: RiskLevel
    rule_trace: Optional[Any] = None
    created_at: datetime


# --- Consultation ---

class ConsultationCreate(BaseModel):
    patient_id: int
    doctor_id: int
    notes: Optional[str] = None


class ConsultationUpdate(BaseModel):
    status: Optional[ConsultationStatus] = None
    notes: Optional[str] = None


class ConsultationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    status: ConsultationStatus
    notes: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
