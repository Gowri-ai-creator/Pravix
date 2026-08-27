"""
PRAVIX — Medication Models

Medications catalog, prescriptions, and dispensing transactions.

GUARDRAIL: prescriptions.doctor_id is NOT nullable.
Every prescription MUST be linked to a doctor.
Status moves to 'authorized' only via a doctor action — never by AI.
"""

from datetime import datetime, date

from sqlalchemy import (
    Column, Integer, String, DateTime, Date, ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from backend.app.db.database import Base
from backend.app.models.enums import PrescriptionStatus


class Medication(Base):
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    strength = Column(String(100), nullable=True)      # e.g. "500mg"
    form = Column(String(100), nullable=True)           # e.g. "tablet", "syrup"
    stock = Column(Integer, default=0, nullable=False)
    expiry = Column(Date, nullable=True)
    quantity_limit = Column(Integer, nullable=True)     # max per prescription

    # --- Relationships ---
    prescriptions = relationship("Prescription", back_populates="medication")


class Prescription(Base):
    """
    GUARDRAIL: doctor_id is required (not nullable).
    No code path may create a prescription without a doctor.
    """
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)  # REQUIRED — guardrail
    medicine_id = Column(Integer, ForeignKey("medications.id"), nullable=False)
    dose = Column(String(255), nullable=True)           # e.g. "1 tablet twice daily"
    duration = Column(String(100), nullable=True)       # e.g. "5 days"
    quantity = Column(Integer, nullable=True)
    status = Column(
        SAEnum(PrescriptionStatus),
        default=PrescriptionStatus.PENDING,
        nullable=False,
    )
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="prescriptions")
    doctor = relationship("Doctor", back_populates="prescriptions")
    medication = relationship("Medication", back_populates="prescriptions")
    dispensing_transactions = relationship(
        "DispensingTransaction", back_populates="prescription", cascade="all, delete-orphan"
    )


class DispensingTransaction(Base):
    __tablename__ = "dispensing_transactions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    dispensed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String(50), default="dispensed", nullable=False)

    # --- Relationships ---
    prescription = relationship("Prescription", back_populates="dispensing_transactions")
