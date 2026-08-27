"""
PRAVIX Notification & Emergency Alert Service

Handles emergency alert creation, doctor notifications, active alert queries,
and alert acknowledgments.
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.models.system import EmergencyAlert, Notification
from backend.app.models.clinical import Doctor
from backend.app.models.enums import AlertStatus, NotificationType


def create_emergency_alert(
    db: Session,
    patient_id: int,
    triage_id: int,
    reason: str = "Critical Triage Classification (RED)",
) -> EmergencyAlert:
    """
    Create an active emergency alert and notify all doctors.
    """
    # 1. Create EmergencyAlert row
    alert = EmergencyAlert(
        patient_id=patient_id,
        triage_id=triage_id,
        status=AlertStatus.ACTIVE,
        created_at=datetime.utcnow(),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    # 2. Generate Notification rows for doctors
    doctors = db.query(Doctor).all()
    notifications = []
    for doc in doctors:
        if doc.user_id:
            notif = Notification(
                recipient_id=doc.user_id,
                message=f"🚨 EMERGENCY ALERT: Patient #{patient_id} flagged RED. Reason: {reason}",
                type=NotificationType.EMERGENCY,
                read=False,
                created_at=datetime.utcnow(),
            )
            notifications.append(notif)

    if notifications:
        db.add_all(notifications)
        db.commit()

    return alert


def get_active_emergency_alerts(db: Session) -> List[EmergencyAlert]:
    """
    Get all active emergency alerts sorted by created_at desc.
    """
    return (
        db.query(EmergencyAlert)
        .filter(EmergencyAlert.status == AlertStatus.ACTIVE)
        .order_by(EmergencyAlert.created_at.desc())
        .all()
    )


def acknowledge_emergency_alert(db: Session, alert_id: int) -> EmergencyAlert:
    """
    Move emergency alert status from ACTIVE -> ACKNOWLEDGED.
    """
    alert = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not alert:
        raise ValueError(f"Emergency Alert with ID {alert_id} not found.")

    alert.status = AlertStatus.ACKNOWLEDGED
    db.commit()
    db.refresh(alert)

    return alert
