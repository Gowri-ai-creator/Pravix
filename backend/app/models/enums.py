"""
PRAVIX — Shared Enums for Database Models

All enum types used across the database schema.
Using Python's enum.Enum + SQLAlchemy's Enum column type.
"""

import enum


class UserRole(str, enum.Enum):
    """Roles for access control."""
    PATIENT = "patient"
    DOCTOR = "doctor"
    ADMIN = "admin"


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class RiskLevel(str, enum.Enum):
    """Triage classification levels."""
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    RED = "RED"


class ConsultationStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


class PrescriptionStatus(str, enum.Enum):
    """
    Prescription lifecycle.
    GUARDRAIL: 'authorized' requires a doctor action — never set automatically by AI.
    """
    PENDING = "pending"
    AUTHORIZED = "authorized"
    DISPENSED = "dispensed"


class ConsentType(str, enum.Enum):
    DATA_COLLECTION = "data_collection"
    VOICE_PROCESSING = "voice_processing"
    TELEMEDICINE = "telemedicine"
    RECORD_STORAGE = "record_storage"


class AlertStatus(str, enum.Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class NotificationType(str, enum.Enum):
    EMERGENCY = "emergency"
    CONSULTATION = "consultation"
    MEDICATION = "medication"
    SYSTEM = "system"
