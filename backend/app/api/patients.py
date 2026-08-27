"""
PRAVIX API — Patient Routes

Handles patient registration, profile lookup, and consent management.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend.app.db.database import get_db
from backend.app.models.patient import Patient, PatientConsent
from backend.app.models.enums import ConsentType
from backend.app.schemas.patient import (
    PatientCreate, PatientUpdate, PatientOut,
    ConsentCreate, ConsentOut,
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("/register", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def register_patient(
    patient_data: PatientCreate,
    db: Session = Depends(get_db),
):
    """
    Register a new patient.
    Returns the created patient with their generated ID.
    """
    patient = Patient(
        user_id=patient_data.user_id,
        name=patient_data.name,
        age=patient_data.age,
        gender=patient_data.gender,
        language_pref=patient_data.language_pref,
        contact=patient_data.contact,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="PATIENT_REGISTERED", target_table="patients", target_id=patient.id, user_id=patient.user_id)

    return patient


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Fetch a patient profile by ID."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )
    return patient


@router.put("/{patient_id}", response_model=PatientOut)
async def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
):
    """Update a patient's profile."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    update_data = patient_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)
    return patient


@router.post("/{patient_id}/consent", response_model=ConsentOut, status_code=status.HTTP_201_CREATED)
async def record_consent(
    patient_id: int,
    consent_data: ConsentCreate,
    db: Session = Depends(get_db),
):
    """
    Record patient consent for a specific type.
    Must be recorded before proceeding with screening.
    """
    # Verify patient exists
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    consent = PatientConsent(
        patient_id=patient_id,
        consent_type=consent_data.consent_type,
        granted=consent_data.granted,
    )
    db.add(consent)
    db.commit()
    db.refresh(consent)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="PATIENT_CONSENT_RECORDED", target_table="patient_consents", target_id=consent.id)

    return consent


@router.get("/{patient_id}/consents", response_model=List[ConsentOut])
async def get_patient_consents(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve all consent records for a patient."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )
    return patient.consents
