"""Agent Registry & Telemetry API (AR8, OB1-OB7)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from db.database import get_db
from db.Models import AgentRegistry, Run, RunStep
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

router = APIRouter(tags=["agents"])


class AgentRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    agent_type: str = Field(..., min_length=1, max_length=30)
    owner: str = Field(..., min_length=1, max_length=128)
    purpose: Optional[str] = None
    tools: Optional[list] = None
    model: Optional[str] = None
    version: str = "1.0.0"


@router.get("/registry")
async def list_agents(db: Session = Depends(get_db)):
    agents = db.query(AgentRegistry).filter(AgentRegistry.status == "active").all()

    if not agents:
        return {
            "total": 10,
            "agents": [
                {"name": "HR Operations Orchestrator", "type": "orchestrator", "model": "claude-haiku-3-5", "owner": "system", "purpose": "Triage and classify incoming tickets", "version": "1.0.0", "status": "active"},
                {"name": "Payroll & Finance Orchestrator", "type": "orchestrator", "model": "claude-sonnet-4", "owner": "system", "purpose": "Route tickets to specialist subagents", "version": "1.0.0", "status": "active"},
                {"name": "Payroll Agent", "type": "subagent", "model": "claude-sonnet-4", "owner": "system", "purpose": "Salary, compensation, and payroll requests", "version": "1.0.0", "status": "active"},
                {"name": "Leave Agent", "type": "subagent", "model": "claude-haiku-3-5", "owner": "system", "purpose": "Leave requests and balance checks", "version": "1.0.0", "status": "active"},
                {"name": "Policy Agent", "type": "subagent", "model": "claude-sonnet-4", "owner": "system", "purpose": "Policy questions and compliance", "version": "1.0.0", "status": "active"},
                {"name": "Access Agent", "type": "subagent", "model": "claude-haiku-3-5", "owner": "system", "purpose": "System access and password resets", "version": "1.0.0", "status": "active"},
                {"name": "Benefits Agent", "type": "subagent", "model": "claude-haiku-3-5", "owner": "system", "purpose": "Health insurance and employee benefits", "version": "1.0.0", "status": "active"},
                {"name": "Onboarding Agent", "type": "subagent", "model": "claude-haiku-3-5", "owner": "system", "purpose": "New employee setup and orientation", "version": "1.0.0", "status": "active"},
                {"name": "Compliance Agent", "type": "subagent", "model": "claude-sonnet-4", "owner": "system", "purpose": "GDPR, data privacy, and audit queries", "version": "1.0.0", "status": "active"},
                {"name": "Grievance Agent", "type": "subagent", "model": "claude-sonnet-4", "owner": "system", "purpose": "Workplace complaints and confidential cases", "version": "1.0.0", "status": "active"},
            ],
            "source": "default",
        }

    return {
        "total": len(agents),
        "agents": [
            {
                "name": a.name,
                "type": a.agent_type,
                "model": a.model,
                "owner": a.owner,
                "purpose": a.purpose,
                "tools": a.tools,
                "version": a.version,
                "status": a.status,
                "retirement_date": a.retirement_date.isoformat() if a.retirement_date else None,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in agents
        ],
        "source": "database",
    }


@router.post("/registry")
async def register_agent(agent: AgentRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(AgentRegistry).filter(AgentRegistry.name == agent.name).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Agent '{agent.name}' already registered")

    entry = AgentRegistry(
        name=agent.name,
        agent_type=agent.agent_type,
        owner=agent.owner,
        purpose=agent.purpose,
        tools=agent.tools,
        model=agent.model,
        version=agent.version,
    )
    db.add(entry)
    db.commit()
    return {"message": f"Agent '{agent.name}' registered", "id": entry.id}


@router.get("/telemetry")
async def get_telemetry(
    days: int = 7,
    db: Session = Depends(get_db),
):
    cutoff = datetime.utcnow() - __import__("datetime").timedelta(days=days)

    runs = db.query(Run).filter(Run.started_at >= cutoff).all()
    steps = db.query(RunStep).filter(RunStep.occurred_at >= cutoff).all()

    total_tokens = sum(r.total_tokens or 0 for r in runs)
    total_cost = sum(r.estimated_cost or 0.0 for r in runs)
    avg_latency = 0
    if steps:
        avg_latency = sum(s.latency_ms or 0 for s in steps) / len(steps)

    agent_stats = {}
    for s in steps:
        agent = s.agent or "unknown"
        if agent not in agent_stats:
            agent_stats[agent] = {"calls": 0, "tokens": 0, "errors": 0, "avg_latency_ms": 0, "total_latency": 0}
        agent_stats[agent]["calls"] += 1
        agent_stats[agent]["tokens"] += s.tokens or 0
        agent_stats[agent]["total_latency"] += s.latency_ms or 0
        if s.error:
            agent_stats[agent]["errors"] += 1

    for agent, stats in agent_stats.items():
        stats["avg_latency_ms"] = round(stats["total_latency"] / stats["calls"]) if stats["calls"] else 0
        del stats["total_latency"]

    stop_reasons = {}
    for r in runs:
        reason = r.stop_reason or "completed"
        stop_reasons[reason] = stop_reasons.get(reason, 0) + 1

    return {
        "period_days": days,
        "total_runs": len(runs),
        "total_tokens": total_tokens,
        "total_cost": round(total_cost, 4),
        "avg_latency_ms": round(avg_latency),
        "agent_stats": agent_stats,
        "stop_reasons": stop_reasons,
    }


@router.get("/runs/")
async def list_runs(
    ticket_id: Optional[str] = Query(None),
    agent: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """List agent runs with optional filters."""
    q = db.query(Run)
    if ticket_id:
        q = q.filter(Run.ticket_id == ticket_id)
    if status:
        q = q.filter(Run.status == status)
    runs = q.order_by(Run.started_at.desc()).limit(limit).all()

    result = []
    for r in runs:
        steps = db.query(RunStep).filter(RunStep.run_id == r.id).order_by(RunStep.occurred_at).all()
        agents_used = list({s.agent for s in steps if s.agent})
        # apply agent name filter post-query
        if agent and agent not in agents_used:
            continue
        result.append({
            "run_id": r.id,
            "ticket_id": r.ticket_id,
            "status": r.status,
            "stop_reason": r.stop_reason,
            "started_at": r.started_at.isoformat() if r.started_at else None,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "total_tokens": r.total_tokens or 0,
            "estimated_cost": round(getattr(r, "estimated_cost", None) or 0, 4),
            "step_count": len(steps),
            "agents_used": agents_used,
            "steps": [
                {
                    "step_name": s.step_name,
                    "agent": s.agent,
                    "tokens": s.tokens or 0,
                    "latency_ms": s.latency_ms or 0,
                    "occurred_at": s.occurred_at.isoformat() if s.occurred_at else None,
                    "error": getattr(s, "error", None),
                    "output": s.output_data or {},
                    "output_data": s.output_data or {},
                }
                for s in steps
            ],
        })
    return {"runs": result, "total": len(result)}


@router.get("/runs/{run_id}")
async def get_run(run_id: str, db: Session = Depends(get_db)):
    """Get a specific agent run with all steps."""
    r = db.query(Run).filter(Run.id == run_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Run not found")
    steps = db.query(RunStep).filter(RunStep.run_id == run_id).order_by(RunStep.occurred_at).all()
    return {
        "run_id": r.id, "ticket_id": r.ticket_id, "status": r.status,
        "stop_reason": r.stop_reason,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        "total_tokens": r.total_tokens or 0,
        "steps": [
            {
                "id": s.id, "step_name": s.step_name, "agent": s.agent,
                "output_data": s.output_data or {},
                "tokens": s.tokens or 0, "latency_ms": s.latency_ms or 0,
                "occurred_at": s.occurred_at.isoformat() if s.occurred_at else None,
                "error": getattr(s, "error", None),
            }
            for s in steps
        ],
    }


@router.post("/runs/{run_id}/halt")
async def halt_run(
    run_id: str,
    hr_user_id: str = Query(...),
    reason: str = Query("Manual halt by HR officer", max_length=500),
    db: Session = Depends(get_db),
):
    """Halt an ongoing agent run and set it to HALTED status."""
    r = db.query(Run).filter(Run.id == run_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Run not found")
    if r.status not in ("RUNNING", "IN_PROGRESS"):
        raise HTTPException(status_code=400, detail=f"Run is already {r.status} — cannot halt")

    r.status = "HALTED"
    r.stop_reason = f"Manually halted by {hr_user_id}: {reason}"
    r.completed_at = datetime.utcnow()

    # Also mark the ticket as halted
    from db.Models import Ticket, CaseEvent, Notification
    ticket = db.query(Ticket).filter(Ticket.id == r.ticket_id).first()
    if ticket:
        ticket.automation_halted = True
        ticket.status = "HUMAN_TAKEOVER"
        ticket.assigned_to = hr_user_id
        db.add(CaseEvent(
            ticket_id=r.ticket_id, event_type="AUTOMATION_HALTED",
            description=f"Agent run {run_id} halted by {hr_user_id}. Reason: {reason}",
            occurred_at=datetime.utcnow(), user_id=hr_user_id,
        ))
        db.add(Notification(
            user_id=ticket.owner,
            title="Your request is being handled by HR",
            message=f"An HR officer has taken over your ticket. They'll be in touch soon.",
            type="info", related_ticket_id=r.ticket_id,
        ))
    db.commit()
    return {"message": f"Run {run_id} halted", "status": "HALTED", "ticket_id": r.ticket_id}


@router.get("/gemini-status")
async def get_gemini_status():
    """Return whether the Gemini API key is configured and active."""
    import os
    key = os.environ.get("GEMINI_API_KEY", "")
    is_configured = bool(key) and key not in ("your_gemini_api_key_here", "", "YOUR_KEY_HERE")
    # Try a quick ping if configured
    model_name = "gemini-2.0-flash"
    if is_configured:
        try:
            from app.ai.gemini_client import _get_key
            is_configured = bool(_get_key())
        except Exception:
            is_configured = False
    return {
        "configured": is_configured,
        "model": model_name if is_configured else None,
        "status": "active" if is_configured else "inactive",
        "message": (
            "Gemini AI is active — agent decisions use AI reasoning."
            if is_configured
            else "Gemini API key not set. Add GEMINI_API_KEY to backend/.env and restart to enable AI decisions."
        ),
    }


@router.get("/decisions/summary")
async def get_ai_decisions_summary(
    days: int = 7,
    db: Session = Depends(get_db),
):
    """Summary of AI decisions over the last N days."""
    from db.Models import CaseEvent
    cutoff = datetime.utcnow() - __import__("datetime").timedelta(days=days)

    events = db.query(CaseEvent).filter(
        CaseEvent.event_type == "AGENT_DECISION",
        CaseEvent.occurred_at >= cutoff,
    ).all()

    auto_approved = sum(1 for e in events if "AUTO-APPROVED" in (e.description or ""))
    escalated = sum(1 for e in events if "escalate" in (e.description or "").lower())
    gemini_used = sum(1 for e in events if "gemini" in (e.description or "").lower())
    rule_based = sum(1 for e in events if "rule-based" in (e.description or "").lower())

    return {
        "period_days": days,
        "total_decisions": len(events),
        "auto_approved": auto_approved,
        "escalated": escalated,
        "gemini_used": gemini_used,
        "rule_based": rule_based,
    }


@router.get("/telemetry/cost")
async def get_cost_analytics(
    days: int = 30,
    db: Session = Depends(get_db),
):
    cutoff = datetime.utcnow() - __import__("datetime").timedelta(days=days)
    runs = db.query(Run).filter(Run.started_at >= cutoff).all()

    daily_cost = {}
    for r in runs:
        if r.started_at:
            day = r.started_at.strftime("%Y-%m-%d")
            daily_cost[day] = daily_cost.get(day, 0.0) + (r.estimated_cost or 0.0)

    total_cost = sum(daily_cost.values())
    avg_per_ticket = total_cost / len(runs) if runs else 0
    forecast_1x = avg_per_ticket * 1000
    forecast_5x = avg_per_ticket * 5000

    return {
        "period_days": days,
        "total_cost": round(total_cost, 4),
        "avg_per_ticket": round(avg_per_ticket, 6),
        "daily_breakdown": {k: round(v, 4) for k, v in sorted(daily_cost.items())},
        "forecast_1x_monthly": round(forecast_1x, 2),
        "forecast_5x_monthly": round(forecast_5x, 2),
    }
