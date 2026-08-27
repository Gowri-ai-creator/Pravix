"""
PRAVIX — Medical Record Aggregation & PDF Report Tests

Tests for:
1. test_get_patient_report_json — Aggregates profile, vitals, symptoms, triage, consultation, and prescriptions into a single JSON object.
2. test_get_patient_pdf_report — Generates valid ReportLab PDF bytes (%PDF-) for a patient visit summary.
3. test_get_report_patient_not_found — Returns 404 for invalid patient ID.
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
from backend.app.models.enums import UserRole, RiskLevel

# Isolated Test DB Setup
report_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

ReportTestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=report_test_engine)


@pytest.fixture
def setup_report_data():
    """Reset DB and seed a full patient record across all modules."""
    Base.metadata.drop_all(bind=report_test_engine)
    Base.metadata.create_all(bind=report_test_engine)

    def override_get_db():
        db = ReportTestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    db = ReportTestSessionLocal()

    # 1. Seed Doctor
    user = User(
        role=UserRole.DOCTOR,
        name="Dr. Sarah Jenkins",
        username="doc_report_test",
        hashed_password="hashed_pass",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    doctor = Doctor(
        id=1,
        user_id=user.id,
        name="Dr. Sarah Jenkins",
        specialization="Internal Medicine",
        license_id="DOC-7777",
    )
    db.add(doctor)
    db.commit()

    # 2. Register Patient
    p_res = test_client.post("/patients/register", json={"name": "Report Patient", "age": 42, "gender": "female", "contact": "9876543210"})
    assert p_res.status_code == 201
    patient_id = p_res.json()["id"]

    # 3. Add Vitals
    test_client.post(
        "/vitals/",
        json={
            "patient_id": patient_id,
            "temperature": 38.2,
            "pulse": 95,
            "spo2": 96,
            "bp_systolic": 125,
            "bp_diastolic": 82,
        },
    )

    # 4. Add Symptoms
    test_client.post(
        "/symptoms/",
        json={
            "patient_id": patient_id,
            "symptom_text": "Severe fever and dry cough",
            "duration_days": 3,
            "language": "en",
        },
    )

    # 5. Run Triage Assessment
    test_client.post("/triage/assess", json={"patient_id": patient_id})

    # 6. Prescribe & Authorize Medication
    cat_res = test_client.get("/medications/")
    med_id = cat_res.json()[0]["id"]
    p_res = test_client.post(
        "/medications/prescribe",
        json={
            "patient_id": patient_id,
            "doctor_id": 1,
            "medicine_id": med_id,
            "dose": "500mg twice daily",
            "duration": "5 days",
            "quantity": 10,
        },
    )
    presc_id = p_res.json()["id"]
    test_client.patch(f"/medications/prescribe/{presc_id}/authorize", json={"doctor_id": 1})

    db.close()

    yield {"client": test_client, "patient_id": patient_id}

    app.dependency_overrides.clear()


def test_get_patient_report_json(setup_report_data):
    """
    GET /reports/{patient_id} should return aggregated JSON containing profile,
    vitals, symptoms, triage, AI summary, and prescriptions.
    """
    client = setup_report_data["client"]
    pid = setup_report_data["patient_id"]

    response = client.get(f"/reports/{pid}")
    assert response.status_code == 200

    data = response.json()
    assert data["patient_id"] == pid
    assert data["name"] == "Report Patient"
    assert data["age"] == 42
    assert data["latest_vitals"] is not None
    assert data["latest_vitals"]["temperature"] == 38.2
    assert len(data["symptoms"]) >= 1
    assert data["triage"] is not None
    assert "risk_level" in data["triage"]
    assert len(data["prescriptions"]) >= 1
    assert data["prescriptions"][0]["status"] == "authorized"


def test_get_patient_pdf_report(setup_report_data):
    """
    GET /reports/{patient_id}/pdf should generate a valid PDF document (%PDF-).
    """
    client = setup_report_data["client"]
    pid = setup_report_data["patient_id"]

    response = client.get(f"/reports/{pid}/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment; filename=" in response.headers["content-disposition"]

    pdf_bytes = response.content
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF-")


def test_get_report_patient_not_found(setup_report_data):
    """
    GET /reports/99999 should return HTTP 404.
    """
    client = setup_report_data["client"]
    response = client.get("/reports/99999")
    assert response.status_code == 404
