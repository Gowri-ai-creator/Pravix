"""
PRAVIX — Vitals API Tests

Tests for:
1. Recording vitals for a patient (`POST /vitals/`) with valid range.
2. Range validation rejection (`POST /vitals/` with nonsense values -> 422 Unprocessable Entity).
3. Retrieving vitals history by patient ID (`GET /vitals/{patient_id}`).
4. Retrieving a specific vital record (`GET /vitals/record/{vital_id}`).
5. Invalid patient handling (404 Not Found).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app

# Import models
from backend.app.models import (  # noqa: F401
    User, Patient, VitalRecord,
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
    """Ensure a patient exists for testing vitals."""
    res = client.get("/patients/1")
    if res.status_code != 200:
        client.post("/patients/register", json={"name": "Vitals Test Patient", "age": 40})


def test_record_vitals_valid():
    """POST /vitals/ with valid data should return 201 Created and stored metrics."""
    payload = {
        "patient_id": 1,
        "temperature": 37.2,
        "pulse": 78,
        "spo2": 99,
        "bp_systolic": 122,
        "bp_diastolic": 81,
    }
    response = client.post("/vitals/", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["patient_id"] == 1
    assert data["temperature"] == 37.2
    assert data["pulse"] == 78
    assert data["spo2"] == 99
    assert data["bp_systolic"] == 122
    assert data["bp_diastolic"] == 81
    assert "id" in data
    assert "recorded_at" in data


def test_record_vitals_invalid_pulse_high():
    """POST /vitals/ with pulse=500 should fail with 422 Unprocessable Entity."""
    payload = {
        "patient_id": 1,
        "pulse": 500,
    }
    response = client.post("/vitals/", json=payload)
    assert response.status_code == 422


def test_record_vitals_invalid_temp_low():
    """POST /vitals/ with temperature=20.0 should fail with 422 Unprocessable Entity."""
    payload = {
        "patient_id": 1,
        "temperature": 20.0,
    }
    response = client.post("/vitals/", json=payload)
    assert response.status_code == 422


def test_record_vitals_invalid_spo2_high():
    """POST /vitals/ with spo2=150 should fail with 422 Unprocessable Entity."""
    payload = {
        "patient_id": 1,
        "spo2": 150,
    }
    response = client.post("/vitals/", json=payload)
    assert response.status_code == 422


def test_record_vitals_invalid_patient():
    """POST /vitals/ with non-existent patient_id should return 404 Not Found."""
    payload = {
        "patient_id": 9999,
        "temperature": 36.8,
        "pulse": 70,
        "spo2": 98,
        "bp_systolic": 120,
        "bp_diastolic": 80,
    }
    response = client.post("/vitals/", json=payload)
    assert response.status_code == 404


def test_get_patient_vitals():
    """GET /vitals/{patient_id} should return list of recorded vitals for patient."""
    response = client.get("/vitals/1")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["patient_id"] == 1


def test_get_vital_record_by_id():
    """GET /vitals/record/{vital_id} should return specific vital record."""
    response = client.get("/vitals/record/1")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 1
    assert data["patient_id"] == 1


def test_get_vital_record_not_found():
    """GET /vitals/record/9999 should return 404 Not Found."""
    response = client.get("/vitals/record/9999")
    assert response.status_code == 404
