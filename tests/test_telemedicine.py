"""
PRAVIX — Telemedicine API Tests

Tests for:
1. POST /telemedicine/session — Session creation (Status: PENDING)
2. PATCH /telemedicine/session/{id}/start — Session start (Status: IN_PROGRESS)
3. GET /telemedicine/session/{id} — Detailed session lookup
4. PATCH /telemedicine/session/{id}/close — Session completion with decision (MEDICATION / ADVICE / REFERRAL)
5. Error handling (invalid decision 422, non-existent session 404)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app

# Import all models
from backend.app.models import (  # noqa: F401
    User, Patient, VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction,
)

# Isolated Test DB Setup
telem_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TelemTestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=telem_test_engine)


@pytest.fixture
def setup_telem_data():
    """Reset isolated DB tables and seed test patient and doctor."""
    Base.metadata.drop_all(bind=telem_test_engine)
    Base.metadata.create_all(bind=telem_test_engine)

    def override_get_db():
        db = TelemTestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    # Create Patient
    p_res = test_client.post("/patients/register", json={"name": "Telemed Patient", "age": 45, "gender": "female"})
    patient_id = p_res.json()["id"]

    yield {"client": test_client, "patient_id": patient_id}

    app.dependency_overrides.clear()


def test_create_telemedicine_session(setup_telem_data):
    """POST /telemedicine/session creates a consultation session in PENDING status."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    response = client.post("/telemedicine/session", json={"patient_id": pid, "notes": "Initial telemedicine call"})
    assert response.status_code == 201
    data = response.json()
    assert data["patient_id"] == pid
    assert data["status"] == "pending"
    assert "id" in data


def test_start_telemedicine_session(setup_telem_data):
    """PATCH /telemedicine/session/{id}/start updates status to IN_PROGRESS."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    # 1. Create
    c_res = client.post("/telemedicine/session", json={"patient_id": pid})
    session_id = c_res.json()["id"]

    # 2. Start
    s_res = client.patch(f"/telemedicine/session/{session_id}/start")
    assert s_res.status_code == 200
    data = s_res.json()
    assert data["status"] == "in_progress"
    assert data["started_at"] is not None


def test_get_telemedicine_session_details(setup_telem_data):
    """GET /telemedicine/session/{id} returns session details with patient and doctor info."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    c_res = client.post("/telemedicine/session", json={"patient_id": pid})
    session_id = c_res.json()["id"]

    s_res = client.get(f"/telemedicine/session/{session_id}")
    assert s_res.status_code == 200
    data = s_res.json()
    assert data["id"] == session_id
    assert data["patient"]["name"] == "Telemed Patient"
    assert "doctor" in data


def test_close_telemedicine_session_medication(setup_telem_data):
    """PATCH /telemedicine/session/{id}/close with MEDICATION sets status to CLOSED and next_step to PROCEED_TO_PRESCRIPTION."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    c_res = client.post("/telemedicine/session", json={"patient_id": pid})
    session_id = c_res.json()["id"]
    client.patch(f"/telemedicine/session/{session_id}/start")

    # Close with decision
    payload = {
        "doctor_decision": "MEDICATION",
        "notes": "Prescribed Paracetamol 500mg for fever reduction.",
    }
    close_res = client.patch(f"/telemedicine/session/{session_id}/close", json=payload)
    assert close_res.status_code == 200
    data = close_res.json()
    assert data["status"] == "closed"
    assert data["doctor_decision"] == "MEDICATION"
    assert data["next_step"] == "PROCEED_TO_PRESCRIPTION"


def test_close_telemedicine_session_advice(setup_telem_data):
    """PATCH /telemedicine/session/{id}/close with ADVICE resolves case."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    c_res = client.post("/telemedicine/session", json={"patient_id": pid})
    session_id = c_res.json()["id"]

    close_res = client.patch(
        f"/telemedicine/session/{session_id}/close",
        json={"doctor_decision": "ADVICE", "notes": "Advised bed rest and hydration."},
    )
    assert close_res.status_code == 200
    data = close_res.json()
    assert data["next_step"] == "CASE_RESOLVED"


def test_close_telemedicine_session_invalid_decision(setup_telem_data):
    """Invalid doctor_decision choice returns 422 Unprocessable Entity."""
    client = setup_telem_data["client"]
    pid = setup_telem_data["patient_id"]

    c_res = client.post("/telemedicine/session", json={"patient_id": pid})
    session_id = c_res.json()["id"]

    close_res = client.patch(
        f"/telemedicine/session/{session_id}/close",
        json={"doctor_decision": "INVALID_OPTION"},
    )
    assert close_res.status_code == 422


def test_telemedicine_session_not_found(setup_telem_data):
    """Non-existent session ID returns 404."""
    client = setup_telem_data["client"]
    res = client.get("/telemedicine/session/9999")
    assert res.status_code == 404
