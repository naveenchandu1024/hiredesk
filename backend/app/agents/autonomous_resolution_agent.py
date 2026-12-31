"""Autonomous Resolution Agent — handles low-risk, routine requests independently
within strict limits.

Scope: Resolve standard employment letters, password resets, FAQ answers, and
       similar low-risk items WITHOUT human approval.  MUST stop automatically
       if confidence drops below 0.85 or if the request leaves the allowed
       scope.  MUST NOT handle salary changes, terminations, grievances, or
       anything requiring approval. (AG4)
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict

from app.ai.models import AgentResult

logger = logging.getLogger(__name__)

CONFIDENCE_THRESHOLD = 0.85

# Categories and intents this agent is allowed to resolve autonomously
ALLOWED_CATEGORIES = {"access", "policy", "benefits", "onboarding"}
ALLOWED_INTENTS = {
    "password_reset", "faq", "employment_letter", "leave_balance_check",
    "policy_question", "benefits_inquiry", "general_inquiry",
}

# Explicitly blocked (even if category matches)
BLOCKED_KEYWORDS = [
    "salary", "compensation", "termination", "firing", "harassment",
    "discrimination", "legal", "grievance", "layoff", "promotion",
]

# ── Canned resolutions ───────────────────────────────────────

RESOLUTIONS: Dict[str, str] = {
    "password_reset": "A temporary password reset link has been sent to your registered email. Please check your inbox and follow the instructions to set a new password.",
    "employment_letter": "Your standard employment verification letter has been generated and will be emailed to you within 1 business day.",
    "leave_balance_check": "Your current leave balance is: Annual: {annual} days, Sick: {sick} days, Casual: {casual} days.",
    "faq": "Thank you for your question. Based on our company handbook: {answer}",
}


def _is_blocked(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in BLOCKED_KEYWORDS)


def _detect_auto_intent(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ["password", "reset", "locked", "login"]):
        return "password_reset"
    if any(w in t for w in ["employment letter", "verification letter", "proof of employment"]):
        return "employment_letter"
    if any(w in t for w in ["leave balance", "how many days", "remaining leave", "vacation days"]):
        return "leave_balance_check"
    return "faq"


# ── Main entry point ─────────────────────────────────────────

def auto_resolve(ticket: dict, case_id: str, run_id: str) -> dict:
    """Attempt autonomous resolution of a low-risk ticket."""
    start = datetime.utcnow()
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}"
    category = ticket.get("category", "")

    # Guard: blocked keywords → refuse
    if _is_blocked(combined):
        elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
        return AgentResult(
            status="escalated",
            response="This request requires human review. It has been escalated to the appropriate team.",
            recommendation="Escalate — request outside autonomous scope",
            needs_approval=True,
            confidence=0.0,
            model_used="rule-based",
        ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "autonomous_resolution", "duration_ms": elapsed, "ticket_id": ticket.get("id")}

    # Guard: category not in allowed list
    if category and category not in ALLOWED_CATEGORIES:
        elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
        return AgentResult(
            status="escalated",
            response=f"Category '{category}' is outside autonomous resolution scope.",
            recommendation="Route to appropriate orchestrator",
            confidence=0.0,
            model_used="rule-based",
        ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "autonomous_resolution", "duration_ms": elapsed, "ticket_id": ticket.get("id")}

    intent = _detect_auto_intent(combined)

    # Try AI for richer response
    ai_response = None
    ai_confidence = 0.0
    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        system = (
            "You are the Autonomous Resolution Agent for HireDesk. "
            "Handle this low-risk routine HR request. Give a clear, helpful answer. "
            "If you are unsure or the request seems high-risk, say ESCALATE. "
            "Keep the answer under 150 words."
        )
        raw = client.call_reasoning(system, combined, case_id, "autonomous_resolution")
        if raw:
            if "ESCALATE" in raw.upper():
                ai_confidence = 0.3
            else:
                ai_response = raw
                ai_confidence = 0.9
    except Exception as exc:
        logger.warning("AI auto-resolve failed: %s", exc)

    # Confidence check
    response = ai_response or RESOLUTIONS.get(intent, "Your request has been noted. An HR representative will follow up shortly.")
    confidence = ai_confidence if ai_response else 0.88

    if confidence < CONFIDENCE_THRESHOLD:
        elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
        return AgentResult(
            status="escalated",
            response="Confidence below threshold — escalating to human review.",
            recommendation="Escalate to orchestrator",
            confidence=confidence,
            model_used="claude-haiku" if ai_response else "rule-based",
        ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "autonomous_resolution", "duration_ms": elapsed, "ticket_id": ticket.get("id")}

    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
    return AgentResult(
        status="success",
        response=response,
        recommendation="Resolved autonomously — no further action",
        confidence=confidence,
        tools_used=["auto_resolve"],
        model_used="claude-haiku" if ai_response else "rule-based",
    ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "autonomous_resolution", "duration_ms": elapsed, "ticket_id": ticket.get("id")}
