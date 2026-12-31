"""Grievance Agent — handles complaints, disputes, and escalation."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a Grievance Agent handling workplace complaints with confidentiality.\n"
    "Return ONLY valid JSON with keys: grievance_type, recommendation, escalate_to_hr, summary, needs_approval.\n"
    "grievance_type: urgent_safety | interpersonal | general\n"
    "recommendation: escalate | needs_review"
)


def process_grievance(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_SONNET
        client = get_ai_client()
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Grievance: {ticket.get('title','')} — {ticket.get('description','')}",
            model=MODEL_SONNET,
            metadata={"agent_name": "grievance", "case_id": case_id, "ticket_type": "grievance"},
            max_tokens=1024,
        )
        response_text = ai_result.get("response_text", "")
        if response_text and ai_result.get("model_used") != "fallback-rule-based":
            result = json.loads(response_text)
            return {
                "status": "success", "ticket_id": case_id, **result,
                "model": ai_result.get("model_used", "claude-sonnet"),
                "tokens": ai_result.get("total_tokens", 0),
                "cost": ai_result.get("estimated_cost", 0.0),
            }
    except Exception as e:
        logger.warning("Portkey grievance failed: %s", e)

    is_urgent = any(w in combined for w in ["harassment", "threat", "assault", "safety", "retaliation"])
    is_interpersonal = any(w in combined for w in ["conflict", "dispute", "manager", "colleague", "team"])

    if is_urgent:
        return {
            "status": "success", "ticket_id": case_id,
            "grievance_type": "urgent_safety",
            "recommendation": "escalate",
            "escalate_to_hr": True,
            "summary": "Urgent grievance involving safety/harassment. Immediate HR intervention required. Case flagged as confidential.",
            "needs_approval": True,
            "model": "rule-based",
        }

    if is_interpersonal:
        return {
            "status": "success", "ticket_id": case_id,
            "grievance_type": "interpersonal",
            "recommendation": "needs_review",
            "escalate_to_hr": True,
            "summary": "Interpersonal grievance logged. HR will schedule mediation within 48 hours.",
            "needs_approval": False,
            "model": "rule-based",
        }

    return {
        "status": "success", "ticket_id": case_id,
        "grievance_type": "general",
        "recommendation": "needs_review",
        "escalate_to_hr": True,
        "summary": "Grievance recorded. HR representative will be assigned within 24 hours for follow-up.",
        "needs_approval": False,
        "model": "rule-based",
    }
