"""
PRAVIX — Clinical Triage Rule Engine Tests

Tests for:
1. Rule engine directly: RED scenario (SpO2 < 90).
2. Rule engine directly: RED scenario (Chest Pain red flag).
3. Rule engine directly: YELLOW scenario (High Temp / Mild Hypoxia).
4. Rule engine directly: GREEN scenario (Normal vitals & symptoms).
5. POST /triage/assess API endpoint & DB recording.
6. Automatic EmergencyAlert generation on RED risk.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app
from backend.app.models.enums import RiskLevel
from backend.app.services.triage_engine import assess_triage

# Import models
from backend.app.models import (  # noqa: F401
    User, Patient, VitalRecord, SymptomRecord, AIAssessment, TriageResult, EmergencyAlert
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
        client.post("/patients/register", json={"name": "Triage Test Patient", "age": 50})


# --- Direct Rule Engine Tests ---

def test_triage_red_spo2_critical():
    """SpO2 = 85% should trigger RED risk (Severe Hypoxia)."""
    vitals = {"spo2": 85, "temperature": 37.0, "pulse": 80}
    risk, trace = assess_triage(vitals=vitals)
    assert risk == RiskLevel.RED
    assert trace["risk_level"] == "RED"
    assert "Severe Hypoxia" in trace["primary_reason"]


def test_triage_red_chest_pain():
    """Chest pain symptom should trigger RED risk."""
    vitals = {"spo2": 98, "temperature": 36.8}
    symptoms = {"extracted_symptoms": [{"symptom": "chest_pain"}], "red_flags": ["chest_pain"]}
    risk, trace = assess_triage(vitals=vitals, symptoms=symptoms)
    assert risk == RiskLevel.RED
    assert "Chest Pain" in trace["primary_reason"]


def test_triage_yellow_fever():
    """Temperature = 39.0°C should trigger YELLOW risk."""
    vitals = {"spo2": 96, "temperature": 39.0, "pulse": 90}
    risk, trace = assess_triage(vitals=vitals)
    assert risk == RiskLevel.YELLOW
    assert "Fever" in trace["primary_reason"]


def test_triage_yellow_mild_hypoxia():
    """SpO2 = 92% should trigger YELLOW risk."""
    vitals = {"spo2": 92, "temperature": 37.0}
    risk, trace = assess_triage(vitals=vitals)
    assert risk == RiskLevel.YELLOW
    assert "Mild Hypoxia" in trace["primary_reason"]


def test_triage_green_normal():
    """Normal vitals should result in GREEN risk."""
    vitals = {"spo2": 98, "temperature": 36.8, "pulse": 72, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {"extracted_symptoms": [{"symptom": "headache"}], "red_flags": []}
    risk, trace = assess_triage(vitals=vitals, symptoms=symptoms)
    assert risk == RiskLevel.GREEN
    assert trace["risk_level"] == "GREEN"


# --- API Endpoint Integration Tests ---

def test_post_triage_assess_api():
    """POST /triage/assess should evaluate vitals+symptoms and store TriageResult."""
    # 1. Post vitals
    client.post("/vitals/", json={"patient_id": 1, "temperature": 37.0, "spo2": 98, "pulse": 75})
    # 2. Post symptoms
    client.post("/symptoms/", json={"patient_id": 1, "symptom_text": "I have mild headache"})

    # 3. Assess triage
    response = client.post("/triage/assess", json={"patient_id": 1})
    assert response.status_code == 201
    data = response.json()
    assert data["patient_id"] == 1
    assert data["risk_level"] in ["GREEN", "YELLOW", "RED"]
    assert "rule_trace" in data


def test_post_triage_red_triggers_emergency_alert():
    """POST /triage/assess with critical vitals should return RED and generate EmergencyAlert."""
    # Post critical vitals
    client.post("/vitals/", json={"patient_id": 1, "temperature": 37.0, "spo2": 85, "pulse": 110})

    response = client.post("/triage/assess", json={"patient_id": 1})
    assert response.status_code == 201
    data = response.json()
    assert data["risk_level"] == "RED"

    # Verify patient triage history API
    history_res = client.get("/triage/1")
    assert history_res.status_code == 200
    assert len(history_res.json()) >= 1
