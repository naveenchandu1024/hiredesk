from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from db.database import get_db, Base, engine
from db import Models as models
from pydantic import BaseModel, Field
from typing import Optional, List
import uuid, os, re
from datetime import datetime, timedelta

router = APIRouter(tags=["tickets"])

# Pydantic models
class TicketCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    category: str = Field(..., min_length=1, max_length=50)
    priority: str = Field("medium", min_length=1, max_length=20)
    employee_id: str = Field(..., min_length=1, max_length=50)

class TicketUpdate(BaseModel):
    status: Optional[str] = Field(None, max_length=50)
    priority: Optional[str] = Field(None, max_length=20)
    assigned_to: Optional[str] = Field(None, max_length=50)
    comments: Optional[str] = Field(None, max_length=500)

class TicketResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    category: str
    priority: str
    status: str
    owner: str
    created_at: datetime
    updated_at: Optional[datetime]
    assigned_to: Optional[str]
    due_date: Optional[datetime]
    history: List[dict] = []

    class Config:
        from_attributes = True


# ── IMPORTANT: Static routes MUST come before /{ticket_id} routes ──────────

@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "tickets-api"}


@router.get("/hr-overview")
async def get_hr_overview(db: Session = Depends(get_db)):
    """Aggregated metrics for the HR dashboard overview strip."""
    from sqlalchemy import func
    now = datetime.utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_open = db.query(models.Ticket).filter(
        models.Ticket.status.notin_(["RESOLVED", "CLOSED"])
    ).count()
    overdue = db.query(models.Ticket).filter(
        models.Ticket.due_date < now,
        models.Ticket.status.notin_(["RESOLVED", "CLOSED"]),
    ).count()
    pending_approval = db.query(models.Ticket).filter(
        models.Ticket.status == "WAITING_APPROVAL"
    ).count()
    resolved_today = db.query(models.Ticket).filter(
        models.Ticket.updated_at >= today,
        models.Ticket.status == "RESOLVED",
    ).count()
    human_takeover = db.query(models.Ticket).filter(
        models.Ticket.status == "HUMAN_TAKEOVER"
    ).count()

    # AI auto-approved count from case events
    auto_approved = db.query(models.CaseEvent).filter(
        models.CaseEvent.event_type == "AGENT_DECISION",
        models.CaseEvent.description.contains("AUTO-APPROVED"),
    ).count()

    # Pending approvals total
    pending_approvals_total = db.query(models.Approval).filter(
        models.Approval.status == "PENDING"
    ).count()

    # By category (open only)
    by_cat = db.query(models.Ticket.category, func.count(models.Ticket.id)).filter(
        models.Ticket.status.notin_(["RESOLVED", "CLOSED"])
    ).group_by(models.Ticket.category).all()

    # Recent resolved (last 7d)
    week_ago = now - timedelta(days=7)
    resolved_week = db.query(models.Ticket).filter(
        models.Ticket.updated_at >= week_ago,
        models.Ticket.status == "RESOLVED",
    ).count()

    return {
        "total_open": total_open,
        "overdue": overdue,
        "pending_approval": pending_approval,
        "resolved_today": resolved_today,
        "resolved_week": resolved_week,
        "human_takeover": human_takeover,
        "auto_approved_total": auto_approved,
        "pending_approvals_total": pending_approvals_total,
        "by_category": {cat: count for cat, count in by_cat},
    }


@router.get("/stats/summary")
async def get_ticket_stats(
    db: Session = Depends(get_db),
    user_role: str = "employee",
    user_id: str = "user"
):
    """Get ticket statistics"""
    query = db.query(models.Ticket)
    if user_role == "employee":
        query = query.filter(models.Ticket.owner == user_id)
    elif user_role == "manager":
        query = query.filter((models.Ticket.assigned_to == user_id) | (models.Ticket.owner == user_id))
    elif user_role == "payroll":
        query = query.filter(models.Ticket.category == "salary")
    tickets = query.all()
    return {
        "total": len(tickets),
        "new": len([t for t in tickets if t.status == "NEW"]),
        "in_progress": len([t for t in tickets if t.status == "IN_PROGRESS"]),
        "closed": len([t for t in tickets if t.status == "CLOSED"]),
        "urgent": len([t for t in tickets if t.priority == "urgent"]),
        "by_category": {
            "salary": len([t for t in tickets if t.category == "salary"]),
            "leave": len([t for t in tickets if t.category == "leave"]),
            "policy": len([t for t in tickets if t.category == "policy"]),
            "access": len([t for t in tickets if t.category == "access"]),
        }
    }


@router.get("/me/leave-balance")
async def get_leave_balance(user_id: str = Query(...), db: Session = Depends(get_db)):
    """Return leave balance for a user."""
    from app.agents.leave_agent import get_leave_balance as _get
    return _get(user_id)


@router.get("/me/notifications")
async def get_my_notifications(
    user_id: str = Query(...),
    unread_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    q = db.query(models.Notification).filter(models.Notification.user_id == user_id)
    if unread_only:
        q = q.filter(models.Notification.is_read == False)
    items = q.order_by(models.Notification.created_at.desc()).limit(30).all()
    return [
        {
            "id": n.id, "title": n.title, "message": n.message,
            "type": n.type, "is_read": n.is_read,
            "related_ticket_id": n.related_ticket_id,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in items
    ]


@router.post("/me/notifications/{notif_id}/read")
async def mark_notification_read(notif_id: int, db: Session = Depends(get_db)):
    n = db.query(models.Notification).filter(models.Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"ok": True}


@router.get("/check-duplicate")
async def check_duplicate(
    title: str = Query(...),
    user_id: str = Query(...),
    db: Session = Depends(get_db),
):
    """Find similar open tickets for the same user to prevent duplicates."""
    words = set(re.sub(r"[^\w\s]", "", title.lower()).split()) - {
        "i", "a", "the", "my", "is", "to", "for", "and", "or", "not", "can", "have"
    }
    if len(words) < 2:
        return {"duplicates": []}

    recent = (
        db.query(models.Ticket)
        .filter(models.Ticket.owner == user_id,
                models.Ticket.status.notin_(["RESOLVED", "CLOSED"]))
        .order_by(models.Ticket.created_at.desc())
        .limit(50)
        .all()
    )
    matches = []
    for t in recent:
        t_words = set(re.sub(r"[^\w\s]", "", t.title.lower()).split())
        overlap = words & t_words
        if len(overlap) >= 2:
            matches.append({
                "id": t.id, "title": t.title, "status": t.status,
                "category": t.category,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "similarity": round(len(overlap) / max(len(words), len(t_words)), 2),
            })
    matches.sort(key=lambda x: -x["similarity"])
    return {"duplicates": matches[:3]}


# ── Collection routes ───────────────────────────────────────────────────────

@router.get("/team")
async def get_team_tickets(
    manager_id: str = Query(...),
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return tickets for all employees reporting to this manager."""
    team_members = db.query(models.User).filter(
        models.User.manager_id == manager_id
    ).all()
    team_ids = {u.username for u in team_members} | {manager_id}

    q = db.query(models.Ticket).filter(models.Ticket.owner.in_(team_ids))
    if status_filter:
        q = q.filter(models.Ticket.status == status_filter.upper())
    if priority:
        q = q.filter(models.Ticket.priority == priority.lower())
    now = datetime.utcnow()
    if overdue_only:
        q = q.filter(models.Ticket.due_date < now, models.Ticket.status.notin_(["RESOLVED", "CLOSED"]))
    if search:
        q = q.filter(
            models.Ticket.title.ilike(f"%{search}%") |
            models.Ticket.description.ilike(f"%{search}%")
        )

    tickets = q.order_by(models.Ticket.created_at.desc()).limit(200).all()
    result = []
    for t in tickets:
        result.append({
            "id": t.id,
            "title": t.title,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "owner": t.owner,
            "assigned_to": t.assigned_to,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "is_overdue": bool(t.due_date and t.due_date < now and t.status not in ("RESOLVED", "CLOSED")),
            "is_multi_dept": bool(t.parent_case_id),
            "parent_case_id": t.parent_case_id,
        })
    return result


@router.get("/team/stats")
async def get_team_stats(manager_id: str = Query(...), db: Session = Depends(get_db)):
    """KPI stats for manager dashboard."""
    team_members = db.query(models.User).filter(models.User.manager_id == manager_id).all()
    team_ids = {u.username for u in team_members} | {manager_id}
    now = datetime.utcnow()
    all_tickets = db.query(models.Ticket).filter(models.Ticket.owner.in_(team_ids)).all()
    open_t = [t for t in all_tickets if t.status not in ("RESOLVED", "CLOSED")]
    return {
        "total": len(all_tickets),
        "open": len(open_t),
        "overdue": sum(1 for t in open_t if t.due_date and t.due_date < now),
        "waiting_approval": sum(1 for t in open_t if t.status == "WAITING_APPROVAL"),
        "resolved": sum(1 for t in all_tickets if t.status in ("RESOLVED", "CLOSED")),
        "contested": sum(1 for t in all_tickets if t.status == "CONTESTED"),
        "team_size": len(team_members),
    }


@router.get("/contested")
async def get_contested_tickets(
    manager_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Tickets where employee contested an agent decision."""
    q = db.query(models.Ticket).filter(models.Ticket.status == "CONTESTED")
    if manager_id:
        team_members = db.query(models.User).filter(models.User.manager_id == manager_id).all()
        team_ids = {u.username for u in team_members} | {manager_id}
        q = q.filter(models.Ticket.owner.in_(team_ids))
    tickets = q.order_by(models.Ticket.updated_at.desc()).limit(50).all()
    result = []
    for t in tickets:
        events = db.query(models.CaseEvent).filter(
            models.CaseEvent.ticket_id == t.id,
            models.CaseEvent.event_type == "CONTESTED"
        ).order_by(models.CaseEvent.occurred_at.desc()).first()
        result.append({
            "id": t.id,
            "title": t.title,
            "owner": t.owner,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "contest_reason": events.description if events else "Agent decision contested",
            "contested_at": events.occurred_at.isoformat() if events and events.occurred_at else None,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })
    return result


@router.get("/workload")
async def get_hr_workload(db: Session = Depends(get_db)):
    """Return per-HR-user workload stats for load-balancing view."""
    hr_users = db.query(models.User).filter(models.User.role.in_(["hr", "payroll", "manager"])).all()
    result = []
    now = datetime.utcnow()
    for u in hr_users:
        assigned = db.query(models.Ticket).filter(
            models.Ticket.assigned_to == u.username,
            models.Ticket.status.notin_(["RESOLVED", "CLOSED"])
        ).all()
        overdue = [t for t in assigned if t.due_date and t.due_date < now]
        waiting = [t for t in assigned if t.status == "WAITING_APPROVAL"]
        result.append({
            "user_id": u.username,
            "full_name": u.full_name or u.username,
            "role": u.role,
            "department": u.department,
            "open": len(assigned),
            "overdue": len(overdue),
            "waiting_approval": len(waiting),
        })
    return result


@router.get("/", response_model=List[TicketResponse])
async def get_all_tickets(
    db: Session = Depends(get_db),
    user_role: str = "employee",
    user_id: str = "user",
    category: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    overdue: Optional[bool] = Query(None),
    search_q: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    date_field: Optional[str] = Query(None),   # created|updated|due|closed
    assigned_to_hr: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    owner_id: Optional[str] = Query(None),
    manager_id: Optional[str] = Query(None),
    team: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
):
    """List tickets with role-based and advanced filtering."""
    query = db.query(models.Ticket)

    if user_role == "employee":
        query = query.filter(models.Ticket.owner == user_id)
    elif user_role == "manager":
        query = query.filter((models.Ticket.assigned_to == user_id) | (models.Ticket.owner == user_id))
    elif user_role == "payroll":
        query = query.filter(models.Ticket.category.in_(["salary", "payroll", "reimbursement"]))

    if category:
        query = query.filter(models.Ticket.category == category)
    if status:
        query = query.filter(models.Ticket.status == status)
    if priority:
        query = query.filter(models.Ticket.priority == priority)
    if assigned_to_hr and assigned_to_hr != "NONE":
        query = query.filter(models.Ticket.assigned_to == assigned_to_hr)
    elif assigned_to_hr == "NONE":
        query = query.filter(models.Ticket.assigned_to.is_(None))
    if owner_id:
        query = query.filter(models.Ticket.owner == owner_id)
    if manager_id:
        # filter tickets owned by employees who report to this manager
        query = query.filter(models.Ticket.assigned_to == manager_id)
    if overdue:
        now = datetime.utcnow()
        query = query.filter(
            models.Ticket.due_date < now,
            models.Ticket.status.notin_(["RESOLVED", "CLOSED"])
        )
    # Date field routing
    _date_col = {
        "updated": models.Ticket.updated_at,
        "due":     models.Ticket.due_date,
    }.get(date_field or "created", models.Ticket.created_at)

    if date_from:
        try:
            df = datetime.fromisoformat(date_from)
            query = query.filter(_date_col >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.fromisoformat(date_to + "T23:59:59")
            query = query.filter(_date_col <= dt)
        except ValueError:
            pass
    if search_q:
        sq = f"%{search_q.lower()}%"
        from sqlalchemy import or_, func as sqlfunc
        query = query.filter(or_(
            sqlfunc.lower(models.Ticket.title).like(sq),
            sqlfunc.lower(models.Ticket.description).like(sq),
            sqlfunc.lower(models.Ticket.id).like(sq),
        ))

    tickets = query.order_by(models.Ticket.created_at.desc()).all()

    result = []
    for ticket in tickets:
        events = db.query(models.CaseEvent).filter(models.CaseEvent.ticket_id == ticket.id).order_by(models.CaseEvent.occurred_at.desc()).all()
        history = [
            {
                "event_type": event.event_type,
                "description": event.description,
                "occurred_at": event.occurred_at.isoformat(),
                "user_id": event.user_id
            }
            for event in events
        ]
        result.append(TicketResponse(
            id=ticket.id,
            title=ticket.title,
            description=ticket.description,
            category=ticket.category,
            priority=ticket.priority,
            status=ticket.status,
            owner=ticket.owner,
            created_at=ticket.created_at,
            updated_at=ticket.updated_at,
            assigned_to=ticket.assigned_to,
            due_date=ticket.due_date,
            history=history
        ))

    return result


@router.post("/", response_model=TicketResponse)
async def create_ticket(
    ticket: TicketCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    from sqlalchemy import func
    max_id = db.query(func.count(models.Ticket.id)).scalar() or 0
    ticket_id = f"TK-{max_id + 1:06d}"

    db_ticket = models.Ticket(
        id=ticket_id,
        title=ticket.title,
        description=ticket.description,
        category=ticket.category,
        priority=ticket.priority,
        status="NEW",
        owner=ticket.employee_id,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
        due_date=datetime.utcnow() + timedelta(days=7)
    )
    db.add(db_ticket)
    db.commit()
    db.refresh(db_ticket)

    db_case_event = models.CaseEvent(
        ticket_id=ticket_id,
        event_type="CREATED",
        description=f"Ticket created by {ticket.employee_id}",
        occurred_at=datetime.utcnow(),
        user_id=ticket.employee_id,
    )
    db.add(db_case_event)
    db.commit()

    ticket_dict = {
        "id": ticket_id,
        "title": ticket.title,
        "description": ticket.description or "",
        "category": ticket.category,
        "priority": ticket.priority,
        "owner": ticket.employee_id,
    }
    background_tasks.add_task(_run_pipeline, ticket_dict, ticket.employee_id)

    return TicketResponse(
        id=db_ticket.id,
        title=db_ticket.title,
        description=db_ticket.description,
        category=db_ticket.category,
        priority=db_ticket.priority,
        status=db_ticket.status,
        owner=db_ticket.owner,
        created_at=db_ticket.created_at,
        updated_at=db_ticket.updated_at,
        assigned_to=db_ticket.assigned_to,
        due_date=db_ticket.due_date,
        history=[{
            "event_type": "CREATED",
            "description": f"Ticket created by {ticket.employee_id}",
            "occurred_at": db_case_event.occurred_at.isoformat(),
            "user_id": ticket.employee_id,
        }]
    )


def _run_pipeline(ticket_dict: dict, actor: str) -> None:
    """Background task: run the agent pipeline for a new ticket."""
    import logging
    _logger = logging.getLogger(__name__)
    from db.database import SessionLocal
    from app.agents.case_flow import run_case
    db = SessionLocal()
    try:
        result = run_case(db, ticket_dict, actor=actor)
        _logger.info("Pipeline finished ticket=%s decision=%s", ticket_dict["id"], result.get("decision"))
    except Exception as exc:
        _logger.error("Pipeline error ticket=%s: %s", ticket_dict["id"], exc)
    finally:
        db.close()


# ── Single-ticket routes (must come after all static routes) ─────────────────

@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    events = db.query(models.CaseEvent).filter(models.CaseEvent.ticket_id == ticket_id).order_by(models.CaseEvent.occurred_at.desc()).all()
    history = [
        {"event_type": e.event_type, "description": e.description,
         "occurred_at": e.occurred_at.isoformat(), "user_id": e.user_id}
        for e in events
    ]

    return TicketResponse(
        id=ticket.id, title=ticket.title, description=ticket.description,
        category=ticket.category, priority=ticket.priority, status=ticket.status,
        owner=ticket.owner, created_at=ticket.created_at, updated_at=ticket.updated_at,
        assigned_to=ticket.assigned_to, due_date=ticket.due_date, history=history
    )


@router.patch("/{ticket_id}")
async def update_ticket(ticket_id: str, update: TicketUpdate, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    old_status = ticket.status
    if update.status:
        ticket.status = update.status
    if update.priority:
        ticket.priority = update.priority
    if update.assigned_to:
        ticket.assigned_to = update.assigned_to
    ticket.updated_at = datetime.utcnow()
    db.commit()

    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="STATUS_CHANGED",
        description=f"Status changed from {old_status} to {ticket.status}",
        occurred_at=ticket.updated_at, user_id="system"
    ))
    db.commit()
    return {"message": "Ticket updated successfully", "new_status": ticket.status}


@router.post("/{ticket_id}/assign")
async def assign_ticket(ticket_id: str, employee_id: str, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.assigned_to = employee_id
    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.add(models.CaseEvent(ticket_id=ticket_id, event_type="ASSIGNED",
        description=f"Ticket assigned to {employee_id}", occurred_at=ticket.updated_at, user_id=employee_id))
    db.commit()
    return {"message": f"Ticket {ticket_id} assigned to {employee_id}"}


@router.post("/{ticket_id}/close")
async def close_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.status = "CLOSED"
    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.add(models.CaseEvent(ticket_id=ticket_id, event_type="CLOSED",
        description="Ticket closed", occurred_at=ticket.updated_at, user_id="system"))
    db.commit()
    return {"message": f"Ticket {ticket_id} closed"}


@router.post("/{ticket_id}/reopen")
async def reopen_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.status = "REOPENED"
    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.add(models.CaseEvent(ticket_id=ticket_id, event_type="REOPENED",
        description="Ticket reopened by employee", occurred_at=ticket.updated_at, user_id="system"))
    db.commit()
    return {"message": f"Ticket {ticket_id} reopened"}


@router.get("/{ticket_id}/events", response_model=List[dict])
async def get_ticket_events(ticket_id: str, db: Session = Depends(get_db)):
    events = db.query(models.CaseEvent).filter(models.CaseEvent.ticket_id == ticket_id).order_by(models.CaseEvent.occurred_at.asc()).all()
    return [{"event_type": e.event_type, "description": e.description,
             "occurred_at": e.occurred_at.isoformat(), "user_id": e.user_id} for e in events]


@router.post("/{ticket_id}/process")
async def process_ticket_with_agents(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    try:
        from app.agents.orchestrator import orchestrate_case
        ticket_data = {"id": ticket.id, "title": ticket.title, "description": ticket.description,
                       "category": ticket.category, "priority": ticket.priority, "owner": ticket.owner, "country": "USA"}
        result = await orchestrate_case(ticket_data)
        db.add(models.CaseEvent(ticket_id=ticket_id, event_type="AGENT_PROCESSED",
            description=f"Ticket processed by orchestrator. Decision: {result.get('decision', 'unknown')}",
            occurred_at=datetime.utcnow(), user_id="system"))
        db.commit()
        return {"message": "Ticket processed by agents", "ticket_id": ticket_id, "orchestration_result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent processing failed: {str(e)}")


@router.post("/{ticket_id}/escalate")
async def escalate_ticket(ticket_id: str, reason: str = "", db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    old_priority = ticket.priority
    priority_levels = {"low": "medium", "medium": "high", "high": "urgent", "urgent": "urgent"}
    ticket.priority = priority_levels.get(ticket.priority, "urgent")
    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.add(models.CaseEvent(ticket_id=ticket_id, event_type="ESCALATED",
        description=f"Escalated from {old_priority} to {ticket.priority}. Reason: {reason}",
        occurred_at=ticket.updated_at, user_id="system"))
    db.commit()
    return {"message": f"Ticket escalated to {ticket.priority}", "new_priority": ticket.priority}


@router.post("/{ticket_id}/comment")
async def add_comment(ticket_id: str, comment: str = "", user_id: str = "user", db: Session = Depends(get_db)):
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    event = models.CaseEvent(
        ticket_id=ticket_id, event_type="COMMENT",
        description=f"Comment by {user_id}: {comment}",
        occurred_at=datetime.utcnow(), user_id=user_id
    )
    db.add(event)
    db.commit()
    return {"message": "Comment added", "comment_by": user_id, "timestamp": event.occurred_at.isoformat()}


@router.get("/{ticket_id}/trace")
async def get_ticket_trace(ticket_id: str, db: Session = Depends(get_db)):
    """Return agent run steps for a ticket (for the UI pipeline view)."""
    from db.Models import Run, RunStep, Approval
    runs = (db.query(Run).filter(Run.ticket_id == ticket_id).order_by(Run.started_at.desc()).all())
    if not runs:
        return {"ticket_id": ticket_id, "runs": [], "approvals": []}

    result = []
    for run in runs:
        steps = [
            {
                "id": s.id, "step_name": s.step_name, "agent": s.agent,
                "output": s.output_data or {}, "tokens": s.tokens or 0,
                "latency_ms": s.latency_ms or 0,
                "occurred_at": s.occurred_at.isoformat() if s.occurred_at else None,
            }
            for s in sorted(run.steps, key=lambda x: x.occurred_at or datetime.min)
        ]
        result.append({
            "run_id": run.id, "status": run.status, "stop_reason": run.stop_reason,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "total_tokens": run.total_tokens or 0, "steps": steps,
        })

    approvals = db.query(Approval).filter(Approval.ticket_id == ticket_id).all()
    approval_data = [
        {
            "id": a.id, "approver_id": a.approver_id, "status": a.status,
            "reason": a.reason, "agent_recommendation": a.agent_recommendation,
            "agent_decision": a.agent_decision,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
        }
        for a in approvals
    ]
    return {"ticket_id": ticket_id, "runs": result, "approvals": approval_data}


@router.get("/{ticket_id}/pipeline")
async def get_ticket_pipeline(ticket_id: str, db: Session = Depends(get_db)):
    """
    Return a fully structured agent-to-agent pipeline view for a ticket.
    Shows exactly what data each agent received, what it decided, and what
    it passed to the next agent.
    """
    from db.Models import Run, RunStep, Approval, CaseEvent, Ticket as TicketModel

    ticket = db.query(TicketModel).filter(TicketModel.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    runs = db.query(Run).filter(Run.ticket_id == ticket_id).order_by(Run.started_at).all()
    approvals = db.query(Approval).filter(Approval.ticket_id == ticket_id).all()
    events = db.query(CaseEvent).filter(CaseEvent.ticket_id == ticket_id).order_by(CaseEvent.occurred_at).all()

    # Build pipeline nodes from run steps
    pipeline_nodes = []

    # Node 0: Employee submission (always first)
    pipeline_nodes.append({
        "node_id": "submit",
        "agent": "Employee",
        "agent_type": "human",
        "step": "ticket_submitted",
        "label": "Ticket Submitted",
        "status": "done",
        "data_in": None,
        "data_out": {
            "ticket_id": ticket.id,
            "title": ticket.title,
            "description": (ticket.description or "")[:120],
            "category": ticket.category,
            "priority": ticket.priority,
            "owner": ticket.owner,
            "channel": ticket.source_channel or "webform",
        },
        "message_to_next": f"New {ticket.category} request submitted by {ticket.owner}",
        "tokens": 0,
        "latency_ms": 0,
        "model": None,
    })

    for run in runs:
        steps = sorted(run.steps, key=lambda s: s.occurred_at or datetime.min)
        for step in steps:
            od = step.output_data or {}
            node = {
                "node_id": f"{run.id[:6]}_{step.step_name}",
                "agent": step.agent or step.step_name,
                "agent_type": _agent_type(step.agent or step.step_name),
                "step": step.step_name,
                "label": _step_label(step.step_name),
                "status": "done",
                "data_in": _data_in_for_step(step.step_name, od, ticket),
                "data_out": od,
                "message_to_next": _message_to_next(step.step_name, od),
                "tokens": step.tokens or 0,
                "latency_ms": step.latency_ms or 0,
                "model": od.get("model_used") or od.get("model"),
            }
            pipeline_nodes.append(node)

    # Add approval node if exists
    for appr in approvals:
        pipeline_nodes.append({
            "node_id": f"approval_{appr.id}",
            "agent": "Approval Gatekeeper",
            "agent_type": "gate",
            "step": "approval_gate",
            "label": "Approval Gate — Human Decision Required",
            "status": appr.status.lower(),
            "data_in": {"agent_recommendation": appr.agent_recommendation, "agent_decision": appr.agent_decision},
            "data_out": {"approver": appr.approver_id, "status": appr.status, "reason": appr.reason},
            "message_to_next": (
                f"Approved by {appr.approver_id}" if appr.status == "APPROVED"
                else "Waiting for human approval" if appr.status == "PENDING"
                else f"Rejected by {appr.approver_id}"
            ),
            "tokens": 0,
            "latency_ms": 0,
            "model": None,
        })

    # Terminal node
    terminal_status = ticket.status
    terminal_color = {
        "RESOLVED": "success", "CLOSED": "success",
        "WAITING_APPROVAL": "warning",
        "HUMAN_TAKEOVER": "danger", "ESCALATED": "danger",
    }.get(terminal_status, "info")

    pipeline_nodes.append({
        "node_id": "terminal",
        "agent": "System",
        "agent_type": "terminal",
        "step": "terminal",
        "label": f"Final Status: {terminal_status}",
        "status": terminal_status.lower(),
        "terminal_color": terminal_color,
        "data_in": None,
        "data_out": {"ticket_status": terminal_status, "ticket_id": ticket_id},
        "message_to_next": None,
        "tokens": 0,
        "latency_ms": 0,
        "model": None,
    })

    total_tokens = sum(r.total_tokens or 0 for r in runs)
    total_latency = sum(n["latency_ms"] for n in pipeline_nodes)

    return {
        "ticket_id": ticket_id,
        "ticket_title": ticket.title,
        "ticket_status": ticket.status,
        "pipeline_nodes": pipeline_nodes,
        "total_tokens": total_tokens,
        "total_latency_ms": total_latency,
        "run_count": len(runs),
        "event_log": [
            {
                "event_type": e.event_type,
                "description": e.description,
                "user_id": e.user_id,
                "occurred_at": e.occurred_at.isoformat() if e.occurred_at else None,
            }
            for e in events
        ],
    }


def _agent_type(agent_name: str) -> str:
    name = (agent_name or "").lower()
    if "orchestrat" in name or "triage" in name:
        return "orchestrator"
    if "gatekeeper" in name or "approval" in name:
        return "gate"
    if "leave" in name or "payroll" in name or "policy" in name or "compliance" in name:
        return "subagent_ai"
    if "workflow" in name or "autonomous" in name or "access" in name:
        return "subagent_code"
    if "human" in name or "employee" in name:
        return "human"
    return "subagent_code"


def _step_label(step_name: str) -> str:
    return {
        "triage":                "Intake & Triage Agent",
        "policy_gate_leave":     "Leave Agent (Policy Gate)",
        "policy_gate_access":    "Access Agent (Policy Gate)",
        "approval_gate":         "Approval Gatekeeper Agent",
        "workflow_execution":    "Workflow Execution Agent",
        "autonomous_resolution": "Autonomous Resolution Agent",
        "policy_answer":         "Policy & Compliance Agent",
        "task_decomposition":    "Task Decomposition Agent",
        "payroll":               "Payroll Agent",
        "grievance":             "Grievance Agent",
        "onboarding":            "Onboarding Agent",
    }.get(step_name, step_name.replace("_", " ").title())


def _data_in_for_step(step_name: str, output: dict, ticket) -> dict:
    """What data this agent received as input."""
    base = {"ticket_id": ticket.id, "title": ticket.title, "owner": ticket.owner}
    if step_name == "triage":
        return {**base, "raw_text": f"{ticket.title} {ticket.description or ''}"}
    if step_name in ("policy_gate_leave", "policy_gate_access"):
        return {**base, "category": output.get("leave_type", ticket.category),
                "triage_result": output.get("model", ""), "owner": ticket.owner}
    if step_name == "approval_gate":
        return {**base, "agent_decision": output.get("agent_decision"),
                "agent_recommendation": output.get("agent_recommendation", "")}
    if step_name == "workflow_execution":
        return {**base, "action": output.get("action", ""), "approval_id": output.get("approval_id")}
    return base


def _message_to_next(step_name: str, output: dict) -> str:
    """The message this agent passes downstream."""
    if step_name == "triage":
        return (
            f"Classified → category={output.get('category','?')} "
            f"priority={output.get('priority','?')} "
            f"intent={output.get('intent','?')} "
            f"confidence={output.get('confidence',0):.0%} "
            f"[{output.get('model_used','rule-based')}]"
        )
    if step_name == "policy_gate_leave":
        rec = output.get("recommendation", "?")
        days = output.get("requested_days", "?")
        balance = output.get("current_balance", "?")
        return (
            f"Leave decision: {rec.upper()} · "
            f"{days}d requested · {balance}d balance remaining · "
            f"{output.get('policy_citation','Leave Policy v2.1')}"
        )
    if step_name == "approval_gate":
        return f"Approval created → approver={output.get('approver_id','?')} status=PENDING"
    if step_name == "workflow_execution":
        return f"Workflow complete → {output.get('response', output.get('status','?'))}"
    if step_name == "policy_answer":
        return f"Policy answer → {str(output.get('answer',''))[:80]}"
    if step_name == "autonomous_resolution":
        return f"Auto-resolved → {str(output.get('response',''))[:80]}"
    return f"Step complete → {step_name}"


@router.post("/{ticket_id}/attachments")
async def upload_attachment(
    ticket_id: str,
    file: UploadFile = File(...),
    user_id: str = Form(...),
    db: Session = Depends(get_db),
):
    """Attach a file to a ticket. Treated as untrusted — stored, never executed."""
    UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "uploads")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    ALLOWED_TYPES = {
        "application/pdf", "image/png", "image/jpeg", "image/jpg",
        "text/plain", "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    MAX_UPLOAD_BYTES = 5 * 1024 * 1024

    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.owner != user_id:
        raise HTTPException(status_code=403, detail="You can only attach files to your own tickets")
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"File type not allowed: {file.content_type}")

    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit")

    safe_name = re.sub(r"[^\w.\-]", "_", file.filename or "upload")
    dest = os.path.join(UPLOAD_DIR, f"{ticket_id}_{uuid.uuid4().hex[:8]}_{safe_name}")
    with open(dest, "wb") as f:
        f.write(data)

    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="ATTACHMENT_ADDED",
        description=f"File attached by {user_id}: {safe_name} ({len(data) // 1024} KB). Treated as untrusted input.",
        user_id=user_id,
    ))
    db.commit()
    return {"message": "File attached", "filename": safe_name, "size_kb": len(data) // 1024}


@router.post("/{ticket_id}/contest")
async def contest_decision(
    ticket_id: str,
    reason: str = Query(..., min_length=10, max_length=500),
    user_id: str = Query(...),
    db: Session = Depends(get_db),
):
    """Employee contests an automated decision and requests human review."""
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.owner != user_id:
        raise HTTPException(status_code=403, detail="You can only contest your own tickets")

    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="DECISION_CONTESTED",
        description=f"Employee {user_id} contested decision: {reason}",
        user_id=user_id,
    ))
    ticket.status = "HUMAN_TAKEOVER"
    ticket.updated_at = datetime.utcnow()
    db.add(models.Notification(
        user_id="hr001",
        title=f"Decision Contested: {ticket_id}",
        message=f"Employee challenged AI decision on ticket {ticket_id}. Reason: {reason}. Human review required.",
        type="contest",
        related_ticket_id=ticket_id,
    ))
    db.commit()
    return {"message": "Decision contested — HR will review within 1 business day", "status": "HUMAN_TAKEOVER"}


@router.post("/{ticket_id}/takeover")
async def takeover_ticket(
    ticket_id: str,
    hr_user_id: str = Query(..., min_length=1, max_length=128),
    note: str = Query("", max_length=500),
    db: Session = Depends(get_db),
):
    """HR Officer halts automation and takes manual control of a ticket."""
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = "HUMAN_TAKEOVER"
    ticket.assigned_to = hr_user_id
    ticket.automation_halted = True
    ticket.updated_at = datetime.utcnow()

    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="MANUAL_TAKEOVER",
        description=f"HR {hr_user_id} halted automation and took manual control. Note: {note or 'none'}",
        occurred_at=ticket.updated_at, user_id=hr_user_id,
    ))
    db.add(models.Notification(
        user_id=ticket.owner,
        title="HR Officer is handling your request",
        message=f"An HR Officer has taken manual control of your ticket {ticket_id}. You'll hear back soon.",
        type="info", related_ticket_id=ticket_id,
    ))
    db.commit()
    return {"message": f"Ticket {ticket_id} taken over by {hr_user_id}", "status": "HUMAN_TAKEOVER"}


@router.post("/{ticket_id}/reassign")
async def reassign_ticket(
    ticket_id: str,
    to_user: str = Query(..., min_length=1, max_length=128),
    from_user: str = Query(..., min_length=1, max_length=128),
    db: Session = Depends(get_db),
):
    """Reassign a ticket from one HR/Payroll user to another."""
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if from_user == to_user:
        raise HTTPException(status_code=400, detail="Cannot reassign to same user")

    old_assignee = ticket.assigned_to
    ticket.assigned_to = to_user
    ticket.updated_at = datetime.utcnow()
    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="REASSIGNED",
        description=f"Reassigned from {old_assignee or 'unassigned'} to {to_user} by {from_user}",
        occurred_at=ticket.updated_at, user_id=from_user,
    ))
    db.add(models.Notification(
        user_id=to_user,
        title=f"Ticket assigned to you: {ticket_id}",
        message=f"Ticket '{ticket.title}' has been assigned to you by {from_user}.",
        type="info", related_ticket_id=ticket_id,
    ))
    db.commit()
    return {"message": f"Ticket {ticket_id} reassigned to {to_user}", "assigned_to": to_user}


@router.post("/{ticket_id}/resume-automation")
async def resume_automation(
    ticket_id: str,
    hr_user_id: str = Query(..., min_length=1, max_length=128),
    db: Session = Depends(get_db),
):
    """Re-enable agent automation on a halted ticket."""
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    ticket.automation_halted = False
    ticket.status = "IN_PROGRESS"
    ticket.updated_at = datetime.utcnow()
    db.add(models.CaseEvent(
        ticket_id=ticket_id, event_type="AUTOMATION_RESUMED",
        description=f"Agent automation re-enabled by {hr_user_id}",
        occurred_at=ticket.updated_at, user_id=hr_user_id,
    ))
    db.commit()
    return {"message": f"Automation resumed on ticket {ticket_id}"}
