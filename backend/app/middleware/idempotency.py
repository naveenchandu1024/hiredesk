"""Idempotency middleware — ensures repeated/retried actions never execute twice (RO2)."""
import logging
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def check_idempotency(db: Session, key: str) -> Optional[dict]:
    """Check if an idempotency key has been used. Returns stored result or None."""
    from db.Models import IdempotencyKey
    existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    if existing and existing.result is not None:
        logger.info("Idempotency hit: key=%s action=%s", key, existing.action)
        return existing.result
    return None


def record_idempotency(db: Session, key: str, action: str, performed_by: str, result: dict):
    """Record an idempotency key after successful action execution."""
    from db.Models import IdempotencyKey
    existing = db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first()
    if existing:
        existing.result = result
        existing.performed_by = performed_by
        existing.performed_at = datetime.now(timezone.utc)
    else:
        entry = IdempotencyKey(
            key=key,
            action=action,
            performed_by=performed_by,
            performed_at=datetime.now(timezone.utc),
            result=result,
        )
        db.add(entry)
    db.commit()
    logger.info("Idempotency recorded: key=%s action=%s by=%s", key, action, performed_by)


def require_idempotency_key(idempotency_key: Optional[str], db: Session, action: str):
    """FastAPI dependency: validates idempotency key on write endpoints.
    Returns the cached result if the key was already used, None otherwise."""
    if not idempotency_key:
        return None
    cached = check_idempotency(db, idempotency_key)
    if cached:
        return cached
    return None
