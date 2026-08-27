"""
PRAVIX API — Symptoms & AI Extraction Routes

Handles recording patient symptoms, running NLP extraction, storing AIAssessments,
and generating dynamic follow-up triage questions.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.patient import Patient
from backend.app.models.clinical import SymptomRecord, AIAssessment
from backend.app.schemas.clinical import SymptomRecordCreate, SymptomRecordOut
from ai_service.nlp_symptom_extraction import extract_symptoms
from ai_service.question_engine import get_next_question

router = APIRouter(prefix="/symptoms", tags=["Symptoms"])


class NextQuestionRequest(BaseModel):
    asked_question_ids: Optional[List[str]] = []
    language: Optional[str] = "en"


class NextQuestionResponse(BaseModel):
    question_id: str
    question: str
    is_complete: bool


@router.post("/", response_model=SymptomRecordOut, status_code=status.HTTP_201_CREATED)
async def record_symptoms(
    symptom_data: SymptomRecordCreate,
    db: Session = Depends(get_db),
):
    """
    Record patient symptoms, run NLP extraction, and log AI Assessment.
    """
    patient = db.query(Patient).filter(Patient.id == symptom_data.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {symptom_data.patient_id} not found",
        )

    # Run AI NLP Symptom Extraction
    nlp_result = extract_symptoms(symptom_data.symptom_text, symptom_data.language)

    duration = symptom_data.duration_days or nlp_result["duration_days"]

    # 1. Create SymptomRecord DB entry
    symptom_record = SymptomRecord(
        patient_id=symptom_data.patient_id,
        symptom_text=symptom_data.symptom_text,
        extracted_symptoms=nlp_result["extracted_symptoms"],
        duration_days=duration,
        language=symptom_data.language,
    )
    db.add(symptom_record)
    db.commit()
    db.refresh(symptom_record)

    # 2. Create AIAssessment DB entry with structured NLP output
    prelim_risk = "RED" if nlp_result["red_flags"] else "GREEN"
    ai_assessment = AIAssessment(
        patient_id=symptom_data.patient_id,
        structured_symptoms=nlp_result,
        clinical_summary=f"Primary symptom: {nlp_result['primary_symptom']}. Duration: {duration} days. Red flags: {nlp_result['red_flags']}",
        preliminary_risk=prelim_risk,
    )
    db.add(ai_assessment)
    db.commit()

    from backend.app.services.audit_service import log_audit
    log_audit(db, action="SYMPTOMS_RECORDED", target_table="symptom_records", target_id=symptom_record.id)

    return symptom_record


@router.get("/{patient_id}", response_model=List[SymptomRecordOut])
async def get_patient_symptoms(
    patient_id: int,
    db: Session = Depends(get_db),
):
    """Get all symptom records for a specific patient."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    records = (
        db.query(SymptomRecord)
        .filter(SymptomRecord.patient_id == patient_id)
        .order_by(SymptomRecord.recorded_at.desc())
        .all()
    )
    return records


@router.post("/{patient_id}/next-question", response_model=NextQuestionResponse)
async def get_next_followup_question(
    patient_id: int,
    request_data: NextQuestionRequest,
    db: Session = Depends(get_db),
):
    """
    Generate the next dynamic follow-up question based on patient's recorded symptoms.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    # Fetch latest AI Assessment for structured symptoms
    latest_assessment = (
        db.query(AIAssessment)
        .filter(AIAssessment.patient_id == patient_id)
        .order_by(AIAssessment.created_at.desc())
        .first()
    )

    extracted_data = latest_assessment.structured_symptoms if latest_assessment else {}

    next_q = get_next_question(
        extracted_symptoms_data=extracted_data,
        asked_question_ids=request_data.asked_question_ids or [],
        language=request_data.language or patient.language_pref,
    )

    return next_q
