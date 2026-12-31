"""SLA Configuration & Monitoring — priority-based resolution targets."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from db.database import get_db
from db.Models import SLAConfig, Ticket, Notification
from pydantic import BaseModel, Field
from datetime import datetime, timedelta

router = APIRouter(tags=["sla"])


class SLAConfigUpdate(BaseModel):
    priority: str = Field(..., min_length=1, max_length=20)
    target_hours: int = Field(..., ge=1)
    warning_hours: int = Field(..., ge=1)


DEFAULT_SLA = {
    "urgent": {"target_hours": 4, "warning_hours": 2},
    "high": {"target_hours": 8, "warning_hours": 6},
    "medium": {"target_hours": 24, "warning_hours": 18},
    "low": {"target_hours": 72, "warning_hours": 48},
}


@router.get("/config")
async def get_sla_config(db: Session = Depends(get_db)):
    configs = db.query(SLAConfig).filter(SLAConfig.is_active == True).all()
    if not configs:
        return {"sla_configs": DEFAULT_SLA, "source": "default"}
    return {
        "sla_configs": {
            c.priority: {"target_hours": c.target_hours, "warning_hours": c.warning_hours}
            for c in configs
        },
        "source": "database",
    }


@router.put("/config")
async def update_sla_config(config: SLAConfigUpdate, db: Session = Depends(get_db)):
    existing = db.query(SLAConfig).filter(SLAConfig.priority == config.priority).first()
    if existing:
        existing.target_hours = config.target_hours
        existing.warning_hours = config.warning_hours
    else:
        existing = SLAConfig(
            priority=config.priority,
            target_hours=config.target_hours,
            warning_hours=config.warning_hours,
        )
        db.add(existing)
    db.commit()
    return {"message": f"SLA config updated for priority '{config.priority}'"}


@router.get("/breaches")
async def get_sla_breaches(db: Session = Depends(get_db)):
    now = datetime.utcnow()
    configs = db.query(SLAConfig).filter(SLAConfig.is_active == True).all()
    sla_map = {c.priority: c for c in configs}

    open_tickets = db.query(Ticket).filter(
        Ticket.status.notin_(["CLOSED", "RESOLVED"])
    ).all()

    breached = []
    warning = []

    for t in open_tickets:
        sla = sla_map.get(t.priority)
        target_hours = sla.target_hours if sla else DEFAULT_SLA.get(t.priority, {}).get("target_hours", 24)
        warning_hours = sla.warning_hours if sla else DEFAULT_SLA.get(t.priority, {}).get("warning_hours", 18)

        if not t.created_at:
            continue
        elapsed = (now - t.created_at).total_seconds() / 3600

        ticket_info = {
            "id": t.id,
            "title": t.title,
            "priority": t.priority,
            "status": t.status,
            "owner": t.owner,
            "created_at": t.created_at.isoformat(),
            "elapsed_hours": round(elapsed, 1),
            "target_hours": target_hours,
        }

        if elapsed > target_hours:
            ticket_info["breach_type"] = "target_exceeded"
            breached.append(ticket_info)
        elif elapsed > warning_hours:
            ticket_info["breach_type"] = "warning"
            warning.append(ticket_info)

    return {
        "breached": breached,
        "breached_count": len(breached),
        "warning": warning,
        "warning_count": len(warning),
    }


@router.post("/check-warnings")
async def check_and_send_warnings(db: Session = Depends(get_db)):
    result = await get_sla_breaches(db=db)
    warnings_sent = 0

    for ticket_info in result["warning"] + result["breached"]:
        notif = Notification(
            user_id=ticket_info["owner"],
            title=f"SLA Warning: {ticket_info['id']}",
            message=f"Ticket '{ticket_info['title']}' is {'breaching' if ticket_info['breach_type'] == 'target_exceeded' else 'approaching'} its SLA target ({ticket_info['target_hours']}h). Elapsed: {ticket_info['elapsed_hours']}h.",
            type="sla_warning",
            related_ticket_id=ticket_info["id"],
        )
        db.add(notif)
        warnings_sent += 1

    db.commit()
    return {"warnings_sent": warnings_sent}
