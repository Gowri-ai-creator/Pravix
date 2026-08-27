"""
PRAVIX — Clinical Models

Vitals, symptoms, AI assessments, triage results, consultations, doctor actions.
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, Float, String, Text, DateTime, ForeignKey, JSON,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from backend.app.db.database import Base
from backend.app.models.enums import RiskLevel, ConsultationStatus


class VitalRecord(Base):
    __tablename__ = "vital_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    temperature = Column(Float, nullable=True)       # °C
    pulse = Column(Integer, nullable=True)            # bpm
    spo2 = Column(Integer, nullable=True)             # %
    bp_systolic = Column(Integer, nullable=True)      # mmHg
    bp_diastolic = Column(Integer, nullable=True)     # mmHg
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="vital_records")


class SymptomRecord(Base):
    __tablename__ = "symptom_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    symptom_text = Column(Text, nullable=False)  # raw patient-reported text
    extracted_symptoms = Column(JSON, nullable=True)  # AI-extracted structured output
    duration_days = Column(Integer, nullable=True)
    language = Column(String(10), default="en", nullable=False)
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="symptom_records")


class AIAssessment(Base):
    __tablename__ = "ai_assessments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    structured_symptoms = Column(JSON, nullable=True)
    clinical_summary = Column(Text, nullable=True)
    preliminary_risk = Column(String(50), nullable=True)  # AI suggestion, NOT final
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="ai_assessments")


class TriageResult(Base):
    __tablename__ = "triage_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    risk_level = Column(SAEnum(RiskLevel), nullable=False)
    rule_trace = Column(JSON, nullable=True)  # which rules fired, for auditability
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="triage_results")
    emergency_alerts = relationship("EmergencyAlert", back_populates="triage")


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    specialization = Column(String(255), nullable=True)
    license_id = Column(String(100), nullable=True)

    # --- Relationships ---
    user = relationship("User", back_populates="doctor_profile")
    consultations = relationship("Consultation", back_populates="doctor")
    prescriptions = relationship("Prescription", back_populates="doctor")


class Consultation(Base):
    __tablename__ = "consultations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    status = Column(
        SAEnum(ConsultationStatus),
        default=ConsultationStatus.PENDING,
        nullable=False,
    )
    notes = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="consultations")
    doctor = relationship("Doctor", back_populates="consultations")
    doctor_actions = relationship("DoctorAction", back_populates="consultation", cascade="all, delete-orphan")


class DoctorAction(Base):
    __tablename__ = "doctor_actions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    consultation_id = Column(Integer, ForeignKey("consultations.id"), nullable=False)
    action_type = Column(String(100), nullable=False)  # e.g. prescribe, refer, advise
    notes = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    consultation = relationship("Consultation", back_populates="doctor_actions")
