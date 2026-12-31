"""Access Agent — handles system access and permission requests."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

SYSTEM_RESOURCES = ["email", "vpn", "github", "jira", "confluence", "slack", "salesforce", "aws", "gcp"]

SYSTEM_PROMPT = (
    "You are an Access Agent handling system access and permission requests.\n"
    "Return ONLY valid JSON with keys: systems, request_type, security_level, recommendation, summary.\n"
    "request_type: new_access | revoke | modify\n"
    "security_level: low | medium | high\n"
    "recommendation: auto_approve | manager_approval | security_review | deny"
)


def process_access_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
        client = get_ai_client()
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Process: {ticket.get('title','')} — {ticket.get('description','')}\nAvailable systems: {', '.join(SYSTEM_RESOURCES)}",
            model=MODEL_HAIKU,
            metadata={"agent_name": "access", "case_id": case_id, "ticket_type": "access"},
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
        logger.warning("Portkey access failed: %s", e)

    detected_systems = [s for s in SYSTEM_RESOURCES if s in combined]
    is_revoke = any(w in combined for w in ["revoke", "remove", "disable"])
    high_security = any(s in detected_systems for s in ["aws", "gcp", "salesforce"])

    return {
        "status": "success", "ticket_id": case_id,
        "systems": detected_systems or ["general"],
        "request_type": "revoke" if is_revoke else "new_access",
        "security_level": "high" if high_security else "medium",
        "recommendation": "security_review" if high_security else "manager_approval",
        "summary": f"{'Revoke' if is_revoke else 'Grant'} access to {', '.join(detected_systems) or 'requested systems'}.",
        "model": "rule-based",
    }


def grant_access(employee_id: str, system: str) -> Dict[str, Any]:
    if system not in SYSTEM_RESOURCES:
        return {"status": "error", "error": f"Unknown system: {system}"}
    return {"status": "success", "employee_id": employee_id, "system": system, "access_granted": True}


def revoke_access(employee_id: str, system: str) -> Dict[str, Any]:
    if system not in SYSTEM_RESOURCES:
        return {"status": "error", "error": f"Unknown system: {system}"}
    return {"status": "success", "employee_id": employee_id, "system": system, "access_revoked": True}
