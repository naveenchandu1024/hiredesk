"""Workflow Execution Agent — runs deterministic, fixed-order steps.

Scope: Execute pre-defined procedural workflows such as provisioning accounts,
       updating leave balances, or generating standard letters.  Steps are
       hard-coded in a fixed order — the AI model MUST NOT decide or reorder
       steps.  Each step records its outcome before the next begins. (AG2, CS1)
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.ai.models import AgentResult, WorkflowStep

logger = logging.getLogger(__name__)

# ── Workflow definitions (deterministic step lists) ──────────

WORKFLOWS: Dict[str, List[Dict[str, str]]] = {
    "onboarding": [
        {"name": "Create employee record", "action": "create_employee_record"},
        {"name": "Provision email account", "action": "provision_email"},
        {"name": "Set up badge and building access", "action": "provision_badge"},
        {"name": "Assign orientation schedule", "action": "assign_orientation"},
        {"name": "Assign buddy", "action": "assign_buddy"},
        {"name": "Notify manager", "action": "notify_manager"},
    ],
    "leave_update": [
        {"name": "Validate leave balance", "action": "validate_balance"},
        {"name": "Deduct from balance", "action": "deduct_balance"},
        {"name": "Update calendar", "action": "update_calendar"},
        {"name": "Notify manager", "action": "notify_manager"},
    ],
    "password_reset": [
        {"name": "Verify employee identity", "action": "verify_identity"},
        {"name": "Generate temporary password", "action": "generate_temp_pw"},
        {"name": "Send reset email", "action": "send_reset_email"},
    ],
    "offboarding": [
        {"name": "Revoke system access", "action": "revoke_access"},
        {"name": "Revoke badge", "action": "revoke_badge"},
        {"name": "Process final pay", "action": "process_final_pay"},
        {"name": "Archive employee record", "action": "archive_record"},
        {"name": "Notify IT and HR", "action": "notify_teams"},
    ],
    "salary_change": [
        {"name": "Validate new amount against band", "action": "validate_salary_band"},
        {"name": "Obtain manager approval reference", "action": "check_approval"},
        {"name": "Update payroll record", "action": "update_payroll"},
        {"name": "Generate confirmation letter", "action": "generate_letter"},
        {"name": "Notify employee", "action": "notify_employee"},
    ],
    "employment_letter": [
        {"name": "Fetch employee details", "action": "fetch_employee"},
        {"name": "Generate letter from template", "action": "generate_letter"},
        {"name": "Send to employee", "action": "send_letter"},
    ],
}


def _execute_step(action: str, ticket: dict) -> str:
    """Simulate executing a deterministic step.  In production each action
    would call a real service or database operation."""
    return f"Step '{action}' completed for ticket {ticket.get('id', '?')}"


# ── Main entry point ─────────────────────────────────────────

def execute_workflow(ticket: dict, workflow_type: str, case_id: str, run_id: str) -> dict:
    """Run a fixed-order workflow.  Returns once all steps succeed or on first failure."""
    start = datetime.utcnow()
    steps_def = WORKFLOWS.get(workflow_type)

    if not steps_def:
        return AgentResult(
            status="error",
            response=f"Unknown workflow type: {workflow_type}",
            confidence=0.0,
            model_used="deterministic",
        ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "workflow_execution", "ticket_id": ticket.get("id")}

    completed_steps: List[dict] = []
    for idx, step_def in enumerate(steps_def, 1):
        step = WorkflowStep(step_number=idx, name=step_def["name"], status="running")
        try:
            result_text = _execute_step(step_def["action"], ticket)
            step.status = "completed"
            step.result = result_text
        except Exception as exc:
            step.status = "failed"
            step.error = str(exc)
            completed_steps.append(step.model_dump())
            elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
            return AgentResult(
                status="error",
                response=f"Workflow '{workflow_type}' failed at step {idx}: {step_def['name']}",
                recommendation="Retry or escalate to IT",
                confidence=0.0,
                tools_used=[step_def["action"]],
                model_used="deterministic",
            ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "workflow_execution", "steps": completed_steps, "duration_ms": elapsed, "ticket_id": ticket.get("id")}

        completed_steps.append(step.model_dump())

    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
    return AgentResult(
        status="success",
        response=f"Workflow '{workflow_type}' completed: {len(completed_steps)} steps executed.",
        recommendation="Workflow complete — no further action needed",
        confidence=1.0,
        tools_used=[s["action"] for s in steps_def],
        model_used="deterministic",
    ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "workflow_execution", "steps": completed_steps, "duration_ms": elapsed, "ticket_id": ticket.get("id")}
