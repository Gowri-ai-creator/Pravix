"""
PRAVIX API — Telemedicine Module

Session lifecycle management linking patients and doctors for consultations.
Supports session creation, starting sessions, closing sessions with clinical decisions
(Medication / Advice / Referral), and fetching session details.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.patient import Patient
from backend.app.models.clinical import Consultation, DoctorAction, Doctor
from backend.app.models.user import User
from backend.app.models.enums import ConsultationStatus, UserRole

router = APIRouter(prefix="/telemedicine", tags=["Telemedicine"])


# --- Schemas ---

class SessionCreate(BaseModel):
    patient_id: int
    doctor_id: Optional[int] = 1
    notes: Optional[str] = None


class SessionCloseRequest(BaseModel):
    doctor_decision: str = Field(
        ...,
        description="Clinical decision type: 'MEDICATION', 'ADVICE', or 'REFERRAL'",
    )
    notes: Optional[str] = None


# --- Endpoints ---

@router.post("/session", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_telemedicine_session(
    data: SessionCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new telemedicine consultation session (Status: PENDING) linking patient and doctor.
    """
    # 1. Check Patient
    patient = db.query(Patient).filter(Patient.id == data.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {data.patient_id} not found",
        )

    # 2. Check or seed Doctor
    doctor_id = data.doctor_id or 1
    doc = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doc:
        user = db.query(User).filter(User.username == "doctor1").first()
        if not user:
            user = User(
                role=UserRole.DOCTOR,
                name="Dr. Sarah Jenkins",
                username="doctor1",
                hashed_password="mock_password",
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        doc = Doctor(
            id=doctor_id,
            user_id=user.id,
            name="Dr. Sarah Jenkins",
            specialization="General Practice & Triage",
            license_id="DOC-1001",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

    # 3. Create Consultation Session
    consultation = Consultation(
        patient_id=data.patient_id,
        doctor_id=doc.id,
        status=ConsultationStatus.PENDING,
        notes=data.notes,
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="TELEMEDICINE_SESSION_CREATED", target_table="consultations", target_id=consultation.id)

    return {
        "id": consultation.id,
        "patient_id": consultation.patient_id,
        "doctor_id": consultation.doctor_id,
        "status": (
            consultation.status.value
            if hasattr(consultation.status, "value")
            else str(consultation.status)
        ),
        "started_at": str(consultation.started_at) if consultation.started_at else None,
        "ended_at": str(consultation.ended_at) if consultation.ended_at else None,
        "notes": consultation.notes,
    }


@router.patch("/session/{session_id}/start", response_model=Dict[str, Any])
async def start_telemedicine_session(
    session_id: int,
    db: Session = Depends(get_db),
):
    """
    Start a telemedicine session (Status: IN_PROGRESS, sets started_at).
    """
    session = db.query(Consultation).filter(Consultation.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telemedicine session with ID {session_id} not found",
        )

    session.status = ConsultationStatus.IN_PROGRESS
    if not session.started_at:
        session.started_at = datetime.utcnow()

    # Log action
    doc_action = DoctorAction(
        consultation_id=session.id,
        action_type="START_SESSION",
        notes="Telemedicine consultation session started",
    )
    db.add(doc_action)

    db.commit()
    db.refresh(session)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="TELEMEDICINE_SESSION_STARTED", target_table="consultations", target_id=session.id)

    return {
        "id": session.id,
        "patient_id": session.patient_id,
        "doctor_id": session.doctor_id,
        "status": (
            session.status.value
            if hasattr(session.status, "value")
            else str(session.status)
        ),
        "started_at": str(session.started_at),
        "ended_at": str(session.ended_at) if session.ended_at else None,
        "notes": session.notes,
    }


@router.patch("/session/{session_id}/close", response_model=Dict[str, Any])
async def close_telemedicine_session(
    session_id: int,
    data: SessionCloseRequest,
    db: Session = Depends(get_db),
):
    """
    Close a telemedicine session (Status: CLOSED, sets ended_at, records doctor decision: MEDICATION / ADVICE / REFERRAL).
    """
    valid_decisions = ["MEDICATION", "ADVICE", "REFERRAL"]
    decision_upper = data.doctor_decision.upper().strip()
    if decision_upper not in valid_decisions:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid doctor_decision '{data.doctor_decision}'. Must be one of: {valid_decisions}",
        )

    session = db.query(Consultation).filter(Consultation.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telemedicine session with ID {session_id} not found",
        )

    session.status = ConsultationStatus.CLOSED
    session.ended_at = datetime.utcnow()

    # Log doctor decision action
    doc_action = DoctorAction(
        consultation_id=session.id,
        action_type=f"DECISION_{decision_upper}",
        notes=data.notes or f"Consultation closed with decision: {decision_upper}",
    )
    db.add(doc_action)

    db.commit()
    db.refresh(session)

    from backend.app.services.audit_service import log_audit
    log_audit(db, action=f"TELEMEDICINE_SESSION_CLOSED_{decision_upper}", target_table="consultations", target_id=session.id)

    next_step = {
        "MEDICATION": "PROCEED_TO_PRESCRIPTION",
        "ADVICE": "CASE_RESOLVED",
        "REFERRAL": "REFERRAL_LOGGED",
    }[decision_upper]

    return {
        "status": "closed",
        "session_id": session.id,
        "patient_id": session.patient_id,
        "doctor_decision": decision_upper,
        "next_step": next_step,
        "started_at": str(session.started_at) if session.started_at else None,
        "ended_at": str(session.ended_at),
        "notes": data.notes,
    }


@router.get("/session/{session_id}", response_model=Dict[str, Any])
async def get_telemedicine_session(
    session_id: int,
    db: Session = Depends(get_db),
):
    """
    Get full telemedicine session details including patient info, status, actions, and timestamps.
    """
    session = db.query(Consultation).filter(Consultation.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telemedicine session with ID {session_id} not found",
        )

    patient = db.query(Patient).filter(Patient.id == session.patient_id).first()
    doc = db.query(Doctor).filter(Doctor.id == session.doctor_id).first()

    actions = (
        db.query(DoctorAction)
        .filter(DoctorAction.consultation_id == session.id)
        .order_by(DoctorAction.timestamp.desc())
        .all()
    )

    action_data = [
        {
            "id": a.id,
            "action_type": a.action_type,
            "notes": a.notes,
            "timestamp": str(a.timestamp),
        }
        for a in actions
    ]

    return {
        "id": session.id,
        "status": (
            session.status.value
            if hasattr(session.status, "value")
            else str(session.status)
        ),
        "started_at": str(session.started_at) if session.started_at else None,
        "ended_at": str(session.ended_at) if session.ended_at else None,
        "notes": session.notes,
        "patient": {
            "id": patient.id if patient else None,
            "name": patient.name if patient else "Unknown",
            "age": patient.age if patient else None,
            "gender": patient.gender if patient else None,
        },
        "doctor": {
            "id": doc.id if doc else None,
            "name": doc.name if doc else "Unknown Doctor",
            "specialization": doc.specialization if doc else None,
        },
        "action_history": action_data,
    }


@router.get("/patient/{patient_id}/active-session", response_model=Dict[str, Any])
async def get_patient_active_session(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """
    Get active (IN_PROGRESS or PENDING) telemedicine session for a patient.
    """
    session = (
        db.query(Consultation)
        .filter(
            Consultation.patient_id == patient_id,
            Consultation.status.in_([ConsultationStatus.PENDING, ConsultationStatus.IN_PROGRESS]),
        )
        .order_by(Consultation.started_at.desc())
        .first()
    )
    if not session:
        return {"has_active_session": False, "session": None}

    return {
        "has_active_session": True,
        "session": {
            "id": session.id,
            "patient_id": session.patient_id,
            "doctor_id": session.doctor_id,
            "status": (
                session.status.value
                if hasattr(session.status, "value")
                else str(session.status)
            ),
            "started_at": str(session.started_at) if session.started_at else None,
        },
    }
