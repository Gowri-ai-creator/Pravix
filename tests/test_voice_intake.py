"""
PRAVIX Test Suite — Phase 14A Voice-First Conversion Unit & Integration Tests
"""

import os
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from ai_service.speech_to_text import transcribe_audio
from ai_service.text_to_speech import generate_speech_audio, AUDIO_DIR
from ai_service.question_engine import get_next_question
from backend.app.models.system import AuditLog

client = TestClient(app)


def test_speech_to_text_module():
    """Test STT transcription fallback handling."""
    # String fallback
    result_text = transcribe_audio("enakku kaaichal thalai vali", language="ta")
    assert "enakku kaaichal" in result_text or "STT Processing" in result_text or "Audio not understood" in result_text

    # Raw bytes handling
    sample_bytes = b"RIFF....WAVEfmt ...."
    bytes_result = transcribe_audio(sample_bytes, language="en")
    assert isinstance(bytes_result, str)


def test_text_to_speech_module():
    """Test TTS MP3 audio file generation."""
    test_text = "உங்களுக்கு மூச்சுத்திணறல் அல்லது சுவாசிப்பதில் சிரமம் உள்ளதா?"
    audio_url = generate_speech_audio(test_text, language="ta")

    assert audio_url.startswith("/symptoms/audio/")
    filename = os.path.basename(audio_url)
    file_path = os.path.join(AUDIO_DIR, filename)
    assert os.path.exists(file_path)


def test_question_engine_returns_audio_url():
    """Test that dynamic question engine includes TTS audio_url."""
    extracted_data = {
        "extracted_symptoms": [{"symptom": "fever"}],
        "red_flags": [],
        "duration_days": 2,
    }
    next_q = get_next_question(extracted_data, asked_question_ids=[], language="ta")

    assert "question_id" in next_q
    assert "question" in next_q
    assert "audio_url" in next_q
    assert next_q["audio_url"].startswith("/symptoms/audio/")


def test_voice_intake_api_endpoint(db_session):
    """Test POST /symptoms/voice-intake API endpoint with file upload and audit logging."""
    # 1. Register Patient first
    reg_res = client.post("/patients/register", json={
        "name": "Voice Patient Test",
        "age": 42,
        "gender": "female",
        "phone": "555-8888"
    })
    assert reg_res.status_code == 201, reg_res.text
    patient_id = reg_res.json()["id"]

    # 2. Upload dummy audio file to voice-intake
    sample_audio_content = b"RIFF1234WAVEfmt mock audio data for testing STT"
    files = {"file": ("test_symptom.wav", sample_audio_content, "audio/wav")}
    data = {"patient_id": patient_id, "language": "en"}

    voice_res = client.post("/symptoms/voice-intake", data=data, files=files)
    assert voice_res.status_code == 201, voice_res.text
    response_data = voice_res.json()

    assert response_data["patient_id"] == patient_id
    assert "transcribed_text" in response_data
    assert "next_question" in response_data
    assert response_data["next_question"]["audio_url"].startswith("/symptoms/audio/")

    # 3. Verify Audio GET endpoint serves the file
    audio_url = response_data["next_question"]["audio_url"]
    audio_res = client.get(audio_url)
    assert audio_res.status_code == 200
    assert audio_res.headers["content-type"] == "audio/mpeg"

    # 4. Verify Audit Log
    logs = db_session.query(AuditLog).filter(AuditLog.action == "VOICE_INTAKE_PROCESSED").all()
    assert len(logs) >= 1
