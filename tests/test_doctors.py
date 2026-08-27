"""
PRAVIX — Doctor Dashboard API Tests

Tests for:
1. GET /doctors/queue — Grouping and sorting queue by risk priority (RED first, YELLOW, GREEN).
2. GET /doctors/case/{id} — Full clinical case details retrieval.
3. POST /doctors/case/{id}/action — Recording doctor consultation actions.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app

# Import models
from backend.app.models import (  # noqa: F401
    User, Patient, VitalRecord, SymptomRecord, AIAssessment, TriageResult, Doctor, Consultation, DoctorAction
)

# Isolated Test DB Setup for Doctor tests
doctor_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

DoctorTestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=doctor_test_engine)


@pytest.fixture
def setup_queue_data():
    """Reset isolated DB tables and seed test patients with RED, YELLOW, and GREEN triage results."""
    Base.metadata.drop_all(bind=doctor_test_engine)
    Base.metadata.create_all(bind=doctor_test_engine)

    def override_get_db():
        db = DoctorTestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    # Patient 1: GREEN
    res1 = test_client.post("/patients/register", json={"name": "Doc Green Patient", "age": 30})
    p1_id = res1.json()["id"]
    test_client.post("/vitals/", json={"patient_id": p1_id, "temperature": 36.6, "pulse": 70, "spo2": 98})
    test_client.post("/symptoms/", json={"patient_id": p1_id, "symptom_text": "mild headache"})
    test_client.post("/triage/assess", json={"patient_id": p1_id})

    # Patient 2: RED (SpO2=85%)
    res2 = test_client.post("/patients/register", json={"name": "Doc Red Patient", "age": 60})
    p2_id = res2.json()["id"]
    test_client.post("/vitals/", json={"patient_id": p2_id, "temperature": 37.0, "pulse": 110, "spo2": 85})
    test_client.post("/symptoms/", json={"patient_id": p2_id, "symptom_text": "severe shortness of breath"})
    test_client.post("/triage/assess", json={"patient_id": p2_id})

    # Patient 3: YELLOW (Temp=39°C)
    res3 = test_client.post("/patients/register", json={"name": "Doc Yellow Patient", "age": 40})
    p3_id = res3.json()["id"]
    test_client.post("/vitals/", json={"patient_id": p3_id, "temperature": 39.0, "pulse": 95, "spo2": 96})
    test_client.post("/symptoms/", json={"patient_id": p3_id, "symptom_text": "fever for 2 days"})
    test_client.post("/triage/assess", json={"patient_id": p3_id})

    yield {"client": test_client, "p1": p1_id, "p2": p2_id, "p3": p3_id}

    app.dependency_overrides.clear()


def test_doctors_queue_ordering(setup_queue_data):
    """GET /doctors/queue should return RED patients first, then YELLOW, then GREEN."""
    test_client = setup_queue_data["client"]
    response = test_client.get("/doctors/queue")
    assert response.status_code == 200
    queue = response.json()
    assert isinstance(queue, list)
    assert len(queue) >= 3

    # Check risk ordering
    risk_levels = [item["risk_level"] for item in queue]
    assert risk_levels[0] == "RED"
    assert risk_levels[1] == "YELLOW"
    assert risk_levels[2] == "GREEN"


def test_doctors_case_details(setup_queue_data):
    """GET /doctors/case/{patient_id} should return complete clinical case data."""
    test_client = setup_queue_data["client"]
    p2_id = setup_queue_data["p2"]
    response = test_client.get(f"/doctors/case/{p2_id}")  # Red patient
    assert response.status_code == 200
    case_data = response.json()

    assert "patient" in case_data
    assert case_data["patient"]["name"] == "Doc Red Patient"
    assert "vitals" in case_data
    assert len(case_data["vitals"]) >= 1
    assert "symptoms" in case_data
    assert "triage" in case_data
    assert case_data["triage"]["risk_level"] == "RED"
    assert "rule_trace" in case_data["triage"]


def test_doctors_case_not_found(setup_queue_data):
    """GET /doctors/case/9999 should return 404 Not Found."""
    test_client = setup_queue_data["client"]
    response = test_client.get("/doctors/case/9999")
    assert response.status_code == 404


def test_record_doctor_action(setup_queue_data):
    """POST /doctors/case/{patient_id}/action should record consultation action."""
    test_client = setup_queue_data["client"]
    p2_id = setup_queue_data["p2"]
    payload = {
        "doctor_id": 1,
        "action_type": "START_CONSULTATION",
        "notes": "Initiated emergency video review for hypoxemia.",
    }
    response = test_client.post(f"/doctors/case/{p2_id}/action", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["action_type"] == "START_CONSULTATION"
    assert "action_id" in data


def test_record_doctor_close_case(setup_queue_data):
    """POST /doctors/case/{patient_id}/action with CLOSE_CASE should close consultation."""
    test_client = setup_queue_data["client"]
    p2_id = setup_queue_data["p2"]
    payload = {
        "doctor_id": 1,
        "action_type": "CLOSE_CASE",
        "notes": "Patient stabilized and transferred to emergency ward.",
    }
    response = test_client.post(f"/doctors/case/{p2_id}/action", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["action_type"] == "CLOSE_CASE"
