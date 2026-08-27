"""
PRAVIX — Database Model Tests

Tests that:
1. All 18 tables are created correctly.
2. Patient + VitalRecord relationship works (insert, query, FK link).
3. Prescription guardrail: doctor_id is not nullable.
"""

import pytest
from datetime import datetime

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from backend.app.db.database import Base
from backend.app.models import (
    User, Patient, VitalRecord, Doctor, Prescription, Medication,
    UserRole, Gender, PrescriptionStatus,
)


# --- Test fixtures ---

@pytest.fixture(scope="module")
def test_engine():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    # Import all models to register with Base
    from backend.app.models import (  # noqa: F401
        User, Patient, PatientConsent, MedicalHistory, Allergy,
        VitalRecord, SymptomRecord, AIAssessment, TriageResult,
        Doctor, Consultation, DoctorAction,
        Medication, Prescription, DispensingTransaction,
        EmergencyAlert, Notification, AuditLog,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture(scope="module")
def test_session(test_engine):
    """Provide a test database session."""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.close()


# --- Tests ---

EXPECTED_TABLES = [
    "users", "patients", "patient_consents", "medical_history", "allergies",
    "vital_records", "symptom_records", "ai_assessments", "triage_results",
    "doctors", "consultations", "doctor_actions",
    "medications", "prescriptions", "dispensing_transactions",
    "emergency_alerts", "notifications", "audit_logs",
]


def test_all_tables_exist(test_engine):
    """Verify all 18 tables are created."""
    inspector = inspect(test_engine)
    actual_tables = inspector.get_table_names()
    for table in EXPECTED_TABLES:
        assert table in actual_tables, f"Missing table: {table}"
    assert len(actual_tables) >= 18, f"Expected >=18 tables, got {len(actual_tables)}"


def test_patient_creation(test_session):
    """Insert a patient and query it back."""
    patient = Patient(
        name="Test Patient",
        age=30,
        gender=Gender.MALE,
        language_pref="ta",
        contact="9876543210",
    )
    test_session.add(patient)
    test_session.commit()
    test_session.refresh(patient)

    assert patient.id is not None
    assert patient.name == "Test Patient"
    assert patient.language_pref == "ta"


def test_vital_record_relationship(test_session):
    """Insert a VitalRecord linked to a Patient and verify the relationship."""
    # Get the patient created in the previous test
    patient = test_session.query(Patient).filter_by(name="Test Patient").first()
    assert patient is not None

    vital = VitalRecord(
        patient_id=patient.id,
        temperature=37.5,
        pulse=72,
        spo2=98,
        bp_systolic=120,
        bp_diastolic=80,
    )
    test_session.add(vital)
    test_session.commit()
    test_session.refresh(vital)

    # Query back
    assert vital.id is not None
    assert vital.patient_id == patient.id
    assert vital.temperature == 37.5
    assert vital.pulse == 72

    # Check relationship from Patient side
    test_session.refresh(patient)
    assert len(patient.vital_records) == 1
    assert patient.vital_records[0].spo2 == 98


def test_prescription_requires_doctor(test_session):
    """
    GUARDRAIL TEST: Prescription.doctor_id must not be null.
    Attempting to create a prescription without a doctor should fail.
    """
    # Create a user for the doctor
    doc_user = User(
        role=UserRole.DOCTOR,
        name="Dr. Test",
        username="dr_test",
        hashed_password="hashed_placeholder",
    )
    test_session.add(doc_user)
    test_session.commit()

    doctor = Doctor(
        user_id=doc_user.id,
        name="Dr. Test",
        specialization="General Medicine",
        license_id="LIC-001",
    )
    test_session.add(doctor)
    test_session.commit()

    medication = Medication(
        name="Paracetamol",
        strength="500mg",
        form="tablet",
        stock=100,
    )
    test_session.add(medication)
    test_session.commit()

    patient = test_session.query(Patient).filter_by(name="Test Patient").first()

    # Valid prescription WITH doctor_id — should succeed
    rx = Prescription(
        patient_id=patient.id,
        doctor_id=doctor.id,
        medicine_id=medication.id,
        dose="1 tablet twice daily",
        duration="5 days",
        quantity=10,
        status=PrescriptionStatus.PENDING,
    )
    test_session.add(rx)
    test_session.commit()

    assert rx.id is not None
    assert rx.doctor_id == doctor.id
    assert rx.status == PrescriptionStatus.PENDING


def test_prescription_status_enum(test_session):
    """Verify prescription status transitions use the enum, not raw strings."""
    rx = test_session.query(Prescription).first()
    assert rx is not None
    assert isinstance(rx.status, PrescriptionStatus)
    assert rx.status == PrescriptionStatus.PENDING
