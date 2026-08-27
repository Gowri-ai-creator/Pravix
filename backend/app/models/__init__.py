# PRAVIX Models Package
# Import all models so they are registered with Base.metadata

from backend.app.models.enums import (
    UserRole, Gender, RiskLevel, ConsultationStatus,
    PrescriptionStatus, ConsentType, AlertStatus, NotificationType,
)
from backend.app.models.user import User
from backend.app.models.patient import Patient, PatientConsent, MedicalHistory, Allergy
from backend.app.models.clinical import (
    VitalRecord, SymptomRecord, AIAssessment, TriageResult,
    Doctor, Consultation, DoctorAction,
)
from backend.app.models.medication import Medication, Prescription, DispensingTransaction
from backend.app.models.system import EmergencyAlert, Notification, AuditLog

__all__ = [
    # Enums
    "UserRole", "Gender", "RiskLevel", "ConsultationStatus",
    "PrescriptionStatus", "ConsentType", "AlertStatus", "NotificationType",
    # Models
    "User",
    "Patient", "PatientConsent", "MedicalHistory", "Allergy",
    "VitalRecord", "SymptomRecord", "AIAssessment", "TriageResult",
    "Doctor", "Consultation", "DoctorAction",
    "Medication", "Prescription", "DispensingTransaction",
    "EmergencyAlert", "Notification", "AuditLog",
]
