"""
PRAVIX — Patient API Tests

Tests for:
1. Patient registration via API
2. Patient lookup by ID
3. Consent submission and retrieval
4. Auth login flow
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app

# Import all models to register them
from backend.app.models import (  # noqa: F401
    User, Patient, PatientConsent, MedicalHistory, Allergy,
    VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction,
    Medication, Prescription, DispensingTransaction,
    EmergencyAlert, Notification, AuditLog,
)


# --- Test DB Setup (in-memory SQLite with shared connection) ---
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# Create all tables
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_patients_db():
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


# --- Patient Registration Tests ---

def test_register_patient():
    """POST /patients/register should create a patient and return it."""
    payload = {
        "name": "Rajesh Kumar",
        "age": 35,
        "gender": "male",
        "language_pref": "ta",
        "contact": "9876543210",
    }
    response = client.post("/patients/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Rajesh Kumar"
    assert data["age"] == 35
    assert data["gender"] == "male"
    assert data["language_pref"] == "ta"
    assert data["contact"] == "9876543210"
    assert "id" in data
    assert "created_at" in data


def test_register_patient_minimal():
    """Register with only required fields (name)."""
    payload = {"name": "Priya"}
    response = client.post("/patients/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Priya"
    assert data["language_pref"] == "en"  # default


def test_get_patient():
    """GET /patients/{id} should return the patient."""
    response = client.get("/patients/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "Rajesh Kumar"


def test_get_patient_not_found():
    """GET /patients/999 should return 404."""
    response = client.get("/patients/999")
    assert response.status_code == 404


def test_update_patient():
    """PUT /patients/{id} should update the patient."""
    payload = {"contact": "9999999999"}
    response = client.put("/patients/1", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["contact"] == "9999999999"
    assert data["name"] == "Rajesh Kumar"  # unchanged


# --- Consent Tests ---

def test_record_consent():
    """POST /patients/{id}/consent should create a consent record."""
    payload = {
        "patient_id": 1,
        "consent_type": "data_collection",
        "granted": True,
    }
    response = client.post("/patients/1/consent", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["patient_id"] == 1
    assert data["consent_type"] == "data_collection"
    assert data["granted"] is True
    assert "timestamp" in data


def test_record_multiple_consents():
    """Record all 4 consent types."""
    consent_types = ["voice_processing", "telemedicine", "record_storage"]
    for ctype in consent_types:
        response = client.post(
            "/patients/1/consent",
            json={"patient_id": 1, "consent_type": ctype, "granted": True},
        )
        assert response.status_code == 201


def test_get_patient_consents():
    """GET /patients/{id}/consents should return all consent records."""
    response = client.get("/patients/1/consents")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 4  # data_collection + voice + tele + record
    consent_types = {c["consent_type"] for c in data}
    assert "data_collection" in consent_types
    assert "voice_processing" in consent_types
    assert "telemedicine" in consent_types
    assert "record_storage" in consent_types


def test_consent_for_invalid_patient():
    """Consent for non-existent patient should return 404."""
    response = client.post(
        "/patients/999/consent",
        json={"patient_id": 999, "consent_type": "data_collection", "granted": True},
    )
    assert response.status_code == 404


# --- Auth Tests ---

def test_register_user():
    """POST /auth/register for a doctor user."""
    payload = {
        "role": "doctor",
        "name": "Dr. Anand",
        "username": "dr_anand",
        "email": "anand@pravix.health",
        "password": "securepass123",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Dr. Anand"
    assert data["role"] == "doctor"
    assert "hashed_password" not in data  # never exposed


def test_register_duplicate_user():
    """Duplicate username should return 409."""
    payload = {
        "role": "doctor",
        "name": "Dr. Duplicate",
        "username": "dr_anand",
        "password": "pass",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 409


def test_login_success():
    """POST /auth/login with valid credentials returns a token."""
    response = client.post(
        "/auth/login",
        data={"username": "dr_anand", "password": "securepass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password():
    """POST /auth/login with wrong password returns 401."""
    response = client.post(
        "/auth/login",
        data={"username": "dr_anand", "password": "wrongpassword"},
    )
    assert response.status_code == 401
