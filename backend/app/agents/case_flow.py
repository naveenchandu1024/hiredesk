"""Main case-flow pipeline.

run_case() is the single entry point for all ticket processing.

Flow:
  Input guard → Triage (AI) → route by action → one of:
    policy_gate  — leave/access: agent uses skills+tools to decide; auto-approve OR escalate
    sensitive    — salary/termination: agent recommends, HR approves
    autonomous   — letter, password reset: auto-resolve
    policy_answer — policy questions: AI answers via skills
    workflow     — onboarding: deterministic steps
    decompose    — multi-dept: AI splits into subtasks
    handover     — ambiguous/low-confidence: human
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ── Action routing tables ────────────────────────────────────

# Actions where an AGENT makes the decision (may auto-approve or escalate)
POLICY_GATED = {
    "leave_request", "access_vpn",
}

# Actions that always require a human approver (high-stakes, irreversible)
ALWAYS_HUMAN = {
    "salary_change", "termination", "promotion",
    "offboarding", "data_access", "access_admin", "grievance", "relocation",
}

AUTONOMOUS = {"letter", "employment_letter", "password_reset", "password"}

APPROVER_ROLE: Dict[str, str] = {
    "leave_request":  "manager",
    "salary_change":  "payroll",
    "payroll":        "payroll",
    "termination":    "hr",
    "data_access":    "hr",
    "grievance":      "hr",
    "access_vpn":     "manager",
    "access_admin":   "hr",
    "promotion":      "hr",
    "offboarding":    "hr",
    "relocation":     "hr",
    "benefits":       "hr",
    "onboarding":     "hr",
}


# ── Database helpers ─────────────────────────────────────────

def _record_step(db: Session, run_id: str, step_name: str, agent: str,
                 output: dict, tokens: int = 0, latency_ms: int = 0) -> None:
    from db.Models import RunStep
    step = RunStep(
        run_id=run_id,
        step_name=step_name,
        agent=agent,
        output_data=output,
        tokens=tokens,
        latency_ms=latency_ms,
    )
    db.add(step)
    db.commit()


def _set_ticket_status(db: Session, ticket_id: str, status: str, actor: str = "system") -> None:
    from db.Models import Ticket, CaseEvent
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return
    old_status = ticket.status
    ticket.status = status
    ticket.updated_at = datetime.utcnow()
    db.add(CaseEvent(
        ticket_id=ticket_id,
        event_type="STATUS_CHANGE",
        description=f"Status changed: {old_status} → {status}",
        user_id=actor,
    ))
    db.commit()


def _add_event(db: Session, ticket_id: str, event_type: str, description: str, user_id: str = "system") -> None:
    from db.Models import CaseEvent
    db.add(CaseEvent(ticket_id=ticket_id, event_type=event_type,
                     description=description, user_id=user_id))
    db.commit()


def _finish_run(db: Session, run_id: str, status: str, result: str,
                stop_reason: str, checkpoint: Optional[dict] = None) -> None:
    from db.Models import Run
    run = db.query(Run).filter(Run.id == run_id).first()
    if not run:
        return
    run.status = status
    run.final_result = json.dumps(checkpoint) if checkpoint else result
    run.stop_reason = stop_reason
    run.completed_at = datetime.utcnow()
    db.commit()


def _extract_days(ticket: dict, triage: dict) -> int:
    """Extract number of days from ticket text using triage or regex."""
    # Try triage metadata
    days = triage.get("leave_days") or triage.get("days")
    if days:
        try:
            return int(days)
        except (ValueError, TypeError):
            pass
    # Regex in description
    text = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    m = re.search(r"(\d+)\s*(?:day|days|working day)", text)
    if m:
        return int(m.group(1))
    return 1  # default: 1 day


# ── Routing paths ────────────────────────────────────────────

def _handover(db: Session, run_id: str, ticket_id: str,
              stop_reason: str, reason: str) -> Dict[str, Any]:
    _set_ticket_status(db, ticket_id, "HUMAN_TAKEOVER")
    _finish_run(db, run_id, "COMPLETED", reason, stop_reason)
    logger.info("Handover ticket=%s reason=%s", ticket_id, reason)
    return {"decision": "HUMAN_TAKEOVER", "run_id": run_id,
            "ticket_id": ticket_id, "reason": reason}


def _find_approver(db: Session, actor: str, approver_role: str) -> str:
    from db.Models import User
    u = (db.query(User)
         .filter(User.role == approver_role, User.username != actor, User.is_active == True)
         .first())
    return u.username if u else f"{approver_role}_approver"


def _notify_approver(db: Session, approver_id: str, ticket_id: str, action: str) -> None:
    from db.Models import Notification
    db.add(Notification(
        user_id=approver_id,
        title=f"Approval Required: {action.replace('_', ' ').title()}",
        message=f"Ticket {ticket_id} needs your approval. Action: {action}",
        type="approval_required",
        related_ticket_id=ticket_id,
    ))
    db.commit()


def _policy_gate_leave(db: Session, run_id: str, ticket: dict, actor: str,
                       action: str, triage: dict) -> Dict[str, Any]:
    """
    Agent-driven gate for leave requests.
    Uses leave_agent (skills + tool) to decide:
      - auto_approve  → agent resolves immediately (small leave within policy)
      - manager_approval → human needed, but agent recommendation attached
    """
    ticket_id = ticket["id"]
    from app.agents.leave_agent import process_leave_request

    leave_decision = process_leave_request(ticket)
    _record_step(db, run_id, "policy_gate_leave", "leave_agent", leave_decision)

    recommendation = leave_decision.get("recommendation", "manager_approval")
    summary = leave_decision.get("summary", "")
    days_requested = leave_decision.get("requested_days", 1)
    leave_type = leave_decision.get("leave_type", "annual")
    sufficient = leave_decision.get("sufficient_balance", False)
    model_used = leave_decision.get("model", "rule-based")

    logger.info("Leave gate ticket=%s days=%s sufficient=%s recommendation=%s model=%s",
                ticket_id, days_requested, sufficient, recommendation, model_used)

    if recommendation == "auto_approve":
        # Agent auto-approves — no human required
        _add_event(db, ticket_id, "AGENT_DECISION",
                   f"Agent ({model_used}): AUTO-APPROVED {days_requested}d {leave_type} leave. {summary}",
                   user_id="leave_agent")
        _set_ticket_status(db, ticket_id, "RESOLVED", "leave_agent")
        _finish_run(db, run_id, "COMPLETED",
                    f"Agent auto-approved: {summary}", "agent_auto_approved")

        from db.Models import Notification
        db.add(Notification(
            user_id=actor,
            title=f"Leave Auto-Approved: {days_requested} day(s) {leave_type}",
            message=f"Your {days_requested}-day {leave_type} leave request has been auto-approved by the AI agent. Reason: {summary}",
            type="success",
            related_ticket_id=ticket_id,
        ))
        db.commit()

        return {"decision": "RESOLVED", "run_id": run_id, "ticket_id": ticket_id,
                "agent_decision": "auto_approve", "summary": summary}

    # Needs human approval — but attach agent recommendation
    approver_id = _find_approver(db, actor, "manager")

    from db.Models import Approval
    existing = db.query(Approval).filter(Approval.ticket_id == ticket_id).first()
    if not existing:
        rec_text = (
            f"Agent ({model_used}) analyzed: {days_requested}d {leave_type} leave requested. "
            f"{summary} "
            f"Recommendation: {'APPROVE' if sufficient else 'REVIEW (insufficient balance)'}."
        )
        approval = Approval(
            ticket_id=ticket_id,
            requester_id=actor,
            approver_id=approver_id,
            status="PENDING",
            reason=f"Leave request: {days_requested} day(s) {leave_type}",
            agent_recommendation=rec_text,
            agent_decision="escalate",
        )
        db.add(approval)
        _notify_approver(db, approver_id, ticket_id, action)

    checkpoint = {"next": "execute_approved", "action": action, "triage": triage,
                  "leave_decision": leave_decision}
    _set_ticket_status(db, ticket_id, "WAITING_APPROVAL", "leave_agent")
    _finish_run(db, run_id, "PAUSED", "Waiting for manager approval", "paused", checkpoint)
    _record_step(db, run_id, "approval_gate", "approval_gatekeeper",
                 {"action": action, "approver_id": approver_id, "agent_decision": "escalate"})

    from db.Models import Notification
    db.add(Notification(
        user_id=actor,
        title=f"Leave Request Sent for Approval",
        message=f"Your {days_requested}-day {leave_type} leave request has been sent to {approver_id} for approval. Agent recommendation: {summary}",
        type="info",
        related_ticket_id=ticket_id,
    ))
    db.commit()

    return {"decision": "WAITING_APPROVAL", "run_id": run_id,
            "ticket_id": ticket_id, "action": action,
            "approver_id": approver_id, "agent_recommendation": rec_text}


def _policy_gate_access(db: Session, run_id: str, ticket: dict, actor: str,
                        action: str, triage: dict) -> Dict[str, Any]:
    """VPN/access requests: agent checks policy, manager approves."""
    ticket_id = ticket["id"]
    approver_id = _find_approver(db, actor, "manager")

    rec_text = (
        "Agent (policy_check): VPN access requires manager approval per IT Access Policy v1.5. "
        "Verify business justification and ensure endpoint security compliance."
    )

    from db.Models import Approval
    existing = db.query(Approval).filter(Approval.ticket_id == ticket_id).first()
    if not existing:
        db.add(Approval(
            ticket_id=ticket_id, requester_id=actor, approver_id=approver_id,
            status="PENDING", reason="VPN/Access request requires manager approval",
            agent_recommendation=rec_text, agent_decision="escalate",
        ))
        _notify_approver(db, approver_id, ticket_id, action)

    checkpoint = {"next": "execute_approved", "action": "password_reset", "triage": triage}
    _set_ticket_status(db, ticket_id, "WAITING_APPROVAL", "policy_agent")
    _finish_run(db, run_id, "PAUSED", "Waiting for manager approval", "paused", checkpoint)
    _record_step(db, run_id, "policy_gate_access", "policy_agent",
                 {"action": action, "approver_id": approver_id})

    return {"decision": "WAITING_APPROVAL", "run_id": run_id, "ticket_id": ticket_id,
            "action": action, "approver_id": approver_id}


def _always_human_approval(db: Session, run_id: str, ticket: dict, actor: str,
                           action: str, triage: dict) -> Dict[str, Any]:
    """High-stakes actions: agent provides recommendation, human must decide."""
    ticket_id = ticket["id"]
    approver_role = APPROVER_ROLE.get(action, "hr")
    approver_id = _find_approver(db, actor, approver_role)

    # Generate agent recommendation from policy agent
    rec_text = _generate_hr_recommendation(ticket, action)

    from db.Models import Approval
    existing = db.query(Approval).filter(Approval.ticket_id == ticket_id).first()
    if not existing:
        db.add(Approval(
            ticket_id=ticket_id, requester_id=actor, approver_id=approver_id,
            status="PENDING",
            reason=f"High-stakes action requires {approver_role.upper()} approval: {action.replace('_', ' ')}",
            agent_recommendation=rec_text,
            agent_decision="escalate_to_human",
        ))
        _notify_approver(db, approver_id, ticket_id, action)

    checkpoint = {"next": "execute_approved", "action": action, "triage": triage}
    _set_ticket_status(db, ticket_id, "WAITING_APPROVAL", "orchestrator")
    _finish_run(db, run_id, "PAUSED", f"Waiting for {approver_role} approval", "paused", checkpoint)
    _record_step(db, run_id, "approval_gate", "approval_gatekeeper",
                 {"action": action, "approver_id": approver_id,
                  "approver_role": approver_role, "agent_decision": "escalate_to_human"})

    logger.info("Human approval requested ticket=%s action=%s approver=%s",
                ticket_id, action, approver_id)
    return {"decision": "WAITING_APPROVAL", "run_id": run_id,
            "ticket_id": ticket_id, "action": action,
            "approver_id": approver_id, "approver_role": approver_role}


def _generate_hr_recommendation(ticket: dict, action: str) -> str:
    """Generate a recommendation for HR/manager review — tries Gemini first."""
    action_policies = {
        "salary_change": (
            "Compensation Policy v3.0: Salary adjustments require annual review cycle, "
            "manager + HR approval. Check budget allocation and equity impact."
        ),
        "termination": (
            "Termination Policy: HR must verify: notice period compliance, final settlement, "
            "HRIS offboarding, access revocation within 24h."
        ),
        "promotion": (
            "Promotion Policy: Requires performance review, headcount approval, "
            "and compensation band alignment."
        ),
        "offboarding": (
            "Offboarding Checklist: IT access revocation, equipment return, "
            "knowledge transfer, exit interview scheduling."
        ),
        "grievance": (
            "Grievance Procedure v1.2: Confidential handling required. "
            "Steps: HR intake → mediation → formal investigation if needed."
        ),
        "data_access": (
            "Data Access Policy (GDPR): Access to personal data requires documented business "
            "justification and DPO sign-off for sensitive categories."
        ),
        "relocation": (
            "Relocation Policy: Company-sponsored relocation requires HR pre-approval, "
            "cost estimate sign-off by Finance, and minimum 1 year tenure. "
            "Package covers moving costs, temporary housing up to 60 days, travel."
        ),
    }
    policy_note = action_policies.get(action, f"Action '{action}' requires HR review per company policy.")

    # ── Try Portkey/Claude for a richer structured recommendation ─
    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        if client.is_available:
            ai_text = client.call_hr_recommendation(ticket, action, policy_note)
            if ai_text:
                logger.info("AI HR recommendation generated for action=%s ticket=%s",
                            action, ticket.get("id"))
                return ai_text
    except Exception as exc:
        logger.debug("AI HR rec skipped: %s", exc)

    # ── Rule-based fallback ────────────────────────────────────
    return (
        f"Agent (policy_compliance): Policy check for '{action.replace('_', ' ')}'. "
        f"{policy_note} "
        f"This action is HIGH-STAKES and irreversible — human decision required."
    )


def _execute_approved(db: Session, run_id: str, ticket: dict, action: str,
                      triage: dict, actor: str) -> Dict[str, Any]:
    """Execute the action after a human has approved it."""
    from app.agents.workflow_execution_agent import execute_workflow
    ticket_id = ticket["id"]

    workflow_map = {
        "leave_request": "leave_update",
        "salary_change": "salary_change",
        "offboarding": "offboarding",
        "termination": "offboarding",
        "access_vpn": "password_reset",
    }
    workflow_type = workflow_map.get(action, action)
    result = execute_workflow(ticket, workflow_type, case_id=ticket_id, run_id=run_id)

    _record_step(db, run_id, "workflow_execution", "workflow_execution",
                 result, latency_ms=result.get("duration_ms", 0))

    if result.get("status") == "success":
        _set_ticket_status(db, ticket_id, "RESOLVED", actor)
        _finish_run(db, run_id, "COMPLETED", result.get("response", ""), "completed")
        return {"decision": "RESOLVED", "run_id": run_id, "ticket_id": ticket_id,
                "result": result.get("response", "")}
    return _handover(db, run_id, ticket_id, "workflow_failed",
                     result.get("response", "Workflow failed"))


def _autonomous_resolution(db: Session, run_id: str, ticket: dict,
                           workflow_type: str, triage: dict) -> Dict[str, Any]:
    """Auto-resolve low-risk requests."""
    from app.agents.workflow_execution_agent import execute_workflow
    ticket_id = ticket["id"]
    result = execute_workflow(ticket, workflow_type, case_id=ticket_id, run_id=run_id)

    _record_step(db, run_id, "autonomous_resolution", "autonomous_resolution",
                 result, latency_ms=result.get("duration_ms", 0))

    if result.get("status") == "success":
        _set_ticket_status(db, ticket_id, "RESOLVED", "system")
        _finish_run(db, run_id, "COMPLETED", result.get("response", ""), "completed")
        return {"decision": "RESOLVED", "run_id": run_id, "ticket_id": ticket_id,
                "result": result.get("response", "")}
    return _handover(db, run_id, ticket_id, "autonomous_failed",
                     result.get("response", "Autonomous resolution failed"))


def _policy_answer(db: Session, run_id: str, ticket: dict, triage: dict) -> Dict[str, Any]:
    from app.agents.policy_agent import answer_policy_question
    ticket_id = ticket["id"]
    result = answer_policy_question(ticket)

    _record_step(db, run_id, "policy_answer", "policy_compliance", result)

    if result.get("status") == "success":
        _set_ticket_status(db, ticket_id, "RESOLVED", "system")
        _finish_run(db, run_id, "COMPLETED",
                    result.get("answer") or result.get("response", ""), "completed")
        return {"decision": "RESOLVED", "run_id": run_id, "ticket_id": ticket_id,
                "result": result.get("answer") or result.get("response", "")}
    return _handover(db, run_id, ticket_id, "policy_failed",
                     "Could not answer from approved policy documents")


def _task_decomposition(db: Session, run_id: str, ticket: dict, triage: dict) -> Dict[str, Any]:
    from app.agents.task_decomposition_agent import decompose_ticket
    ticket_id = ticket["id"]
    result = decompose_ticket(ticket, case_id=ticket_id, run_id=run_id)

    _record_step(db, run_id, "task_decomposition", "task_decomposition", result)
    _set_ticket_status(db, ticket_id, "IN_PROGRESS", "system")
    _finish_run(db, run_id, "COMPLETED",
                result.get("summary", "Task decomposition complete"), "completed")
    return {"decision": "IN_PROGRESS", "run_id": run_id, "ticket_id": ticket_id,
            "subtasks": result.get("subtasks", [])}


# ── Main entry point ─────────────────────────────────────────

def run_case(db: Session, ticket: dict, actor: str,
             existing_run_id: Optional[str] = None) -> Dict[str, Any]:
    from db.Models import Run, Ticket

    ticket_id = ticket.get("id", "unknown")

    # ── 1. Resume from checkpoint ──
    if existing_run_id:
        run = db.query(Run).filter(Run.id == existing_run_id).first()
        if run and run.final_result:
            checkpoint = json.loads(run.final_result)
            if checkpoint.get("next") == "execute_approved":
                run.status = "RUNNING"
                db.commit()
                return _execute_approved(
                    db, existing_run_id, ticket,
                    checkpoint["action"], checkpoint.get("triage", {}), actor,
                )
        return {"error": "Could not resume run", "run_id": existing_run_id}

    # ── 2. Create Run ──
    run_id = str(uuid.uuid4())
    run = Run(id=run_id, ticket_id=ticket_id, status="RUNNING")
    db.add(run)
    db.commit()

    # ── 3. Check halt ──
    db_ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if db_ticket and db_ticket.status == "HUMAN_TAKEOVER":
        return _handover(db, run_id, ticket_id, "halted", "Automation halted by human")

    # ── 4. Triage (AI classification) ──
    try:
        from app.agents.intake_triage_agent import triage_ticket
        triage = triage_ticket(ticket, case_id=ticket_id, run_id=run_id)
    except Exception as exc:
        logger.error("Triage failed: %s", exc)
        return _handover(db, run_id, ticket_id, "triage_failed", f"Triage error: {exc}")

    _record_step(db, run_id, "triage", "intake_triage", triage,
                 tokens=triage.get("tokens", 0), latency_ms=triage.get("duration_ms", 0))

    category = str(triage.get("category", "policy")).lower()
    # strip enum prefix if present (e.g. "TicketCategory.LEAVE" → "leave")
    if "." in category:
        category = category.split(".")[-1].lower()

    priority = triage.get("priority", "medium")
    confidence = float(triage.get("confidence", 0.7))
    intent = str(triage.get("intent", "general_inquiry")).lower()

    # ── 5. Apply classification ──
    if db_ticket:
        db_ticket.category = category
        db_ticket.priority = priority
        db_ticket.status = "TRIAGED"
        db.commit()

    # ── 6. Safety gates ──
    reasoning_lower = str(triage.get("reasoning", "")).lower()
    if "injection" in reasoning_lower:
        return _handover(db, run_id, ticket_id, "injection_blocked",
                         "Request blocked: potential prompt injection")

    if confidence < 0.50:
        return _handover(db, run_id, ticket_id, "low_confidence",
                         f"AI confidence {confidence:.0%} too low — routing to human")

    logger.info("Triage ticket=%s category=%s intent=%s confidence=%.2f",
                ticket_id, category, intent, confidence)

    # ── 7. Route by category/intent ──

    # Policy-gated: agent decides whether to auto-approve or escalate
    if intent == "leave_request" or category == "leave":
        return _policy_gate_leave(db, run_id, ticket, actor, "leave_request", triage)

    if intent == "access_vpn" or (category == "access" and "vpn" in f"{ticket.get('title','')} {ticket.get('description','')}".lower()):
        return _policy_gate_access(db, run_id, ticket, actor, "access_vpn", triage)

    # Always-human: high-stakes actions
    if intent in ALWAYS_HUMAN or category in {"salary", "grievance", "compliance", "relocation"}:
        action = intent if intent in ALWAYS_HUMAN else {
            "salary": "salary_change", "grievance": "grievance",
            "compliance": "data_access", "relocation": "relocation",
        }.get(category, "salary_change")
        return _always_human_approval(db, run_id, ticket, actor, action, triage)

    # Autonomous resolution
    if intent in AUTONOMOUS or category == "access":
        workflow_type = "password_reset" if "password" in intent or "reset" in intent else "employment_letter"
        return _autonomous_resolution(db, run_id, ticket, workflow_type, triage)

    # Policy answer
    if intent == "answer" or category in {"policy", "benefits"}:
        return _policy_answer(db, run_id, ticket, triage)

    # Onboarding
    if intent == "onboarding" or category == "onboarding":
        return _autonomous_resolution(db, run_id, ticket, "onboarding", triage)

    # Task decomposition
    if intent == "decompose":
        return _task_decomposition(db, run_id, ticket, triage)

    return _handover(db, run_id, ticket_id, "unrecognized",
                     f"Could not route action '{intent}' — assigned to HR")


def resume_case_after_approval(db: Session, ticket_id: str, approver_id: str) -> Dict[str, Any]:
    from db.Models import Run, Ticket
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return {"error": "Ticket not found"}

    paused_run = (
        db.query(Run)
        .filter(Run.ticket_id == ticket_id, Run.status == "PAUSED")
        .order_by(Run.started_at.desc())
        .first()
    )
    if not paused_run:
        return {"error": "No paused run found for this ticket"}

    ticket_dict = {
        "id": ticket.id, "title": ticket.title,
        "description": ticket.description or "",
        "category": ticket.category, "priority": ticket.priority,
        "owner": ticket.owner,
    }
    return run_case(db, ticket_dict, actor=approver_id, existing_run_id=paused_run.id)
