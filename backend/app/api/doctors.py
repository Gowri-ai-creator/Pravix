"""
PRAVIX API — Doctor & Clinical Staff Routes

Handles doctor queue management (RED priority first), clinical case review,
and recording doctor consultation actions.
"""

from typing import List, Optional, Any, Dict
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import case

from backend.app.db.database import get_db
from backend.app.models.patient import Patient, PatientConsent
from backend.app.models.clinical import VitalRecord, SymptomRecord, AIAssessment, TriageResult, Consultation, DoctorAction, Doctor
from backend.app.models.enums import RiskLevel, ConsultationStatus

from backend.app.services.audit_service import log_audit

router = APIRouter(prefix="/doctors", tags=["Doctors"])


# --- Schemas ---

class DoctorActionRequest(BaseModel):
    doctor_id: Optional[int] = 1
    action_type: str  # e.g., "START_CONSULTATION", "REQUEST_MORE_INFO", "RECOMMEND_REFERRAL", "CLOSE_CASE"
    notes: Optional[str] = None


@router.get("/queue", response_model=List[Dict[str, Any]])
async def get_triage_queue(db: Session = Depends(get_db)):
    """
    Get all active patients grouped and ordered by risk level priority:
    RED (Priority 1) -> YELLOW (Priority 2) -> GREEN (Priority 3).
    """
    # Fetch all patients who have a triage result
    subquery = (
        db.query(
            TriageResult.patient_id,
            TriageResult.id.label("triage_id"),
            TriageResult.risk_level,
            TriageResult.rule_trace,
            TriageResult.created_at,
        )
        .order_by(TriageResult.patient_id, TriageResult.created_at.desc())
        .all()
    )

    # Keep only the latest triage per patient
    latest_triage_map = {}
    for row in subquery:
        if row.patient_id not in latest_triage_map:
            latest_triage_map[row.patient_id] = row

    # Risk level priority mapping
    priority_order = {"RED": 1, "YELLOW": 2, "GREEN": 3}

    queue_list = []
    for pid, triage_row in latest_triage_map.items():
        patient = db.query(Patient).filter(Patient.id == pid).first()
        if not patient:
            continue

        risk_val = (
            triage_row.risk_level.value
            if hasattr(triage_row.risk_level, "value")
            else str(triage_row.risk_level)
        )

        trace = triage_row.rule_trace or {}
        reason = trace.get("primary_reason", "Routine screening")

        queue_list.append({
            "patient_id": patient.id,
            "name": patient.name,
            "age": patient.age,
            "gender": patient.gender,
            "risk_level": risk_val,
            "priority": priority_order.get(risk_val, 4),
            "triage_id": triage_row.triage_id,
            "triage_timestamp": str(triage_row.created_at),
            "primary_reason": reason,
        })

    # Sort queue by priority (1=RED, 2=YELLOW, 3=GREEN) then by triage timestamp
    queue_list.sort(key=lambda x: (x["priority"], x["triage_timestamp"]))

    return queue_list


@router.get("/case/{patient_id}", response_model=Dict[str, Any])
async def get_patient_case(patient_id: int, db: Session = Depends(get_db)):
    """
    Fetch comprehensive clinical case summary for a patient:
    profile, vitals history, symptoms history, AI assessment, triage rule trace, and actions.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    # 1. Profile
    profile = {
        "id": patient.id,
        "name": patient.name,
        "age": patient.age,
        "gender": patient.gender,
        "language_pref": patient.language_pref,
        "contact": patient.contact,
    }

    # 2. Vitals History
    vitals = (
        db.query(VitalRecord)
        .filter(VitalRecord.patient_id == patient_id)
        .order_by(VitalRecord.recorded_at.desc())
        .all()
    )
    vitals_data = [
        {
            "id": v.id,
            "temperature": v.temperature,
            "pulse": v.pulse,
            "spo2": v.spo2,
            "bp_systolic": v.bp_systolic,
            "bp_diastolic": v.bp_diastolic,
            "recorded_at": str(v.recorded_at),
        }
        for v in vitals
    ]

    # 3. Symptoms History
    symptoms = (
        db.query(SymptomRecord)
        .filter(SymptomRecord.patient_id == patient_id)
        .order_by(SymptomRecord.recorded_at.desc())
        .all()
    )
    symptoms_data = [
        {
            "id": s.id,
            "symptom_text": s.symptom_text,
            "extracted_symptoms": s.extracted_symptoms,
            "duration_days": s.duration_days,
            "language": s.language,
            "recorded_at": str(s.recorded_at),
        }
        for s in symptoms
    ]

    # 4. Latest AI Assessment
    ai_assessment = (
        db.query(AIAssessment)
        .filter(AIAssessment.patient_id == patient_id)
        .order_by(AIAssessment.created_at.desc())
        .first()
    )
    ai_data = (
        {
            "id": ai_assessment.id,
            "clinical_summary": ai_assessment.clinical_summary,
            "preliminary_risk": ai_assessment.preliminary_risk,
            "structured_symptoms": ai_assessment.structured_symptoms,
            "created_at": str(ai_assessment.created_at),
        }
        if ai_assessment
        else None
    )

    # 5. Latest Triage Result
    triage = (
        db.query(TriageResult)
        .filter(TriageResult.patient_id == patient_id)
        .order_by(TriageResult.created_at.desc())
        .first()
    )
    triage_data = (
        {
            "id": triage.id,
            "risk_level": (
                triage.risk_level.value
                if hasattr(triage.risk_level, "value")
                else str(triage.risk_level)
            ),
            "rule_trace": triage.rule_trace,
            "created_at": str(triage.created_at),
        }
        if triage
        else None
    )

    # 6. Consultations & Actions
    consultations = (
        db.query(Consultation)
        .filter(Consultation.patient_id == patient_id)
        .all()
    )
    actions_list = []
    for c in consultations:
        actions = (
            db.query(DoctorAction)
            .filter(DoctorAction.consultation_id == c.id)
            .order_by(DoctorAction.timestamp.desc())
            .all()
        )
        for act in actions:
            actions_list.append({
                "id": act.id,
                "consultation_id": c.id,
                "action_type": act.action_type,
                "notes": act.notes,
                "timestamp": str(act.timestamp),
            })

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="VIEW_PATIENT_CASE", target_table="patients", target_id=patient_id)

    return {
        "patient": profile,
        "vitals": vitals_data,
        "symptoms": symptoms_data,
        "ai_assessment": ai_data,
        "triage": triage_data,
        "action_history": actions_list,
    }


@router.post("/case/{patient_id}/action", status_code=status.HTTP_201_CREATED)
async def record_doctor_action(
    patient_id: int,
    action_data: DoctorActionRequest,
    db: Session = Depends(get_db),
):
    """
    Record a doctor action (e.g. START_CONSULTATION, REQUEST_MORE_INFO, RECOMMEND_REFERRAL, CLOSE_CASE)
    into the doctor_actions table.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    # Find or create active consultation
    consultation = (
        db.query(Consultation)
        .filter(
            Consultation.patient_id == patient_id,
            Consultation.status.in_([ConsultationStatus.PENDING, ConsultationStatus.IN_PROGRESS]),
        )
        .first()
    )

    # Ensure a doctor record exists for FK link if needed
    doctor_id = action_data.doctor_id or 1
    doc = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doc:
        # Create user record for doctor if needed
        from backend.app.models.user import User
        from backend.app.models.enums import UserRole

        user = db.query(User).filter(User.username == "doctor1").first()
        if not user:
            user = User(
                role=UserRole.DOCTOR,
                name="Dr. Clinical Staff",
                username="doctor1",
                hashed_password="mock_password",
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        doc = Doctor(
            id=doctor_id,
            user_id=user.id,
            name="Dr. Clinical Staff",
            specialization="General Medicine",
            license_id="DOC-1001",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        doctor_id = doc.id

    if not consultation:
        consultation = Consultation(
            patient_id=patient_id,
            doctor_id=doctor_id,
            status=ConsultationStatus.IN_PROGRESS,
            started_at=datetime.utcnow(),
        )
        db.add(consultation)
        db.commit()
        db.refresh(consultation)

    # Record action
    doc_action = DoctorAction(
        consultation_id=consultation.id,
        action_type=action_data.action_type,
        notes=action_data.notes,
    )
    db.add(doc_action)

    if action_data.action_type == "CLOSE_CASE":
        consultation.status = ConsultationStatus.CLOSED
        consultation.ended_at = datetime.utcnow()

    db.commit()
    db.refresh(doc_action)

    log_audit(db, action=f"DOCTOR_ACTION_{action_data.action_type}", target_table="doctor_actions", target_id=doc_action.id, user_id=doc.user_id)

    return {
        "status": "success",
        "action_id": doc_action.id,
        "action_type": doc_action.action_type,
        "consultation_id": consultation.id,
        "notes": doc_action.notes,
        "timestamp": str(doc_action.timestamp),
    }


# --- Emergency Alert Endpoints ---

@router.get("/emergency-alerts", response_model=List[Dict[str, Any]])
async def get_emergency_alerts_endpoint(db: Session = Depends(get_db)):
    """
    Get all active emergency alerts (status=ACTIVE) sorted by created_at desc.
    Bypasses standard queue sorting to provide immediate doctor visibility.
    """
    from backend.app.services import notification_service
    alerts = notification_service.get_active_emergency_alerts(db)

    results = []
    for a in alerts:
        patient = db.query(Patient).filter(Patient.id == a.patient_id).first()
        triage = db.query(TriageResult).filter(TriageResult.id == a.triage_id).first()

        reason = "Critical Emergency Alert"
        if triage and triage.rule_trace:
            reason = triage.rule_trace.get("primary_reason", reason)

        results.append({
            "id": a.id,
            "patient_id": a.patient_id,
            "patient_name": patient.name if patient else "Unknown",
            "age": patient.age if patient else None,
            "gender": patient.gender if patient else None,
            "triage_id": a.triage_id,
            "risk_level": "RED",
            "reason": reason,
            "status": a.status.value if hasattr(a.status, "value") else str(a.status),
            "created_at": str(a.created_at),
        })

    return results


@router.patch("/emergency-alerts/{alert_id}/acknowledge", response_model=Dict[str, Any])
async def acknowledge_emergency_alert_endpoint(
    alert_id: int,
    db: Session = Depends(get_db),
):
    """
    Doctor acknowledges an active emergency alert (status: ACTIVE -> ACKNOWLEDGED).
    """
    from backend.app.services import notification_service
    try:
        alert = notification_service.acknowledge_emergency_alert(db, alert_id)
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(err),
        )

    log_audit(db, action="EMERGENCY_ALERT_ACKNOWLEDGED", target_table="emergency_alerts", target_id=alert.id)

    return {
        "status": "success",
        "alert_id": alert.id,
        "new_status": alert.status.value if hasattr(alert.status, "value") else str(alert.status),
        "patient_id": alert.patient_id,
    }

