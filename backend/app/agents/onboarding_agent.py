"""Onboarding Agent — handles new joiner setup, orientation, and induction tasks."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

ONBOARDING_CHECKLIST = [
    "IT account creation (email, Slack, VPN)",
    "Badge and building access",
    "Assign buddy/mentor",
    "Schedule orientation session",
    "Distribute employee handbook",
    "Set up payroll and direct deposit",
    "Enroll in benefits (health, dental, vision)",
    "Assign equipment (laptop, monitor, peripherals)",
    "Manager introduction meeting",
    "Complete compliance training modules",
]

SYSTEM_PROMPT = (
    "You are an Onboarding Agent handling new employee setup and orientation.\n"
    "Return ONLY valid JSON with keys: checklist, recommendation, summary, needs_approval.\n"
    "recommendation: approve | needs_review"
)


def process_onboarding_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
        client = get_ai_client()
        checklist_ctx = "\n".join(f"- {item}" for item in ONBOARDING_CHECKLIST)
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Onboarding checklist:\n{checklist_ctx}\n\nRequest: {ticket.get('title','')} — {ticket.get('description','')}",
            model=MODEL_HAIKU,
            metadata={"agent_name": "onboarding", "case_id": case_id, "ticket_type": "onboarding"},
            max_tokens=512,
        )
        response_text = ai_result.get("response_text", "")
        if response_text and ai_result.get("model_used") != "fallback-rule-based":
            result = json.loads(response_text)
            return {
                "status": "success", "ticket_id": case_id, **result,
                "model": ai_result.get("model_used", "claude-haiku"),
                "tokens": ai_result.get("total_tokens", 0),
                "cost": ai_result.get("estimated_cost", 0.0),
            }
    except Exception as e:
        logger.warning("Portkey onboarding failed: %s", e)

    relevant = []
    for item in ONBOARDING_CHECKLIST:
        if any(w in combined for w in item.lower().split()[:3]):
            relevant.append(item)

    if not relevant:
        relevant = ONBOARDING_CHECKLIST[:5]

    return {
        "status": "success", "ticket_id": case_id,
        "checklist": relevant,
        "recommendation": "approve",
        "summary": f"Onboarding checklist prepared with {len(relevant)} items. Coordinator notified.",
        "needs_approval": False,
        "model": "rule-based",
    }
