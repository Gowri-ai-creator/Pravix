"""
PRAVIX — System Models

Emergency alerts, notifications, and audit logs.
These support operational and compliance requirements.
"""

from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Boolean, Text, DateTime, ForeignKey,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from backend.app.db.database import Base
from backend.app.models.enums import AlertStatus, NotificationType


class EmergencyAlert(Base):
    __tablename__ = "emergency_alerts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    triage_id = Column(Integer, ForeignKey("triage_results.id"), nullable=False)
    status = Column(SAEnum(AlertStatus), default=AlertStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    patient = relationship("Patient", back_populates="emergency_alerts")
    triage = relationship("TriageResult", back_populates="emergency_alerts")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    recipient_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(SAEnum(NotificationType), default=NotificationType.SYSTEM, nullable=False)
    read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    recipient = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # nullable for system actions
    action = Column(String(255), nullable=False)
    target_table = Column(String(100), nullable=True)
    target_id = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # --- Relationships ---
    user = relationship("User", back_populates="audit_logs")
