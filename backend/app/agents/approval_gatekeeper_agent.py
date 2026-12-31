"""Approval Gatekeeper Agent — pauses sensitive actions so a human manager
or HR officer can approve, reject or send them back.

Scope: Determine whether an agent's proposed action requires human approval.
       Block execution of salary adjustments, terminations, data-access
       requests and other high-impact actions until a qualified approver
       signs off.  MUST enforce self-approval prevention (AR1):  the
       requester can never approve their own request. (AG3, AR1)
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict

from app.ai.models import AgentResult, ApprovalCheck

logger = logging.getLogger(__name__)

# ── Rules: which actions need approval ───────────────────────

APPROVAL_RULES: Dict[str, Dict[str, Any]] = {
    "salary_change":    {"approver_role": "hr",      "risk": "high",     "reason": "Salary changes require HR approval"},
    "salary_inquiry":   {"approver_role": None,       "risk": "low",      "reason": "Informational — no approval needed"},
    "bonus_request":    {"approver_role": "manager",  "risk": "high",     "reason": "Bonus requests need manager approval"},
    "termination":      {"approver_role": "hr",       "risk": "critical", "reason": "Terminations require senior HR approval"},
    "data_access":      {"approver_role": "hr",       "risk": "high",     "reason": "Data access under GDPR requires HR sign-off"},
    "leave_request":    {"approver_role": "manager",  "risk": "medium",   "reason": "Leave requests need manager approval"},
    "grievance":        {"approver_role": "hr",       "risk": "critical", "reason": "Grievances require confidential HR handling"},
    "access_vpn":       {"approver_role": "manager",  "risk": "medium",   "reason": "VPN access requires manager approval"},
    "access_admin":     {"approver_role": "hr",       "risk": "high",     "reason": "Admin access requires security review"},
    "promotion":        {"approver_role": "hr",       "risk": "high",     "reason": "Promotions require HR and management approval"},
    "offboarding":      {"approver_role": "hr",       "risk": "high",     "reason": "Offboarding process must be HR-approved"},
}

# Actions that NEVER need approval
AUTO_APPROVE = {"password_reset", "faq", "employment_letter", "policy_question", "benefits_inquiry", "leave_balance_check"}


def _classify_action(ticket: dict, agent_result: dict) -> str:
    """Determine the action type from the ticket and agent result."""
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')} {agent_result.get('recommendation', '')}".lower()

    if any(w in combined for w in ["terminat", "firing", "layoff"]):
        return "termination"
    if any(w in combined for w in ["salary change", "salary adjust", "raise", "increment", "promotion"]):
        return "salary_change"
    if any(w in combined for w in ["bonus"]):
        return "bonus_request"
    if any(w in combined for w in ["gdpr", "data access", "data subject", "data request"]):
        return "data_access"
    if any(w in combined for w in ["grievance", "complaint", "harassment"]):
        return "grievance"
    if any(w in combined for w in ["vpn", "remote access"]):
        return "access_vpn"
    if any(w in combined for w in ["admin access", "security"]):
        return "access_admin"
    if any(w in combined for w in ["leave request", "time off", "vacation"]):
        return "leave_request"
    if any(w in combined for w in ["offboard", "last day"]):
        return "offboarding"
    if any(w in combined for w in ["promot"]):
        return "promotion"
    return "salary_inquiry"


# ── Main entry point ─────────────────────────────────────────

def check_approval_needed(ticket: dict, agent_result: dict, case_id: str, run_id: str) -> dict:
    """Determine if the proposed action needs human approval."""
    start = datetime.utcnow()
    action_type = _classify_action(ticket, agent_result)

    # Auto-approve safe actions
    if action_type in AUTO_APPROVE:
        elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
        check = ApprovalCheck(
            requires_approval=False,
            approval_type=action_type,
            reason="Low-risk action — auto-approved",
            risk_level="low",
        )
        return {**check.model_dump(), "case_id": case_id, "run_id": run_id, "agent": "approval_gatekeeper", "duration_ms": elapsed, "ticket_id": ticket.get("id")}

    rule = APPROVAL_RULES.get(action_type, {"approver_role": "hr", "risk": "medium", "reason": "Default: requires HR review"})
    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)

    check = ApprovalCheck(
        requires_approval=rule["approver_role"] is not None,
        approval_type=action_type,
        reason=rule["reason"],
        approver_role=rule.get("approver_role") or "",
        risk_level=rule["risk"],
    )
    return {**check.model_dump(), "case_id": case_id, "run_id": run_id, "agent": "approval_gatekeeper", "duration_ms": elapsed, "ticket_id": ticket.get("id")}


def validate_approver(requester_id: str, approver_id: str) -> dict:
    """Enforce self-approval prevention (AR1)."""
    if requester_id == approver_id:
        return {
            "valid": False,
            "reason": "Self-approval is forbidden — a different authorized person must approve this action.",
        }
    return {"valid": True, "reason": "Approver is authorized"}
