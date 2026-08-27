"""
PRAVIX — Symptoms & NLP Extraction API Tests

Tests for:
1. NLP symptom extraction directly (English, Tamil, Hindi, duration parsing).
2. Dynamic follow-up question engine logic.
3. POST /symptoms/ — storing symptom record & AI assessment in database.
4. POST /symptoms/{id}/next-question — dynamic follow-up generation.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app
from ai_service.nlp_symptom_extraction import extract_symptoms, extract_duration_days
from ai_service.question_engine import get_next_question

# Import models
from backend.app.models import (  # noqa: F401
    User, Patient, SymptomRecord, AIAssessment,
)

# Test DB Setup
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_patient():
    """Ensure test patient exists."""
    res = client.get("/patients/1")
    if res.status_code != 200:
        client.post("/patients/register", json={"name": "Symptom Test Patient", "age": 45, "language_pref": "en"})


# --- NLP Extraction Unit Tests ---

def test_nlp_extraction_fever_duration():
    """Verify 'I have fever for 3 days' extracts fever and duration=3."""
    result = extract_symptoms("I have fever for 3 days")
    assert result["primary_symptom"] == "fever"
    assert result["duration_days"] == 3
    symptom_keys = [s["symptom"] for s in result["extracted_symptoms"]]
    assert "fever" in symptom_keys


def test_nlp_extraction_red_flag_chest_pain():
    """Verify chest pain triggers red_flag detection."""
    result = extract_symptoms("I have chest pain and shortness of breath since yesterday")
    assert "chest_pain" in result["red_flags"]
    assert "shortness_of_breath" in result["red_flags"]
    assert result["duration_days"] == 2  # since yesterday = 2


def test_nlp_extraction_tamil():
    """Verify Tamil keyword matching for fever and cough."""
    result = extract_symptoms("எனக்கு 2 நாட்கள் காய்ச்சல் மற்றும் இருமல் உள்ளது")
    symptom_keys = [s["symptom"] for s in result["extracted_symptoms"]]
    assert "fever" in symptom_keys
    assert "cough" in symptom_keys
    assert result["duration_days"] == 2


# --- Question Engine Unit Tests ---

def test_question_engine_fever_triggers_breathing():
    """Given fever, question engine should ask about breathing/cough."""
    extracted = extract_symptoms("I have fever")
    next_q = get_next_question(extracted, asked_question_ids=[], language="en")
    assert next_q["is_complete"] is False
    assert next_q["question_id"] in ["ask_breathing", "ask_cough"]


def test_question_engine_max_questions():
    """After 3 asked questions, system should mark flow complete."""
    extracted = extract_symptoms("I have fever")
    asked = ["ask_breathing", "ask_cough", "ask_fever_chills"]
    next_q = get_next_question(extracted, asked_question_ids=asked, language="en")
    assert next_q["is_complete"] is True
    assert next_q["question_id"] == "complete"


# --- API Endpoint Integration Tests ---

def test_post_symptoms_api():
    """POST /symptoms/ should store record and AI assessment in DB."""
    payload = {
        "patient_id": 1,
        "symptom_text": "I have fever for 3 days and severe headache",
        "language": "en",
    }
    response = client.post("/symptoms/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["patient_id"] == 1
    assert data["symptom_text"] == payload["symptom_text"]
    assert data["duration_days"] == 3
    assert data["extracted_symptoms"] is not None


def test_get_patient_symptoms_api():
    """GET /symptoms/{patient_id} should return patient symptom history."""
    response = client.get("/symptoms/1")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["patient_id"] == 1


def test_next_question_api():
    """POST /symptoms/{id}/next-question should return next follow-up question."""
    payload = {
        "asked_question_ids": [],
        "language": "en",
    }
    response = client.post("/symptoms/1/next-question", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "question_id" in data
    assert "question" in data
    assert "is_complete" in data
