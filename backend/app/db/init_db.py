"""
PRAVIX Database Initialization

Creates all tables defined by SQLAlchemy models and seeds initial demo users (Doctor, Admin).
"""

from sqlalchemy.orm import Session
from backend.app.db.database import engine, Base, SessionLocal

# Import all models to register them with Base.metadata
from backend.app.models import (  # noqa: F401
    User,
    Patient, PatientConsent, MedicalHistory, Allergy,
    VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction,
    Medication, Prescription, DispensingTransaction,
    EmergencyAlert, Notification, AuditLog,
)
from backend.app.models.enums import UserRole
from backend.app.core.security import get_password_hash


def init_database():
    """
    Create all database tables and seed initial demo accounts if not present.
    Call this on application startup or via CLI.
    """
    Base.metadata.create_all(bind=engine)
    print("[PRAVIX] Database tables created/verified successfully.")

    # Seed demo users
    db: Session = SessionLocal()
    try:
        # 1. Demo Doctor User
        doc_user = db.query(User).filter(User.username == "doctor1").first()
        if not doc_user:
            doc_user = User(
                role=UserRole.DOCTOR,
                name="Dr. Sarah Jenkins",
                username="doctor1",
                email="doctor1@pravix.health",
                hashed_password=get_password_hash("doctor123"),
            )
            db.add(doc_user)
            db.commit()
            db.refresh(doc_user)
            print("[PRAVIX] Seeded demo doctor user: doctor1 / doctor123")

        # 2. Doctor profile link
        doc_profile = db.query(Doctor).filter(Doctor.user_id == doc_user.id).first()
        if not doc_profile:
            doc_profile = Doctor(
                user_id=doc_user.id,
                name="Dr. Sarah Jenkins",
                specialization="General Practice & Triage",
                license_id="DOC-1001",
            )
            db.add(doc_profile)
            db.commit()
            print("[PRAVIX] Seeded doctor profile for Dr. Sarah Jenkins")

        # 3. Demo Admin User
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                role=UserRole.ADMIN,
                name="System Admin",
                username="admin",
                email="admin@pravix.health",
                hashed_password=get_password_hash("admin123"),
            )
            db.add(admin_user)
            db.commit()
            print("[PRAVIX] Seeded demo admin user: admin / admin123")

    except Exception as e:
        print(f"[PRAVIX] Seed check note: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
