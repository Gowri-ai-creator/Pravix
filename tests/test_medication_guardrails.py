"""
PRAVIX Test Suite — Medication Guardrail Bypass & Security Tests

Verifies clinical safety guardrails:
- Reject prescribing without doctor_id (HTTP 422)
- Reject prescribing with null doctor_id (HTTP 422)
- Reject dispensing a PENDING prescription (HTTP 400 - must be AUTHORIZED first)
- Reject authorizing a non-existent prescription (HTTP 400)
- Reject dispensing a non-existent prescription (HTTP 400)
- Reject prescribing for non-existent patient or medication (HTTP 422)
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.models.user import User
from backend.app.models.clinical import Doctor
from backend.app.models.enums import UserRole

client = TestClient(app)


@pytest.fixture(autouse=True)
def seed_test_doctor(db_session):
    """Seed Doctor ID #1 for medication guardrail tests."""
    doc = db_session.query(Doctor).filter(Doctor.id == 1).first()
    if not doc:
        user = User(
            id=1,
            role=UserRole.DOCTOR,
            name="Dr. Security Tester",
            username="doc_security_test",
            hashed_password="hashed_pass"
        )
        db_session.add(user)
        db_session.commit()
        doctor = Doctor(
            id=1,
            user_id=user.id,
            name="Dr. Security Tester",
            specialization="Clinical Safety",
            license_id="LIC-SAFE-001"
        )
        db_session.add(doctor)
        db_session.commit()


def test_bypass_attempt_missing_doctor_id():
    """Attempting to prescribe without doctor_id must be rejected with 422."""
    payload = {
        "patient_id": 1,
        "medicine_id": 1,
        "dose": "500mg daily",
        "duration": "5 days",
        "quantity": 10
        # doctor_id omitted!
    }
    response = client.post("/medications/prescribe", json=payload)
    assert response.status_code == 422


def test_bypass_attempt_null_doctor_id():
    """Attempting to prescribe with null doctor_id must be rejected with 422."""
    payload = {
        "patient_id": 1,
        "doctor_id": None,
        "medicine_id": 1,
        "dose": "500mg daily",
        "duration": "5 days",
        "quantity": 10
    }
    response = client.post("/medications/prescribe", json=payload)
    assert response.status_code == 422


def test_prescribe_nonexistent_patient():
    """Prescribing for a non-existent patient ID must fail."""
    payload = {
        "patient_id": 99999,
        "doctor_id": 1,
        "medicine_id": 1,
        "dose": "500mg daily",
        "duration": "5 days",
        "quantity": 10
    }
    response = client.post("/medications/prescribe", json=payload)
    assert response.status_code == 422
    assert "Patient with ID 99999 not found" in response.json()["detail"]


def test_prescribe_nonexistent_medicine():
    """Prescribing a non-existent medicine ID must fail."""
    # Seed medication catalog first
    client.get("/medications/")

    # Register valid patient
    patient_res = client.post("/patients/register", json={
        "name": "Guardrail Patient", "age": 45, "gender": "female", "phone": "555-4321"
    })
    patient_id = patient_res.json()["id"]

    payload = {
        "patient_id": patient_id,
        "doctor_id": 1,
        "medicine_id": 99999,
        "dose": "500mg daily",
        "duration": "5 days",
        "quantity": 10
    }
    response = client.post("/medications/prescribe", json=payload)
    assert response.status_code == 422
    assert "Medication with ID 99999 not found" in response.json()["detail"]


def test_dispense_pending_prescription_rejected():
    """Attempting to dispense a prescription in PENDING status (bypassing doctor authorization) must be rejected."""
    # 1. Seed catalog & register patient
    client.get("/medications/")
    patient_res = client.post("/patients/register", json={
        "name": "Bypass Test Patient", "age": 30, "gender": "male", "phone": "555-8888"
    })
    patient_id = patient_res.json()["id"]

    # 2. Create PENDING prescription
    prescribe_res = client.post("/medications/prescribe", json={
        "patient_id": patient_id,
        "doctor_id": 1,
        "medicine_id": 1,
        "dose": "500mg daily",
        "duration": "3 days",
        "quantity": 6
    })
    rx_id = prescribe_res.json()["id"]
    assert prescribe_res.json()["status"] == "pending"

    # 3. Attempt dispensing directly WITHOUT authorizing first!
    dispense_res = client.patch(f"/medications/prescribe/{rx_id}/dispense")
    assert dispense_res.status_code == 400
    assert "is not authorized for dispensing" in dispense_res.json()["detail"].lower() or "pending" in dispense_res.json()["detail"].lower()


def test_authorize_nonexistent_prescription():
    response = client.patch("/medications/prescribe/99999/authorize", json={"doctor_id": 1})
    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()


def test_dispense_nonexistent_prescription():
    response = client.patch("/medications/prescribe/99999/dispense")
    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()
