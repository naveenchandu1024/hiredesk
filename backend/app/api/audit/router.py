"""Audit Log API — immutable record of all actions (SP4, AG9)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.database import get_db
from db.Models import AuditLog
from typing import Optional

router = APIRouter(tags=["audit"])


@router.get("/log")
async def get_audit_log(
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    actor: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if target_type:
        query = query.filter(AuditLog.target_type == target_type)
    if target_id:
        query = query.filter(AuditLog.target_id == target_id)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    if action:
        query = query.filter(AuditLog.action == action)

    entries = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()

    return {
        "total": len(entries),
        "entries": [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "actor": e.actor,
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "old_value": e.old_value,
                "new_value": e.new_value,
                "metadata": e.metadata_,
            }
            for e in entries
        ],
    }


@router.get("/trail/{target_type}/{target_id}")
async def get_target_trail(
    target_type: str,
    target_id: str,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    entries = (
        db.query(AuditLog)
        .filter(AuditLog.target_type == target_type, AuditLog.target_id == target_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return {
        "target_type": target_type,
        "target_id": target_id,
        "total": len(entries),
        "entries": [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "actor": e.actor,
                "action": e.action,
                "old_value": e.old_value,
                "new_value": e.new_value,
            }
            for e in entries
        ],
    }


@router.get("/actor/{actor_id}")
async def get_actor_history(
    actor_id: str,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    entries = (
        db.query(AuditLog)
        .filter(AuditLog.actor == actor_id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    return {
        "actor": actor_id,
        "total": len(entries),
        "entries": [
            {
                "id": e.id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                "action": e.action,
                "target_type": e.target_type,
                "target_id": e.target_id,
            }
            for e in entries
        ],
    }
