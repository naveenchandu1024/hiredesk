"""Views & Filtering API — each tab keeps its own filter state."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from db.database import get_db
from db.Models import (
    Ticket, CaseEvent, User, Project, Milestone, Task,
    Approval, Run, RunStep, SavedView, Notification, AgentRegistry,
)
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta

router = APIRouter(tags=["views"])


# ── Pydantic schemas ──────────────────────────────────────────

class EmployeeFilter(BaseModel):
    employee_name: Optional[str] = None
    employee_id: Optional[str] = None
    department: Optional[str] = None
    manager_id: Optional[str] = None
    country: Optional[str] = None

class ProjectFilter(BaseModel):
    project_name: Optional[str] = None
    milestone: Optional[str] = None
    owner_id: Optional[str] = None
    status: Optional[str] = None

class AssignedUserFilter(BaseModel):
    hr_user_id: Optional[str] = None
    team: Optional[str] = None
    show_unassigned: bool = False

class TaskFilter(BaseModel):
    task_type: Optional[str] = None
    status: Optional[str] = None
    owner_id: Optional[str] = None
    priority: Optional[str] = None
    blocked_only: bool = False

class DateFilter(BaseModel):
    date_field: str = "created_at"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    quick_range: Optional[str] = None

class StatusPriorityFilter(BaseModel):
    category: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    overdue_only: bool = False
    approval_queue_only: bool = False

class AgentActivityFilter(BaseModel):
    agent_name: Optional[str] = None
    working_mode: Optional[str] = None
    failed_only: bool = False
    stopped_only: bool = False

class SearchFilter(BaseModel):
    query: str = ""
    sort_by: str = "created_at"
    sort_order: str = "desc"

class SaveViewRequest(BaseModel):
    tab_name: str = Field(..., min_length=1, max_length=50)
    view_name: str = Field(..., min_length=1, max_length=200)
    filters_json: dict = Field(default_factory=dict)


# ── 1. Employee Tab ───────────────────────────────────────────

@router.post("/employee", response_model=dict)
async def employee_view(
    filters: EmployeeFilter,
    user_role: str = "employee",
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    query = db.query(Ticket)

    if user_role == "employee":
        query = query.filter(Ticket.owner == user_id)
    elif user_role == "manager":
        query = query.filter(or_(Ticket.owner == user_id, Ticket.assigned_to == user_id))

    if filters.employee_id:
        query = query.filter(Ticket.owner == filters.employee_id)
    if filters.department:
        user_ids = [u.username for u in db.query(User).filter(User.department == filters.department).all()]
        if user_ids:
            query = query.filter(Ticket.owner.in_(user_ids))
    if filters.country:
        user_ids = [u.username for u in db.query(User).filter(User.country == filters.country).all()]
        if user_ids:
            query = query.filter(Ticket.owner.in_(user_ids))
    if filters.employee_name:
        user_ids = [u.username for u in db.query(User).filter(User.full_name.ilike(f"%{filters.employee_name}%")).all()]
        if user_ids:
            query = query.filter(Ticket.owner.in_(user_ids))

    tickets = query.order_by(Ticket.created_at.desc()).all()

    return {
        "tab": "employee",
        "total": len(tickets),
        "tickets": [_ticket_summary(t) for t in tickets],
    }


# ── 2. Project Tab ────────────────────────────────────────────

@router.post("/project", response_model=dict)
async def project_view(
    filters: ProjectFilter,
    db: Session = Depends(get_db),
):
    query = db.query(Project)
    if filters.project_name:
        query = query.filter(Project.name.ilike(f"%{filters.project_name}%"))
    if filters.owner_id:
        query = query.filter(Project.owner_id == filters.owner_id)
    if filters.status:
        query = query.filter(Project.status == filters.status)

    projects = query.all()

    result = []
    for p in projects:
        tasks = db.query(Task).filter(Task.project_id == p.id).all()
        milestones = db.query(Milestone).filter(Milestone.project_id == p.id).all()
        linked_tickets = db.query(Ticket).filter(
            Ticket.id.in_([t.parent_ticket_id for t in tasks if t.parent_ticket_id])
        ).all()

        late_tasks = [t for t in tasks if t.due_date and t.due_date < datetime.utcnow() and t.status != "DONE"]

        result.append({
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "owner_id": p.owner_id,
            "status": p.status,
            "task_count": len(tasks),
            "milestone_count": len(milestones),
            "linked_ticket_count": len(linked_tickets),
            "late_items": len(late_tasks),
            "created_at": p.created_at.isoformat() if p.created_at else None,
        })

    return {"tab": "project", "total": len(result), "projects": result}


# ── 3. Assigned User Tab ─────────────────────────────────────

@router.post("/assigned-user", response_model=dict)
async def assigned_user_view(
    filters: AssignedUserFilter,
    db: Session = Depends(get_db),
):
    query = db.query(Ticket)

    if filters.show_unassigned:
        query = query.filter(Ticket.assigned_to == None)
    elif filters.hr_user_id:
        query = query.filter(Ticket.assigned_to == filters.hr_user_id)

    if filters.team:
        user_ids = [u.username for u in db.query(User).filter(User.team == filters.team).all()]
        if user_ids:
            query = query.filter(Ticket.assigned_to.in_(user_ids))

    tickets = query.order_by(Ticket.created_at.desc()).all()

    now = datetime.utcnow()
    open_tickets = [t for t in tickets if t.status not in ("CLOSED", "RESOLVED")]
    overdue = [t for t in open_tickets if t.due_date and t.due_date < now]
    waiting = [t for t in tickets if t.status == "WAITING_APPROVAL"]

    workload = {}
    for t in open_tickets:
        assignee = t.assigned_to or "unassigned"
        workload[assignee] = workload.get(assignee, 0) + 1

    return {
        "tab": "assigned_user",
        "total": len(tickets),
        "open": len(open_tickets),
        "overdue": len(overdue),
        "waiting_approval": len(waiting),
        "workload": workload,
        "tickets": [_ticket_summary(t) for t in tickets],
    }


# ── 4. Task Tab ───────────────────────────────────────────────

@router.post("/task", response_model=dict)
async def task_view(
    filters: TaskFilter,
    db: Session = Depends(get_db),
):
    query = db.query(Task)

    if filters.status:
        query = query.filter(Task.status == filters.status)
    if filters.owner_id:
        query = query.filter(Task.assignee_id == filters.owner_id)
    if filters.priority:
        query = query.filter(Task.priority == filters.priority)
    if filters.blocked_only:
        query = query.filter(Task.blocking_reason != None)

    tasks = query.all()

    result = []
    for t in tasks:
        parent_ticket = None
        if t.parent_ticket_id:
            ticket = db.query(Ticket).filter(Ticket.id == t.parent_ticket_id).first()
            if ticket:
                parent_ticket = {"id": ticket.id, "title": ticket.title, "status": ticket.status}

        project = db.query(Project).filter(Project.id == t.project_id).first()

        result.append({
            "id": t.id,
            "title": t.title,
            "status": t.status,
            "priority": t.priority,
            "assignee_id": t.assignee_id,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "blocking_reason": t.blocking_reason,
            "parent_ticket": parent_ticket,
            "project_name": project.name if project else None,
        })

    return {"tab": "task", "total": len(result), "tasks": result}


# ── 5. Date Tab ───────────────────────────────────────────────

@router.post("/date", response_model=dict)
async def date_view(
    filters: DateFilter,
    user_role: str = "employee",
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    field_map = {
        "created_at": Ticket.created_at,
        "due_date": Ticket.due_date,
        "updated_at": Ticket.updated_at,
    }
    date_col = field_map.get(filters.date_field, Ticket.created_at)

    query = db.query(Ticket)
    if user_role == "employee":
        query = query.filter(Ticket.owner == user_id)

    now = datetime.utcnow()
    if filters.quick_range:
        ranges = {
            "today": now.replace(hour=0, minute=0, second=0),
            "week": now - timedelta(days=7),
            "month": now - timedelta(days=30),
            "quarter": now - timedelta(days=90),
        }
        start = ranges.get(filters.quick_range)
        if start:
            query = query.filter(date_col >= start)
    else:
        if filters.start_date:
            try:
                start_dt = datetime.fromisoformat(filters.start_date)
                query = query.filter(date_col >= start_dt)
            except ValueError:
                pass
        if filters.end_date:
            try:
                end_dt = datetime.fromisoformat(filters.end_date)
                query = query.filter(date_col <= end_dt)
            except ValueError:
                pass

    tickets = query.order_by(date_col.desc()).all()

    return {
        "tab": "date",
        "date_field": filters.date_field,
        "total": len(tickets),
        "tickets": [_ticket_summary(t) for t in tickets],
    }


# ── 6. Status & Priority Tab ─────────────────────────────────

@router.post("/status-priority", response_model=dict)
async def status_priority_view(
    filters: StatusPriorityFilter,
    db: Session = Depends(get_db),
):
    query = db.query(Ticket)

    if filters.category:
        query = query.filter(Ticket.category == filters.category)
    if filters.priority:
        query = query.filter(Ticket.priority == filters.priority)
    if filters.status:
        query = query.filter(Ticket.status == filters.status)
    if filters.overdue_only:
        query = query.filter(
            Ticket.due_date < datetime.utcnow(),
            Ticket.status.notin_(["CLOSED", "RESOLVED"]),
        )
    if filters.approval_queue_only:
        query = query.filter(Ticket.status == "WAITING_APPROVAL")

    tickets = query.order_by(Ticket.priority.desc(), Ticket.created_at.desc()).all()

    return {
        "tab": "status_priority",
        "total": len(tickets),
        "tickets": [_ticket_summary(t) for t in tickets],
    }


# ── 7. Agent Activity Tab ────────────────────────────────────

@router.post("/agent-activity", response_model=dict)
async def agent_activity_view(
    filters: AgentActivityFilter,
    db: Session = Depends(get_db),
):
    query = db.query(Run)

    if filters.failed_only:
        query = query.filter(Run.stop_reason == "failed")
    if filters.stopped_only:
        query = query.filter(Run.stop_reason == "manual_override")

    runs = query.order_by(Run.started_at.desc()).limit(100).all()

    result = []
    for r in runs:
        steps = db.query(RunStep).filter(RunStep.run_id == r.id).all()

        if filters.agent_name:
            matching_steps = [s for s in steps if s.agent and filters.agent_name.lower() in s.agent.lower()]
            if not matching_steps:
                continue

        result.append({
            "run_id": r.id,
            "ticket_id": r.ticket_id,
            "status": r.status,
            "stop_reason": r.stop_reason,
            "total_tokens": r.total_tokens,
            "estimated_cost": r.estimated_cost,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "step_count": len(steps),
            "agents_used": list({s.agent for s in steps if s.agent}),
            "errors": [s.error for s in steps if s.error],
        })

    return {"tab": "agent_activity", "total": len(result), "runs": result}


# ── 8. Search Tab ─────────────────────────────────────────────

@router.post("/search", response_model=dict)
async def search_view(
    filters: SearchFilter,
    user_role: str = "employee",
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    if not filters.query.strip():
        return {"tab": "search", "total": 0, "tickets": []}

    q = filters.query.strip()
    query = db.query(Ticket).filter(
        or_(
            Ticket.id.ilike(f"%{q}%"),
            Ticket.title.ilike(f"%{q}%"),
            Ticket.description.ilike(f"%{q}%"),
        )
    )

    if user_role == "employee":
        query = query.filter(Ticket.owner == user_id)
    elif user_role == "payroll":
        query = query.filter(Ticket.category == "salary")

    sort_col = getattr(Ticket, filters.sort_by, Ticket.created_at)
    if filters.sort_order == "asc":
        query = query.order_by(sort_col.asc())
    else:
        query = query.order_by(sort_col.desc())

    tickets = query.limit(50).all()

    return {
        "tab": "search",
        "query": q,
        "total": len(tickets),
        "tickets": [_ticket_summary(t) for t in tickets],
    }


# ── Saved Views ───────────────────────────────────────────────

@router.post("/saved", response_model=dict)
async def save_view(
    view: SaveViewRequest,
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    saved = SavedView(
        user_id=user_id,
        tab_name=view.tab_name,
        view_name=view.view_name,
        filters_json=view.filters_json,
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)
    return {"id": saved.id, "tab_name": saved.tab_name, "view_name": saved.view_name}


@router.get("/saved", response_model=dict)
async def list_saved_views(
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    views = db.query(SavedView).filter(SavedView.user_id == user_id).all()
    return {
        "total": len(views),
        "views": [
            {
                "id": v.id,
                "tab_name": v.tab_name,
                "view_name": v.view_name,
                "filters_json": v.filters_json,
                "created_at": v.created_at.isoformat() if v.created_at else None,
            }
            for v in views
        ],
    }


@router.delete("/saved/{view_id}")
async def delete_saved_view(
    view_id: int,
    user_id: str = "user",
    db: Session = Depends(get_db),
):
    view = db.query(SavedView).filter(SavedView.id == view_id, SavedView.user_id == user_id).first()
    if not view:
        raise HTTPException(status_code=404, detail="Saved view not found")
    db.delete(view)
    db.commit()
    return {"message": "View deleted"}


# ── Helpers ───────────────────────────────────────────────────

def _ticket_summary(t: Ticket) -> dict:
    return {
        "id": t.id,
        "title": t.title,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "owner": t.owner,
        "assigned_to": t.assigned_to,
        "created_at": t.created_at.isoformat() if t.created_at else None,
        "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "source_channel": t.source_channel,
    }
