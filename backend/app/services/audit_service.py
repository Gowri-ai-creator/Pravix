"""
PRAVIX Audit Logging Service

Records all significant system, patient, and doctor actions into the audit_logs table
for compliance, safety, and traceability.
"""

from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.models.system import AuditLog


def log_audit(
    db: Session,
    action: str,
    target_table: Optional[str] = None,
    target_id: Optional[int] = None,
    user_id: Optional[int] = None,
) -> AuditLog:
    """
    Log an audit entry into the database.
    """
    log_entry = AuditLog(
        user_id=user_id,
        action=action,
        target_table=target_table,
        target_id=target_id,
        timestamp=datetime.utcnow(),
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry
