"""
PRAVIX API — Symptoms & AI Extraction Routes

Handles recording patient symptoms (via voice-first intake or text fallback),
running STT/TTS and NLP extraction, storing AIAssessments,
and generating dynamic follow-up triage questions with spoken audio URLs.
"""

import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db.database import get_db
from backend.app.models.patient import Patient
from backend.app.models.clinical import SymptomRecord, AIAssessment
from backend.app.schemas.clinical import SymptomRecordCreate, SymptomRecordOut
from ai_service.nlp_symptom_extraction import extract_symptoms
from ai_service.question_engine import get_next_question
from ai_service.speech_to_text import transcribe_audio
from ai_service.text_to_speech import AUDIO_DIR, generate_speech_audio

router = APIRouter(prefix="/symptoms", tags=["Symptoms"])


class NextQuestionRequest(BaseModel):
    asked_question_ids: Optional[List[str]] = []
    language: Optional[str] = "en"


class NextQuestionResponse(BaseModel):
    question_id: str
    question: str
    audio_url: Optional[str] = ""
    is_complete: bool


class VoiceIntakeOut(BaseModel):
    id: int
    patient_id: int
    transcribed_text: str
    extracted_symptoms: List[dict]
    language: str
    next_question: NextQuestionResponse


@router.post("/", response_model=SymptomRecordOut, status_code=status.HTTP_201_CREATED)
async def record_symptoms(
    symptom_data: SymptomRecordCreate,
    db: Session = Depends(get_db),
):
    """
    Record patient symptoms (Text fallback path), run NLP extraction, and log AI Assessment.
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

    # 2. Create AIAssessment DB entry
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


@router.post("/voice-intake", response_model=VoiceIntakeOut, status_code=status.HTTP_201_CREATED)
async def voice_symptom_intake(
    patient_id: int = Form(...),
    language: str = Form("en"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Voice-first symptom intake endpoint.
    Transcribes uploaded audio via STT, extracts symptoms via NLP, saves to DB,
    generates follow-up question with TTS audio URL, and logs audit event.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

    # Read audio bytes & run STT
    audio_bytes = await file.read()
    transcribed_text = transcribe_audio(audio_bytes, language=language)

    # Run AI NLP Symptom Extraction on transcribed text
    nlp_result = extract_symptoms(transcribed_text, language)
    duration = nlp_result["duration_days"]

    # 1. Create SymptomRecord DB entry
    symptom_record = SymptomRecord(
        patient_id=patient_id,
        symptom_text=transcribed_text,
        extracted_symptoms=nlp_result["extracted_symptoms"],
        duration_days=duration,
        language=language,
    )
    db.add(symptom_record)
    db.commit()
    db.refresh(symptom_record)

    # 2. Create AIAssessment DB entry
    prelim_risk = "RED" if nlp_result["red_flags"] else "GREEN"
    ai_assessment = AIAssessment(
        patient_id=patient_id,
        structured_symptoms=nlp_result,
        clinical_summary=f"Voice Intake - Primary symptom: {nlp_result['primary_symptom']}. Duration: {duration} days. Red flags: {nlp_result['red_flags']}",
        preliminary_risk=prelim_risk,
    )
    db.add(ai_assessment)
    db.commit()

    # 3. Log Voice Audit
    from backend.app.services.audit_service import log_audit
    log_audit(db, action="VOICE_INTAKE_PROCESSED", target_table="symptom_records", target_id=symptom_record.id)

    # 4. Generate next follow-up question with TTS audio URL
    next_q = get_next_question(
        extracted_symptoms_data=nlp_result,
        asked_question_ids=[],
        language=language,
    )

    return {
        "id": symptom_record.id,
        "patient_id": patient_id,
        "transcribed_text": transcribed_text,
        "extracted_symptoms": nlp_result["extracted_symptoms"],
        "language": language,
        "next_question": next_q,
    }


@router.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """
    Serves generated TTS MP3 audio files for frontend audio playback.
    """
    # Prevent path traversal
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(AUDIO_DIR, safe_filename)

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Audio file '{safe_filename}' not found.",
        )

    return FileResponse(file_path, media_type="audio/mpeg")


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
    Generate the next dynamic follow-up question based on patient's recorded symptoms,
    including spoken TTS audio URL.
    """
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found",
        )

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
