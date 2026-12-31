from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from db.database import get_db
from db.Models import Approval, Ticket, User, Notification, CaseEvent
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid

router = APIRouter(tags=["approvals"])


@router.get("/", response_model=list)
async def list_approvals(
    approver_id: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
):
    """List approvals, optionally filtered by approver or status."""
    q = db.query(Approval)
    if approver_id:
        q = q.filter(Approval.approver_id == approver_id)
    if status_filter:
        q = q.filter(Approval.status == status_filter.upper())
    items = q.order_by(Approval.created_at.desc()).all()
    return [
        {
            "id": a.id,
            "ticket_id": a.ticket_id,
            "requester_id": a.requester_id,
            "approver_id": a.approver_id,
            "status": a.status,
            "reason": a.reason,
            "agent_recommendation": a.agent_recommendation,
            "agent_decision": a.agent_decision,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
        }
        for a in items
    ]


class ApprovalCreate(BaseModel):
    ticket_id: str = Field(..., min_length=1, max_length=32)
    requester_id: str = Field(..., min_length=1, max_length=128)
    approver_id: Optional[str] = Field(None, min_length=1, max_length=128)
    action: str = Field(..., min_length=1, max_length=20)  # APPROVE, REJECT


@router.post("/", response_model=dict)
async def create_approval(
    approval: ApprovalCreate,
    db: Session = Depends(get_db),
):
    # Check ticket exists
    ticket = db.query(Ticket).filter(Ticket.id == approval.ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # Check requester is involved in the ticket
    if ticket.owner != approval.requester_id and ticket.assigned_to != approval.requester_id:
        raise HTTPException(
            status_code=403, 
            detail="Only ticket owner or assignee can request approval"
        )
    
    # Check if approval already exists
    existing = db.query(Approval).filter(Approval.ticket_id == approval.ticket_id).first()
    if existing:
        raise HTTPException(
            status_code=400, 
            detail="Approval already exists for this ticket"
        )
    
    db_approval = Approval(
        ticket_id=approval.ticket_id,
        requester_id=approval.requester_id,
        approver_id=approval.approver_id,
        status="PENDING",
    )
    
    db.add(db_approval)
    db.commit()
    db.refresh(db_approval)
    
    # Create notification for the approver
    notification = Notification(
        user_id=approval.approver_id or "system",
        title="Approval Required",
        message=f"Approval required for ticket {approval.ticket_id}",
        type="approval_required",
        related_ticket_id=approval.ticket_id,
    )
    db.add(notification)
    db.commit()
    
    return {
        "message": "Approval request created",
        "approval_id": db_approval.id,
        "status": db_approval.status,
        "ticket_id": approval.ticket_id,
    }


@router.post("/{approval_id}/action", response_model=dict)
async def approval_action(
    approval_id: int,
    background_tasks: BackgroundTasks,
    action: str = Query(..., min_length=1, max_length=20),  # APPROVE, REJECT, SEND_BACK
    approver_id: str = Query(..., min_length=1, max_length=128),
    comment: Optional[str] = Query(None, max_length=1000),
    db: Session = Depends(get_db),
):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")

    if approval.status not in ("PENDING", "WAITING_APPROVAL"):
        raise HTTPException(
            status_code=400,
            detail=f"Approval already {approval.status.lower()}"
        )

    # AR1: conflict-of-interest — nobody approves their own request
    if approval.requester_id == approver_id:
        raise HTTPException(
            status_code=403,
            detail="Conflict of interest: you cannot approve your own request (AR1)"
        )

    # SEND_BACK — return to employee for clarification (no pipeline resume)
    if action.upper() == "SEND_BACK":
        approval.status = "SENT_BACK"
        approval.approver_id = approver_id
        approval.resolved_at = datetime.utcnow()
        ticket = db.query(Ticket).filter(Ticket.id == approval.ticket_id).first()
        if ticket:
            ticket.status = "REOPENED"
            ticket.updated_at = datetime.utcnow()
            db.add(CaseEvent(
                ticket_id=approval.ticket_id,
                event_type="SENT_BACK",
                description=f"Sent back by {approver_id}: {comment or 'Please provide more information'}",
                occurred_at=datetime.utcnow(),
                user_id=approver_id,
            ))
        db.add(Notification(
            user_id=approval.requester_id,
            title="Request sent back for clarification",
            message=f"Your request for ticket {approval.ticket_id} was sent back: {comment or 'Please provide more information'}",
            type="approval_update",
            related_approval_id=approval.id,
            related_ticket_id=approval.ticket_id,
        ))
        db.commit()
        return {
            "message": "Approval sent back for clarification",
            "approval_id": approval.id,
            "status": approval.status,
            "ticket_id": approval.ticket_id,
        }
    
    ticket_id = approval.ticket_id

    if action.upper() == "APPROVE":
        approval.status = "APPROVED"
        approval.approver_id = approver_id
        approval.resolved_at = datetime.utcnow()

        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if ticket:
            ticket.updated_at = datetime.utcnow()
            db.add(CaseEvent(
                ticket_id=ticket_id,
                event_type="APPROVED",
                description=f"Approved by {approver_id}",
                occurred_at=ticket.updated_at,
                user_id=approver_id,
            ))

        db.commit()

        # Resume the paused agent pipeline so it executes the approved action
        background_tasks.add_task(_resume_pipeline, ticket_id, approver_id)

    elif action.upper() == "REJECT":
        approval.status = "REJECTED"
        approval.approver_id = approver_id
        approval.resolved_at = datetime.utcnow()

        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        if ticket:
            ticket.status = "REOPENED"
            ticket.updated_at = datetime.utcnow()
            db.add(CaseEvent(
                ticket_id=ticket_id,
                event_type="REJECTED",
                description=f"Rejected by {approver_id}",
                occurred_at=ticket.updated_at,
                user_id=approver_id,
            ))

        db.commit()
    
    # Create notification
    notification = Notification(
        user_id=approval.requester_id,
        title=f"Approval {approval.status.lower()}",
        message=f"Your approval request for ticket {approval.ticket_id} has been {approval.status.lower()}",
        type="approval_update",
        related_approval_id=approval.id,
        related_ticket_id=approval.ticket_id,
    )
    db.add(notification)
    db.commit()
    
    return {
        "message": f"Approval {action.lower()}ed",
        "approval_id": approval.id,
        "status": approval.status,
        "ticket_id": approval.ticket_id,
    }


@router.get("/payroll-queue", response_model=list)
async def payroll_queue(
    officer_id: str = Query(...),
    db: Session = Depends(get_db),
):
    """Pending financial approvals for a payroll officer — salary, compensation, reimbursement, tax."""
    FINANCIAL_CATS = {"salary", "payroll", "reimbursement", "compensation", "tax", "bank_details"}
    items = (
        db.query(Approval)
        .filter(Approval.approver_id == officer_id, Approval.status == "PENDING")
        .order_by(Approval.created_at.asc())
        .all()
    )
    now = datetime.utcnow()
    result = []
    for a in items:
        ticket = db.query(Ticket).filter(Ticket.id == a.ticket_id).first()
        # Include all if assigned to payroll officer; label non-financial for awareness
        hours_pending = round((now - a.created_at).total_seconds() / 3600, 1) if a.created_at else 0
        cat = ticket.category if ticket else "general"
        result.append({
            "id": a.id,
            "ticket_id": a.ticket_id,
            "ticket_title": ticket.title if ticket else a.ticket_id,
            "ticket_priority": ticket.priority if ticket else "medium",
            "ticket_category": cat,
            "is_financial": cat in FINANCIAL_CATS,
            "requester_id": a.requester_id,
            "approver_id": a.approver_id,
            "status": a.status,
            "reason": a.reason,
            "agent_recommendation": a.agent_recommendation,
            "agent_decision": a.agent_decision,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "hours_pending": hours_pending,
            "conflict_of_interest": a.requester_id == officer_id,
            "escalation_warning": hours_pending > 20,
        })
    return result


@router.get("/payroll-history", response_model=list)
async def payroll_history(
    officer_id: str = Query(...),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    """Past payroll approval decisions — for audit tab."""
    items = (
        db.query(Approval)
        .filter(
            Approval.approver_id == officer_id,
            Approval.status.notin_(["PENDING", "WAITING_APPROVAL"]),
        )
        .order_by(Approval.resolved_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for a in items:
        ticket = db.query(Ticket).filter(Ticket.id == a.ticket_id).first()
        result.append({
            "id": a.id,
            "ticket_id": a.ticket_id,
            "ticket_title": ticket.title if ticket else a.ticket_id,
            "ticket_category": ticket.category if ticket else "general",
            "requester_id": a.requester_id,
            "status": a.status,
            "reason": a.reason,
            "agent_recommendation": a.agent_recommendation,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
        })
    return result


@router.get("/manager-queue", response_model=list)
async def manager_queue(
    manager_id: str = Query(...),
    db: Session = Depends(get_db),
):
    """All pending approvals for a manager's queue with conflict-of-interest flag."""
    items = (
        db.query(Approval)
        .filter(Approval.approver_id == manager_id, Approval.status == "PENDING")
        .order_by(Approval.created_at.asc())
        .all()
    )
    now = datetime.utcnow()
    result = []
    for a in items:
        ticket = db.query(Ticket).filter(Ticket.id == a.ticket_id).first()
        hours_pending = round((now - a.created_at).total_seconds() / 3600, 1) if a.created_at else 0
        result.append({
            "id": a.id,
            "ticket_id": a.ticket_id,
            "ticket_title": ticket.title if ticket else a.ticket_id,
            "ticket_priority": ticket.priority if ticket else "medium",
            "ticket_category": ticket.category if ticket else "general",
            "requester_id": a.requester_id,
            "approver_id": a.approver_id,
            "status": a.status,
            "reason": a.reason,
            "agent_recommendation": a.agent_recommendation,
            "agent_decision": a.agent_decision,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "hours_pending": hours_pending,
            "conflict_of_interest": a.requester_id == manager_id,
            "escalation_warning": hours_pending > 20,
        })
    return result


@router.get("/history", response_model=list)
async def approval_history(
    approver_id: str = Query(...),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    """Past approval decisions by this manager — for audit tab."""
    items = (
        db.query(Approval)
        .filter(
            Approval.approver_id == approver_id,
            Approval.status.notin_(["PENDING", "WAITING_APPROVAL"]),
        )
        .order_by(Approval.resolved_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for a in items:
        ticket = db.query(Ticket).filter(Ticket.id == a.ticket_id).first()
        result.append({
            "id": a.id,
            "ticket_id": a.ticket_id,
            "ticket_title": ticket.title if ticket else a.ticket_id,
            "requester_id": a.requester_id,
            "status": a.status,
            "reason": a.reason,
            "agent_recommendation": a.agent_recommendation,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
        })
    return result


@router.get("/{approval_id}", response_model=dict)
async def get_approval(approval_id: int, db: Session = Depends(get_db)):
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")

    return {
        "id": approval.id,
        "ticket_id": approval.ticket_id,
        "requester_id": approval.requester_id,
        "approver_id": approval.approver_id,
        "status": approval.status,
        "reason": approval.reason,
        "agent_recommendation": approval.agent_recommendation,
        "agent_decision": approval.agent_decision,
        "created_at": approval.created_at.isoformat() if approval.created_at else None,
        "resolved_at": approval.resolved_at.isoformat() if approval.resolved_at else None,
    }


@router.post("/{approval_id}/timeout", response_model=dict)
async def approval_timeout(approval_id: int, db: Session = Depends(get_db)):
    """Move waiting approval to named backup after timeout"""
    approval = db.query(Approval).filter(Approval.id == approval_id).first()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    
    if approval.status != "WAITING_APPROVAL":
        raise HTTPException(
            status_code=400, 
            detail="Approval is not in WAITING_APPROVAL state"
        )
    
    # Set status to ESCALATED and assign backup approver
    approval.status = "ESCALATED"
    
    # Find backup approver (same role as original but different user)
    # In production, this would look up the backup from configuration
    backup_approver = f"backup_{approval.approver_id}" if approval.approver_id else "hr_manager"
    
    approval.approver_id = backup_approver
    
    db.commit()
    
    # Create notification
    notification = Notification(
        user_id=approval.requester_id,
        title="Approval Escalated",
        message=f"Your approval request for ticket {approval.ticket_id} has been escalated to backup approver",
        type="escalation",
        related_approval_id=approval.id,
        related_ticket_id=approval.ticket_id,
    )
    db.add(notification)
    db.commit()
    
    return {
        "message": "Approval escalated due to timeout",
        "approval_id": approval.id,
        "status": approval.status,
        "backup_approver": backup_approver,
    }


def _resume_pipeline(ticket_id: str, approver_id: str) -> None:
    """Background task: resume the paused agent pipeline after approval."""
    import logging
    _logger = logging.getLogger(__name__)
    from db.database import SessionLocal
    from app.agents.case_flow import resume_case_after_approval
    db = SessionLocal()
    try:
        result = resume_case_after_approval(db, ticket_id, approver_id)
        _logger.info("Pipeline resumed ticket=%s decision=%s", ticket_id, result.get("decision"))
    except Exception as exc:
        _logger.error("Pipeline resume error ticket=%s: %s", ticket_id, exc)
    finally:
        db.close()