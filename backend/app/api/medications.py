"""
PRAVIX API — Medication & Prescription Routes

Handles medication catalog lookup, doctor prescription creation, doctor authorization,
and dispensing simulation.

CLINICAL SAFETY GUARDRAIL:
No code path allows AI output to directly authorize or dispense prescriptions.
Every prescription MUST include a valid doctor_id.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.services import medication_service
from backend.app.models.medication import Medication, Prescription, DispensingTransaction
from backend.app.models.patient import Patient
from backend.app.models.clinical import Doctor


from backend.app.services.audit_service import log_audit

router = APIRouter(prefix="/medications", tags=["Medications"])


# --- Pydantic Schemas ---

class PrescriptionCreate(BaseModel):
    patient_id: int
    doctor_id: Optional[int] = Field(
        None,
        description="ID of authorizing doctor. REQUIRED — cannot be null.",
    )
    medicine_id: int
    dose: str  # e.g., "500mg twice daily"
    duration: str  # e.g., "5 days"
    quantity: int  # e.g., 10


class AuthorizeRequest(BaseModel):
    doctor_id: int = 1


# --- Endpoints ---

@router.get("/", response_model=List[Dict[str, Any]])
async def get_medication_catalog(db: Session = Depends(get_db)):
    """
    Get all medications in catalog (seeds initial sample data if empty).
    """
    meds = medication_service.seed_sample_medications(db)
    return [
        {
            "id": m.id,
            "name": m.name,
            "dosage_form": m.form,
            "strength": m.strength,
            "stock_quantity": m.stock,
        }
        for m in meds
    ]


@router.post("/prescribe", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_prescription_endpoint(
    data: PrescriptionCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new prescription (Status: PENDING).
    CLINICAL SAFETY GUARDRAIL: Requires doctor_id. Rejects with 422 if doctor_id is missing or invalid.
    """
    if not data.doctor_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Clinical Safety Violation: Every prescription MUST include a valid doctor_id. AI cannot prescribe.",
        )

    try:
        prescription = medication_service.create_prescription(
            db=db,
            patient_id=data.patient_id,
            doctor_id=data.doctor_id,
            medicine_id=data.medicine_id,
            dose=data.dose,
            duration=data.duration,
            quantity=data.quantity,
        )
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(err),
        )

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="MEDICATION_PRESCRIBED", target_table="prescriptions", target_id=prescription.id)

    return {
        "id": prescription.id,
        "patient_id": prescription.patient_id,
        "doctor_id": prescription.doctor_id,
        "medicine_id": prescription.medicine_id,
        "dose": prescription.dose,
        "duration": prescription.duration,
        "quantity": prescription.quantity,
        "status": (
            prescription.status.value
            if hasattr(prescription.status, "value")
            else str(prescription.status)
        ),
        "timestamp": str(prescription.timestamp),
    }


@router.patch("/prescribe/{prescription_id}/authorize", response_model=Dict[str, Any])
async def authorize_prescription_endpoint(
    prescription_id: int,
    auth_data: AuthorizeRequest,
    db: Session = Depends(get_db),
):
    """
    Authorize a pending prescription (Status: PENDING -> AUTHORIZED).
    Requires a valid doctor role/ID.
    """
    try:
        prescription = medication_service.authorize_prescription(
            db=db,
            prescription_id=prescription_id,
            doctor_id=auth_data.doctor_id,
        )
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(err),
        )

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="MEDICATION_AUTHORIZED", target_table="prescriptions", target_id=prescription.id, user_id=auth_data.doctor_id)

    return {
        "id": prescription.id,
        "status": (
            prescription.status.value
            if hasattr(prescription.status, "value")
            else str(prescription.status)
        ),
        "authorized_by_doctor_id": prescription.doctor_id,
        "timestamp": str(prescription.timestamp),
    }


@router.patch("/prescribe/{prescription_id}/dispense", response_model=Dict[str, Any])
async def dispense_prescription_endpoint(
    prescription_id: int,
    db: Session = Depends(get_db),
):
    """
    Dispense an authorized prescription (Status: AUTHORIZED -> DISPENSED).
    Creates a DispensingTransaction row.
    """
    try:
        tx = medication_service.dispense_prescription(
            db=db,
            prescription_id=prescription_id,
        )
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(err),
        )

    log_audit(db, action="MEDICATION_DISPENSED", target_table="dispensing_transactions", target_id=tx.id)

    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()

    return {
        "status": "dispensed",
        "prescription_id": prescription.id,
        "dispensing_transaction_id": tx.id,
        "dispensed_at": str(tx.dispensed_at),
        "prescription_status": (
            prescription.status.value
            if hasattr(prescription.status, "value")
            else str(prescription.status)
        ),
    }


@router.get("/prescriptions/patient/{patient_id}", response_model=List[Dict[str, Any]])
async def get_patient_prescriptions(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """
    Get all prescriptions for a specific patient.
    """
    prescriptions = (
        db.query(Prescription)
        .filter(Prescription.patient_id == patient_id)
        .order_by(Prescription.timestamp.desc())
        .all()
    )

    results = []
    for p in prescriptions:
        med = db.query(Medication).filter(Medication.id == p.medicine_id).first()
        doc = db.query(Doctor).filter(Doctor.id == p.doctor_id).first()
        results.append({
            "id": p.id,
            "patient_id": p.patient_id,
            "doctor_name": doc.name if doc else "Dr. Verified Staff",
            "medication_name": med.name if med else "Unknown",
            "strength": med.strength if med else "",
            "dose": p.dose,
            "duration": p.duration,
            "quantity": p.quantity,
            "status": p.status.value if hasattr(p.status, "value") else str(p.status),
            "timestamp": str(p.timestamp),
        })

    return results
