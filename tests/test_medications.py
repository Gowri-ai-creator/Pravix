"""
PRAVIX — Medication Authorization & Clinical Safety Tests

Tests for:
1. test_prescription_requires_doctor_id_rejected — Key clinical safety guardrail:
   Verifies that creating a prescription WITHOUT a valid doctor_id is strictly REJECTED (HTTP 422).
2. Full lifecycle: Prescribe (PENDING) -> Authorize (AUTHORIZED) -> Dispense (DISPENSED).
3. Attempting to dispense an unauthorized (PENDING) prescription is REJECTED (HTTP 400).
4. Medication catalog lookup.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base, get_db
from backend.app.main import app

# Import models
from backend.app.models import (  # noqa: F401
    User, Patient, VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction, Medication, Prescription, DispensingTransaction,
)
from backend.app.models.enums import UserRole

# Isolated Test DB Setup
med_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

MedTestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=med_test_engine)


@pytest.fixture
def setup_med_data():
    """Reset isolated DB tables and seed test patient, doctor, and medication catalog."""
    Base.metadata.drop_all(bind=med_test_engine)
    Base.metadata.create_all(bind=med_test_engine)

    def override_get_db():
        db = MedTestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    db = MedTestSessionLocal()
    # 1. Seed Doctor
    user = User(
        role=UserRole.DOCTOR,
        name="Dr. Verified Staff",
        username="doc_med_test",
        hashed_password="hashed_pass",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    doctor = Doctor(
        id=1,
        user_id=user.id,
        name="Dr. Verified Staff",
        specialization="General Practice",
        license_id="DOC-9999",
    )
    db.add(doctor)
    db.commit()

    # 2. Seed Patient
    p_res = test_client.post("/patients/register", json={"name": "Med Patient", "age": 35})
    patient_id = p_res.json()["id"]

    # 3. Seed Medication Catalog
    cat_res = test_client.get("/medications/")
    meds = cat_res.json()
    med_id = meds[0]["id"]

    db.close()

    yield {"client": test_client, "patient_id": patient_id, "doctor_id": 1, "medicine_id": med_id}

    app.dependency_overrides.clear()


def test_prescription_requires_doctor_id_rejected(setup_med_data):
    """
    CRITICAL CLINICAL SAFETY GUARDRAIL TEST:
    Attempting to create a prescription WITHOUT a valid doctor_id MUST be rejected with HTTP 422.
    AI or triage cannot directly create prescriptions.
    """
    client = setup_med_data["client"]
    pid = setup_med_data["patient_id"]
    mid = setup_med_data["medicine_id"]

    # 1. Missing doctor_id payload
    payload_no_doctor = {
        "patient_id": pid,
        "doctor_id": None,
        "medicine_id": mid,
        "dose": "500mg once daily",
        "duration": "3 days",
        "quantity": 3,
    }
    response1 = client.post("/medications/prescribe", json=payload_no_doctor)
    assert response1.status_code == 422

    # 2. Invalid non-existent doctor_id payload
    payload_bad_doctor = {
        "patient_id": pid,
        "doctor_id": 9999,  # non-existent
        "medicine_id": mid,
        "dose": "500mg once daily",
        "duration": "3 days",
        "quantity": 3,
    }
    response2 = client.post("/medications/prescribe", json=payload_bad_doctor)
    assert response2.status_code == 422


def test_full_prescription_authorization_dispense_lifecycle(setup_med_data):
    """
    Full happy path test:
    POST /medications/prescribe (PENDING)
    -> PATCH /medications/prescribe/{id}/authorize (AUTHORIZED)
    -> PATCH /medications/prescribe/{id}/dispense (DISPENSED & transaction created)
    """
    client = setup_med_data["client"]
    pid = setup_med_data["patient_id"]
    did = setup_med_data["doctor_id"]
    mid = setup_med_data["medicine_id"]

    # 1. Prescribe (Status: PENDING)
    prescribe_payload = {
        "patient_id": pid,
        "doctor_id": did,
        "medicine_id": mid,
        "dose": "500mg twice daily after meals",
        "duration": "5 days",
        "quantity": 10,
    }
    res1 = client.post("/medications/prescribe", json=prescribe_payload)
    assert res1.status_code == 201
    p_data = res1.json()
    p_id = p_data["id"]
    assert p_data["status"] == "pending"
    assert p_data["doctor_id"] == did

    # 2. Authorize by Doctor (Status: AUTHORIZED)
    res2 = client.patch(f"/medications/prescribe/{p_id}/authorize", json={"doctor_id": did})
    assert res2.status_code == 200
    auth_data = res2.json()
    assert auth_data["status"] == "authorized"

    # 3. Dispense (Status: DISPENSED)
    res3 = client.patch(f"/medications/prescribe/{p_id}/dispense")
    assert res3.status_code == 200
    disp_data = res3.json()
    assert disp_data["status"] == "dispensed"
    assert "dispensing_transaction_id" in disp_data

    # 4. Fetch Patient Prescriptions
    res4 = client.get(f"/medications/prescriptions/patient/{pid}")
    assert res4.status_code == 200
    p_list = res4.json()
    assert len(p_list) >= 1
    assert p_list[0]["status"] == "dispensed"


def test_cannot_dispense_unauthorized_prescription(setup_med_data):
    """
    CLINICAL SAFETY GUARDRAIL TEST:
    Attempting to dispense a prescription in PENDING status (before doctor authorization) MUST fail (HTTP 400).
    """
    client = setup_med_data["client"]
    pid = setup_med_data["patient_id"]
    did = setup_med_data["doctor_id"]
    mid = setup_med_data["medicine_id"]

    # 1. Prescribe (Status: PENDING)
    res1 = client.post(
        "/medications/prescribe",
        json={
            "patient_id": pid,
            "doctor_id": did,
            "medicine_id": mid,
            "dose": "500mg",
            "duration": "1 day",
            "quantity": 1,
        },
    )
    p_id = res1.json()["id"]

    # 2. Try to dispense directly WITHOUT authorizing first
    disp_res = client.patch(f"/medications/prescribe/{p_id}/dispense")
    assert disp_res.status_code == 400
    assert "Clinical Safety Violation" in disp_res.json()["detail"]


def test_get_medication_catalog(setup_med_data):
    """GET /medications/ returns catalog list."""
    client = setup_med_data["client"]
    res = client.get("/medications/")
    assert res.status_code == 200
    catalog = res.json()
    assert isinstance(catalog, list)
    assert len(catalog) >= 5
