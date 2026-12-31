from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from db.database import get_db
from db.Models import Run, RunStep
from pydantic import BaseModel, Field
from typing import List, Optional
import json
from datetime import datetime

router = APIRouter(tags=["dashboard"])


class RunStepOutput(BaseModel):
    step_name: str = Field(..., min_length=1, max_length=100)
    agent: Optional[str] = Field(None, min_length=1, max_length=100)
    tool: Optional[str] = Field(None, min_length=1, max_length=100)
    tokens: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    error: Optional[str] = Field(None, max_length=500)
    output_data: Optional[dict] = Field(None, max_length=5000)


class RunSummary(BaseModel):
    run_id: str
    ticket_id: Optional[str]
    status: str
    final_result: Optional[str]
    total_tokens: int = Field(default=0, ge=0)
    estimated_cost: float = Field(default=0.0, ge=0)
    stop_reason: Optional[str]
    started_at: str
    completed_at: Optional[str]


@router.get("/runs/{run_id}", response_model=RunSummary)
async def get_run_summary(run_id: str, db: Session = Depends(get_db)):
    """Get summary of a run including stop reason and metrics."""
    run = db.query(Run).filter(Run.id == run_id).first()
    if not run:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Run not found")
    
    # Get run steps
    steps = db.query(RunStep).filter(RunStep.run_id == run_id).order_by(RunStep.occurred_at.asc()).all()
    
    step_summaries = []
    total_tokens = 0
    total_cost = 0.0
    
    for step in steps:
        step_summaries.append({
            "step_name": step.step_name,
            "agent": step.agent,
            "tool": step.tool,
            "tokens": step.tokens,
            "latency_ms": step.latency_ms,
            "error": step.error,
        })
        total_tokens += step.tokens or 0
        # Simple cost estimation: $0.001 per token (approximate)
        total_cost += (step.tokens or 0) * 0.001
    
    return {
        "run_id": run.id,
        "ticket_id": run.ticket_id,
        "status": run.status,
        "final_result": run.final_result,
        "total_tokens": total_tokens,
        "estimated_cost": total_cost,
        "stop_reason": run.stop_reason,
        "started_at": run.started_at.isoformat() if run.started_at else "",
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "steps": step_summaries,
    }


@router.get("/runs", response_model=List[RunSummary])
async def list_runs(
    ticket_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List runs, optionally filtered by ticket_id."""
    query = db.query(Run)
    if ticket_id:
        query = query.filter(Run.ticket_id == ticket_id)
    
    runs = query.order_by(Run.started_at.desc()).all()
    
    summaries = []
    for run in runs:
        steps = db.query(RunStep).filter(RunStep.run_id == run.id).order_by(RunStep.occurred_at.asc()).all()
        
        total_tokens = sum(s.tokens or 0 for s in steps)
        total_cost = total_tokens * 0.001
        
        step_summaries = [
            {
                "step_name": s.step_name,
                "agent": s.agent,
                "tool": s.tool,
                "tokens": s.tokens,
                "latency_ms": s.latency_ms,
                "error": s.error,
            }
            for s in steps
        ]
        
        summaries.append({
            "run_id": run.id,
            "ticket_id": run.ticket_id,
            "status": run.status,
            "final_result": run.final_result,
            "total_tokens": total_tokens,
            "estimated_cost": total_cost,
            "stop_reason": run.stop_reason,
            "started_at": run.started_at.isoformat() if run.started_at else "",
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "steps": step_summaries,
        })
    
    return summaries


@router.post("/runs/{run_id}/stop", response_model=dict)
async def stop_run(
    run_id: str,
    stop_reason: str = Query(..., min_length=1, max_length=50),
    db: Session = Depends(get_db),
):
    """Stop a running run with a specified stop reason."""
    run = db.query(Run).filter(Run.id == run_id).first()
    if not run:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Run not found")
    
    run.status = "COMPLETED"
    run.completed_at = datetime.utcnow()
    run.stop_reason = stop_reason
    
    db.add(run)
    db.commit()
    db.refresh(run)
    
    # Create notification
    from db.Models import Notification
    notification = Notification(
        user_id="system",
        title="Run Stopped",
        message=f"Run {run_id} stopped: {stop_reason}",
        type="run_update",
        related_approval_id=None,
        related_ticket_id=run.ticket_id,
    )
    db.add(notification)
    db.commit()
    
    return {
        "message": f"Run {run_id} stopped",
        "run_id": run.id,
        "status": run.status,
        "stop_reason": run.stop_reason,
    }