"""
PRAVIX — Patient-Related Models

Patient profile, consents, medical history, and allergies.
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Text, ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from backend.app.db.database import Base
from backend.app.models.enums import Gender, ConsentType


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # nullable if no login
    name = Column(String(255), nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(SAEnum(Gender), nullable=True)
    language_pref = Column(String(10), default="en", nullable=False)
    contact = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    user = relationship("User", back_populates="patient_profile")
    consents = relationship("PatientConsent", back_populates="patient", cascade="all, delete-orphan")
    medical_history = relationship("MedicalHistory", back_populates="patient", cascade="all, delete-orphan")
    allergies = relationship("Allergy", back_populates="patient", cascade="all, delete-orphan")
    vital_records = relationship("VitalRecord", back_populates="patient", cascade="all, delete-orphan")
    symptom_records = relationship("SymptomRecord", back_populates="patient", cascade="all, delete-orphan")
    ai_assessments = relationship("AIAssessment", back_populates="patient", cascade="all, delete-orphan")
    triage_results = relationship("TriageResult", back_populates="patient", cascade="all, delete-orphan")
    consultations = relationship("Consultation", back_populates="patient", cascade="all, delete-orphan")
    prescriptions = relationship("Prescription", back_populates="patient", cascade="all, delete-orphan")
    emergency_alerts = relationship("EmergencyAlert", back_populates="patient", cascade="all, delete-orphan")


class PatientConsent(Base):
    __tablename__ = "patient_consents"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    consent_type = Column(SAEnum(ConsentType), nullable=False)
    granted = Column(Boolean, default=False, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="consents")


class MedicalHistory(Base):
    __tablename__ = "medical_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    condition = Column(String(500), nullable=False)
    notes = Column(Text, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="medical_history")


class Allergy(Base):
    __tablename__ = "allergies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    allergy_name = Column(String(255), nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="allergies")
