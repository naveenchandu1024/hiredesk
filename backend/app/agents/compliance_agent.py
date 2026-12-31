"""Compliance Agent — regulatory checks, audit queries, and legal compliance."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

COMPLIANCE_AREAS = {
    "gdpr": "Data protection and privacy per EU GDPR. DPO: dpo@company.com",
    "hipaa": "Health information handled per HIPAA guidelines where applicable.",
    "sox": "Financial controls and reporting per SOX compliance.",
    "workplace_safety": "OSHA guidelines. Report hazards to safety@company.com",
    "anti_harassment": "Zero-tolerance policy. Report to HR or ethics hotline.",
    "equal_opportunity": "Equal employment opportunity. No discrimination in hiring or promotion.",
    "whistleblower": "Protected disclosures. Anonymous hotline: 1-800-ETHICS",
    "export_controls": "Technology export per EAR/ITAR regulations.",
}

SYSTEM_PROMPT = (
    "You are a Compliance Agent handling regulatory, audit, and legal compliance queries.\n"
    "Return ONLY valid JSON with keys: compliance_areas, recommendation, escalate_to_hr, summary, needs_approval.\n"
    "recommendation: approve | needs_review | escalate"
)


def process_compliance_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_SONNET
        client = get_ai_client()
        compliance_ctx = "\n".join(f"- {k}: {v}" for k, v in COMPLIANCE_AREAS.items())
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Compliance areas:\n{compliance_ctx}\n\nQuery: {ticket.get('title','')} — {ticket.get('description','')}",
            model=MODEL_SONNET,
            metadata={"agent_name": "compliance", "case_id": case_id, "ticket_type": "compliance"},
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
        logger.warning("Portkey compliance failed: %s", e)

    matched = []
    for key, desc in COMPLIANCE_AREAS.items():
        if any(w in combined for w in key.replace("_", " ").split()):
            matched.append(f"{key}: {desc}")

    is_sensitive = any(w in combined for w in ["harassment", "discrimination", "whistleblower", "investigation"])

    if is_sensitive:
        return {
            "status": "success", "ticket_id": case_id,
            "compliance_areas": matched,
            "recommendation": "escalate",
            "escalate_to_hr": True,
            "summary": "Sensitive compliance matter detected. Escalating to HR and Legal for confidential handling.",
            "needs_approval": True,
            "model": "rule-based",
        }

    return {
        "status": "success", "ticket_id": case_id,
        "compliance_areas": matched if matched else ["general"],
        "recommendation": "approve" if matched else "needs_review",
        "escalate_to_hr": False,
        "summary": f"Compliance query matched {len(matched)} area(s)." if matched else "Forwarded to compliance team.",
        "needs_approval": False,
        "model": "rule-based",
    }
