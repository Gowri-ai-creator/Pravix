"""
PRAVIX API — Vitals Routes

Handles recording and retrieval of patient vital signs
(temperature, pulse, SpO2, blood pressure).
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.patient import Patient
from backend.app.models.clinical import VitalRecord
from backend.app.schemas.clinical import VitalRecordCreate, VitalRecordOut

router = APIRouter(prefix="/vitals", tags=["Vitals"])


@router.post("/", response_model=VitalRecordOut, status_code=status.HTTP_201_CREATED)
async def record_vitals(
    vital_data: VitalRecordCreate,
    db: Session = Depends(get_db),
):
    """
    Record vitals for a patient.
    Validates patient existence and stores vital metrics.
    Rejects out-of-range values with HTTP 422 automatically via Pydantic schema validation.
    """
    patient = db.query(Patient).filter(Patient.id == vital_data.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {vital_data.patient_id} not found",
        )

    vital_record = VitalRecord(
        patient_id=vital_data.patient_id,
        temperature=vital_data.temperature,
        pulse=vital_data.pulse,
        spo2=vital_data.spo2,
        bp_systolic=vital_data.bp_systolic,
        bp_diastolic=vital_data.bp_diastolic,
    )
    db.add(vital_record)
    db.commit()
    db.refresh(vital_record)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="VITALS_RECORDED", target_table="vital_records", target_id=vital_record.id)

    return vital_record


@router.get("/{patient_id}", response_model=List[VitalRecordOut])
async def get_patient_vitals(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Get all vital records for a specific patient, ordered by recording time (newest first)."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )
    
    records = (
        db.query(VitalRecord)
        .filter(VitalRecord.patient_id == patient_id)
        .order_by(VitalRecord.recorded_at.desc())
        .all()
    )
    return records


@router.get("/record/{vital_id}", response_model=VitalRecordOut)
async def get_vital_record_by_id(
    vital_id: int,
    db: Session = Depends(get_db),
):
    """Get a specific vital record by its vital_id."""
    record = db.query(VitalRecord).filter(VitalRecord.id == vital_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vital record with ID {vital_id} not found",
        )
    return record
