"""
PRAVIX — Emergency Alert Flow (Red Path) Tests

Tests for:
1. test_red_triage_triggers_emergency_alert — Verifies RED triage assessment automatically creates EmergencyAlert & Notification rows.
2. test_get_active_emergency_alerts — Verifies GET /doctors/emergency-alerts returns active RED emergency alerts.
3. test_acknowledge_emergency_alert — Verifies PATCH /doctors/emergency-alerts/{id}/acknowledge moves alert status to ACKNOWLEDGED.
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
    Doctor, Consultation, DoctorAction, Medication, Prescription,
    EmergencyAlert, Notification,
)
from backend.app.models.enums import UserRole, AlertStatus

# Isolated Test DB Setup
emerg_test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

EmergTestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=emerg_test_engine)


@pytest.fixture
def setup_emerg_data():
    """Reset DB and seed a test doctor."""
    Base.metadata.drop_all(bind=emerg_test_engine)
    Base.metadata.create_all(bind=emerg_test_engine)

    def override_get_db():
        db = EmergTestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)

    db = EmergTestSessionLocal()

    # Seed Doctor & User
    user = User(
        role=UserRole.DOCTOR,
        name="Dr. Emergency Staff",
        username="doc_emerg",
        hashed_password="hashed_pass",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id

    doctor = Doctor(
        id=1,
        user_id=user_id,
        name="Dr. Emergency Staff",
        specialization="Emergency Medicine",
        license_id="DOC-911",
    )
    db.add(doctor)
    db.commit()
    db.close()

    yield {"client": test_client, "doctor_id": 1, "user_id": user_id}

    app.dependency_overrides.clear()


def test_red_triage_triggers_emergency_alert(setup_emerg_data):
    """
    Critical Red Path Test:
    When triage evaluates a patient as RED (e.g. SpO2 = 88%), it MUST automatically
    create an active EmergencyAlert and Notification records.
    """
    client = setup_emerg_data["client"]

    # 1. Register Patient
    p_res = client.post("/patients/register", json={"name": "Critical Patient", "age": 60, "gender": "male", "contact": "999"})
    assert p_res.status_code == 201
    pid = p_res.json()["id"]

    # 2. Record Critical Vitals (SpO2 = 88% < 90% -> RED)
    client.post(
        "/vitals/",
        json={
            "patient_id": pid,
            "temperature": 37.0,
            "pulse": 115,
            "spo2": 88,  # Critical Hypoxia
            "bp_systolic": 140,
            "bp_diastolic": 90,
        },
    )

    # 3. Trigger Triage Assessment
    t_res = client.post("/triage/assess", json={"patient_id": pid})
    assert t_res.status_code == 201
    t_data = t_res.json()
    assert t_data["risk_level"] == "RED"

    # 4. Verify Active Emergency Alert was created via GET /doctors/emergency-alerts
    alerts_res = client.get("/doctors/emergency-alerts")
    assert alerts_res.status_code == 200
    alerts = alerts_res.json()
    assert len(alerts) >= 1

    alert = alerts[0]
    assert alert["patient_id"] == pid
    assert alert["risk_level"] == "RED"
    assert "Hypoxia" in alert["reason"] or "SpO2" in alert["reason"] or "RED" in alert["reason"]
    assert alert["status"] == "active"

    # 5. Verify Notification row was created in DB
    db = EmergTestSessionLocal()
    notifs = db.query(Notification).filter(Notification.recipient_id == setup_emerg_data["user_id"]).all()
    assert len(notifs) >= 1
    assert "EMERGENCY ALERT" in notifs[0].message
    db.close()


def test_acknowledge_emergency_alert(setup_emerg_data):
    """
    Doctor acknowledges emergency alert via PATCH /doctors/emergency-alerts/{id}/acknowledge.
    Status changes from ACTIVE -> ACKNOWLEDGED and disappears from active alerts list.
    """
    client = setup_emerg_data["client"]

    # 1. Setup Red Patient
    p_res = client.post("/patients/register", json={"name": "Emergency Patient 2", "age": 55})
    pid = p_res.json()["id"]

    client.post("/vitals/", json={"patient_id": pid, "temperature": 40.5, "pulse": 130, "spo2": 89})
    client.post("/triage/assess", json={"patient_id": pid})

    # 2. Get active alerts
    alerts = client.get("/doctors/emergency-alerts").json()
    assert len(alerts) >= 1
    alert_id = alerts[0]["id"]

    # 3. Acknowledge alert
    ack_res = client.patch(f"/doctors/emergency-alerts/{alert_id}/acknowledge")
    assert ack_res.status_code == 200
    assert ack_res.json()["new_status"] == "acknowledged"

    # 4. Verify alert no longer appears in active list
    updated_alerts = client.get("/doctors/emergency-alerts").json()
    active_ids = [a["id"] for a in updated_alerts]
    assert alert_id not in active_ids
