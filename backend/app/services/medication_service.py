"""
PRAVIX Medication Service — Clinical Safety Guardrails

Handles prescription lifecycle: creation, doctor authorization, and dispensing.

CLINICAL SAFETY GUARDRAIL:
1. Every prescription MUST have a valid doctor_id tied to a verified doctor record.
2. AI / Triage CANNOT directly create authorized prescriptions or dispense medication.
3. Prescriptions must be explicitly authorized by a doctor before dispensing can occur.
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.models.medication import Medication, Prescription, DispensingTransaction
from backend.app.models.patient import Patient
from backend.app.models.clinical import Doctor
from backend.app.models.enums import PrescriptionStatus


def seed_sample_medications(db: Session) -> List[Medication]:
    """
    Seed a sample medication catalog if none exists.
    """
    count = db.query(Medication).count()
    if count == 0:
        sample_meds = [
            Medication(name="Paracetamol", form="tablet", strength="500mg", stock=500),
            Medication(name="Oral Rehydration Salts (ORS)", form="sachet", strength="1L pack", stock=200),
            Medication(name="Cetirizine", form="tablet", strength="10mg", stock=300),
            Medication(name="Amoxicillin", form="capsule", strength="500mg", stock=100),
            Medication(name="Ibuprofen", form="tablet", strength="400mg", stock=250),
            Medication(name="Cough Syrup", form="syrup", strength="100ml", stock=150),
        ]
        db.add_all(sample_meds)
        db.commit()
        for m in sample_meds:
            db.refresh(m)
        return sample_meds
    return db.query(Medication).all()


def create_prescription(
    db: Session,
    patient_id: int,
    doctor_id: Optional[int],
    medicine_id: int,
    dose: str,
    duration: str,
    quantity: int,
) -> Prescription:
    """
    Create a prescription in PENDING status.
    REQUIRES a valid doctor_id linked to an actual Doctor record.
    """
    # CLINICAL SAFETY GUARDRAIL: doctor_id is strictly required
    if not doctor_id:
        raise ValueError(
            "Clinical Safety Violation: Every prescription MUST be created with a valid doctor_id. AI/Triage cannot prescribe."
        )

    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise ValueError(
            f"Clinical Safety Violation: Doctor with ID {doctor_id} does not exist. Prescriptions require a valid doctor."
        )

    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise ValueError(f"Patient with ID {patient_id} not found.")

    medication = db.query(Medication).filter(Medication.id == medicine_id).first()
    if not medication:
        raise ValueError(f"Medication with ID {medicine_id} not found.")

    prescription = Prescription(
        patient_id=patient_id,
        doctor_id=doctor.id,
        medicine_id=medication.id,
        dose=dose,
        duration=duration,
        quantity=quantity,
        status=PrescriptionStatus.PENDING,
    )
    db.add(prescription)
    db.commit()
    db.refresh(prescription)

    return prescription


def authorize_prescription(
    db: Session,
    prescription_id: int,
    doctor_id: int,
) -> Prescription:
    """
    Move prescription status from PENDING -> AUTHORIZED by doctor action.
    """
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise ValueError(f"Doctor with ID {doctor_id} not found.")

    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise ValueError(f"Prescription with ID {prescription_id} not found.")

    if prescription.status == PrescriptionStatus.DISPENSED:
        raise ValueError("Cannot modify a prescription that has already been dispensed.")

    prescription.status = PrescriptionStatus.AUTHORIZED
    prescription.doctor_id = doctor.id
    db.commit()
    db.refresh(prescription)

    return prescription


def dispense_prescription(
    db: Session,
    prescription_id: int,
) -> DispensingTransaction:
    """
    Move prescription status from AUTHORIZED -> DISPENSED and record dispensing transaction.
    """
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise ValueError(f"Prescription with ID {prescription_id} not found.")

    # CLINICAL SAFETY GUARDRAIL: Cannot dispense PENDING prescriptions
    if prescription.status != PrescriptionStatus.AUTHORIZED:
        raise ValueError(
            f"Clinical Safety Violation: Cannot dispense prescription {prescription_id}. Status is '{prescription.status.value if hasattr(prescription.status, 'value') else prescription.status}', must be 'authorized'."
        )

    # Decrement Medication Stock
    medication = db.query(Medication).filter(Medication.id == prescription.medicine_id).first()
    if medication and medication.stock and medication.stock >= (prescription.quantity or 1):
        medication.stock -= (prescription.quantity or 1)

    prescription.status = PrescriptionStatus.DISPENSED

    tx = DispensingTransaction(
        prescription_id=prescription.id,
        dispensed_at=datetime.utcnow(),
        status="dispensed",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    db.refresh(prescription)

    return tx
