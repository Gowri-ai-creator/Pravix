"""
PRAVIX API — Triage Assessment Routes

Handles clinical risk classification (GREEN / YELLOW / RED) using the auditable rule engine.
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.patient import Patient
from backend.app.models.clinical import VitalRecord, SymptomRecord, AIAssessment, TriageResult
from backend.app.models.system import EmergencyAlert
from backend.app.schemas.clinical import TriageResultOut
from backend.app.services.triage_engine import assess_triage

router = APIRouter(prefix="/triage", tags=["Triage"])


class TriageAssessRequest(BaseModel):
    patient_id: int


@router.post("/assess", response_model=TriageResultOut, status_code=status.HTTP_201_CREATED)
async def run_patient_triage(
    request_data: TriageAssessRequest,
    db: Session = Depends(get_db),
):
    """
    Run clinical rule-based triage assessment for a patient based on latest vitals and symptoms.
    Stores TriageResult in DB and triggers EmergencyAlert if risk is RED.
    """
    patient = db.query(Patient).filter(Patient.id == request_data.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {request_data.patient_id} not found",
        )

    # 1. Fetch latest Vitals
    latest_vital = (
        db.query(VitalRecord)
        .filter(VitalRecord.patient_id == request_data.patient_id)
        .order_by(VitalRecord.recorded_at.desc())
        .first()
    )
    vitals_dict = {}
    if latest_vital:
        vitals_dict = {
            "temperature": latest_vital.temperature,
            "pulse": latest_vital.pulse,
            "spo2": latest_vital.spo2,
            "bp_systolic": latest_vital.bp_systolic,
            "bp_diastolic": latest_vital.bp_diastolic,
        }

    # 2. Fetch latest Symptoms / AI Assessment
    latest_ai = (
        db.query(AIAssessment)
        .filter(AIAssessment.patient_id == request_data.patient_id)
        .order_by(AIAssessment.created_at.desc())
        .first()
    )
    symptoms_dict = latest_ai.structured_symptoms if latest_ai else {}

    # 3. Assess triage using rule engine
    risk_level, rule_trace = assess_triage(vitals=vitals_dict, symptoms=symptoms_dict)

    # 4. Save TriageResult DB record
    triage_record = TriageResult(
        patient_id=request_data.patient_id,
        risk_level=risk_level,
        rule_trace=rule_trace,
    )
    db.add(triage_record)
    db.commit()
    db.refresh(triage_record)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action=f"TRIAGE_ASSESSED_{risk_level.value}", target_table="triage_results", target_id=triage_record.id)

    # 5. If RED risk, generate an EmergencyAlert + Notification via notification_service
    if risk_level.value == "RED":
        from backend.app.services import notification_service
        primary_reason = rule_trace.get("primary_reason", "Critical Triage Classification (RED)")
        notification_service.create_emergency_alert(
            db=db,
            patient_id=request_data.patient_id,
            triage_id=triage_record.id,
            reason=primary_reason,
        )

    return triage_record


@router.get("/{patient_id}", response_model=List[TriageResultOut])
async def get_patient_triage_history(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Get all triage assessment records for a specific patient."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    records = (
        db.query(TriageResult)
        .filter(TriageResult.patient_id == patient_id)
        .order_by(TriageResult.created_at.desc())
        .all()
    )
    return records
