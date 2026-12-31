"""Immutable audit log — records every action for full transparency (SP4, AG9).

The AuditLog table is append-only. No update or delete operations are permitted.
Every state change, approval, agent action, and override is recorded with:
who requested, what changed, who approved, and when.
"""
import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def log_audit(
    db: Session,
    actor: str,
    action: str,
    target_type: str,
    target_id: str,
    old_value: Optional[dict] = None,
    new_value: Optional[dict] = None,
    ip_address: Optional[str] = None,
    metadata: Optional[dict] = None,
):
    """Append an immutable audit entry. This is the ONLY write operation on AuditLog."""
    from db.Models import AuditLog
    entry = AuditLog(
        timestamp=datetime.now(timezone.utc),
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=target_id,
        old_value=old_value,
        new_value=new_value,
        ip_address=ip_address,
        metadata=metadata,
    )
    db.add(entry)
    db.commit()
    logger.info(
        "AUDIT: actor=%s action=%s target=%s/%s",
        actor, action, target_type, target_id,
    )
    return entry.id


def get_audit_trail(db: Session, target_type: str, target_id: str, limit: int = 50) -> list:
    """Retrieve audit trail for a specific target."""
    from db.Models import AuditLog
    entries = (
        db.query(AuditLog)
        .filter(AuditLog.target_type == target_type, AuditLog.target_id == target_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": e.id,
            "timestamp": e.timestamp.isoformat(),
            "actor": e.actor,
            "action": e.action,
            "target_type": e.target_type,
            "target_id": e.target_id,
            "old_value": e.old_value,
            "new_value": e.new_value,
            "metadata": e.metadata,
        }
        for e in entries
    ]


def get_actor_history(db: Session, actor: str, limit: int = 50) -> list:
    """Retrieve all actions by a specific actor."""
    from db.Models import AuditLog
    entries = (
        db.query(AuditLog)
        .filter(AuditLog.actor == actor)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": e.id,
            "timestamp": e.timestamp.isoformat(),
            "action": e.action,
            "target_type": e.target_type,
            "target_id": e.target_id,
        }
        for e in entries
    ]
