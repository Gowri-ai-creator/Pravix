"""
PRAVIX Test Suite — End-to-End Multi-Endpoint Integration Test

Chains all core API endpoints together in a single realistic workflow execution:
1. Register Patient
2. Record Consent
3. Submit Vitals
4. Submit Symptoms (NLP extraction)
5. Run Deterministic Triage
6. Create & Start Telemedicine Session
7. Record Doctor Action
8. Prescribe Medication (Status: PENDING)
9. Doctor Authorizes Prescription (Status: AUTHORIZED)
10. Dispense Medication (Status: DISPENSED)
11. Close Telemedicine Session (Decision: MEDICATION)
12. Fetch Aggregated JSON Medical Record Report
13. Generate & Download PDF Medical Visit Report
14. Verify Audit Logs DB Traceability
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.models.user import User
from backend.app.models.clinical import Doctor
from backend.app.models.enums import UserRole

client = TestClient(app)


def test_full_patient_to_doctor_e2e_flow(db_session):
    """
    Executes a complete end-to-end integration flow chaining 13+ endpoints in sequence.
    """
    # Seed Doctor #1 if needed
    doc = db_session.query(Doctor).filter(Doctor.id == 1).first()
    if not doc:
        user = User(
            id=1,
            role=UserRole.DOCTOR,
            name="Dr. E2E Staff",
            username="doc_e2e_integration",
            hashed_password="hashed_pass"
        )
        db_session.add(user)
        db_session.commit()
        doctor = Doctor(
            id=1,
            user_id=user.id,
            name="Dr. E2E Staff",
            specialization="General Medicine",
            license_id="LIC-E2E-001"
        )
        db_session.add(doctor)
        db_session.commit()

    # 1. Patient Registration
    reg_payload = {
        "name": "Integration Test Patient",
        "age": 38,
        "gender": "female",
        "phone": "555-0999"
    }
    reg_res = client.post("/patients/register", json=reg_payload)
    assert reg_res.status_code == 201, reg_res.text
    patient_id = reg_res.json()["id"]

    # 2. Record Consent
    consent_res = client.post(f"/patients/{patient_id}/consent", json={
        "patient_id": patient_id,
        "consent_type": "DATA_COLLECTION",
        "granted": True
    })
    assert consent_res.status_code in [200, 201], consent_res.text

    # 3. Submit Vitals
    vitals_payload = {
        "patient_id": patient_id,
        "temperature": 37.1,
        "pulse": 76,
        "spo2": 98,
        "bp_systolic": 120,
        "bp_diastolic": 80
    }
    vitals_res = client.post("/vitals/", json=vitals_payload)
    assert vitals_res.status_code == 201, vitals_res.text

    # 4. Submit Symptoms
    symptoms_payload = {
        "patient_id": patient_id,
        "symptom_text": "Mild fever and sore throat for 2 days",
        "duration_days": 2,
        "language": "en"
    }
    symptoms_res = client.post("/symptoms/", json=symptoms_payload)
    assert symptoms_res.status_code == 201, symptoms_res.text

    # 5. Assess Triage
    triage_res = client.post("/triage/assess", json={"patient_id": patient_id})
    assert triage_res.status_code in [200, 201], triage_res.text
    assert triage_res.json()["risk_level"] in ["GREEN", "YELLOW", "RED"]

    # 6. Create Telemedicine Session
    session_res = client.post("/telemedicine/session", json={
        "patient_id": patient_id,
        "doctor_id": 1,
        "notes": "E2E Integration Test Session"
    })
    assert session_res.status_code == 201, session_res.text
    session_id = session_res.json()["id"]

    # 7. Start Telemedicine Session
    start_res = client.patch(f"/telemedicine/session/{session_id}/start")
    assert start_res.status_code == 200, start_res.text
    assert start_res.json()["status"] == "in_progress"

    # 8. Record Doctor Action
    action_res = client.post(f"/doctors/case/{patient_id}/action", json={
        "action_type": "EXAMINE",
        "notes": "Doctor examined patient during integration test"
    })
    assert action_res.status_code in [200, 201], action_res.text

    # Seed medication catalog first
    client.get("/medications/")

    # 9. Prescribe Medication
    prescribe_res = client.post("/medications/prescribe", json={
        "patient_id": patient_id,
        "doctor_id": 1,
        "medicine_id": 1,
        "dose": "500mg every 8 hours",
        "duration": "3 days",
        "quantity": 9
    })
    assert prescribe_res.status_code == 201, prescribe_res.text
    rx_id = prescribe_res.json()["id"]
    assert prescribe_res.json()["status"] == "pending"

    # 10. Authorize Medication
    auth_res = client.patch(f"/medications/prescribe/{rx_id}/authorize", json={"doctor_id": 1})
    assert auth_res.status_code == 200, auth_res.text
    assert auth_res.json()["status"] == "authorized"

    # 11. Dispense Medication
    dispense_res = client.patch(f"/medications/prescribe/{rx_id}/dispense")
    assert dispense_res.status_code == 200, dispense_res.text
    assert dispense_res.json()["status"] == "dispensed"

    # 12. Close Telemedicine Session
    close_res = client.patch(f"/telemedicine/session/{session_id}/close", json={
        "doctor_decision": "MEDICATION",
        "notes": "Completed consultation with prescribed medication"
    })
    assert close_res.status_code == 200, close_res.text
    assert close_res.json()["status"] == "closed"

    # 13. Fetch Aggregated JSON Report
    json_report_res = client.get(f"/reports/{patient_id}")
    assert json_report_res.status_code == 200, json_report_res.text
    report_data = json_report_res.json()
    assert report_data["patient_id"] == patient_id
    assert len(report_data["vitals_history"]) >= 1
    assert len(report_data["symptoms"]) >= 1
    assert len(report_data["prescriptions"]) >= 1

    # 14. Generate & Download PDF Report
    pdf_report_res = client.get(f"/reports/{patient_id}/pdf")
    assert pdf_report_res.status_code == 200
    assert pdf_report_res.headers["content-type"] == "application/pdf"
    assert pdf_report_res.content.startswith(b"%PDF-")

    # 15. Verify Audit Logs DB Traceability
    from backend.app.models.system import AuditLog
    logs = db_session.query(AuditLog).all()
    actions = [log.action for log in logs]

    assert "PATIENT_REGISTERED" in actions
    assert "PATIENT_CONSENT_RECORDED" in actions
    assert "VITALS_RECORDED" in actions
    assert "SYMPTOMS_RECORDED" in actions
    assert "TELEMEDICINE_SESSION_CREATED" in actions
    assert "MEDICATION_PRESCRIBED" in actions
    assert "MEDICATION_AUTHORIZED" in actions
    assert "MEDICATION_DISPENSED" in actions
    assert "GENERATED_REPORT_PDF" in actions
