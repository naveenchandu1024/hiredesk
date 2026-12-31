"""Benefits Agent — handles health insurance, perks, and wellness queries."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

BENEFITS_CATALOG = {
    "health_insurance": "Comprehensive medical, dental, and vision coverage. Family plan available.",
    "life_insurance": "2x annual salary, additional voluntary coverage available.",
    "retirement_401k": "Company matches up to 6% of salary. Vesting over 3 years.",
    "wellness": "Annual $500 wellness stipend (gym, mental health, ergonomic equipment).",
    "education": "Up to $5,000/year for professional development and certifications.",
    "commuter": "Pre-tax commuter benefits up to $300/month.",
    "parental_leave": "16 weeks paid parental leave for primary caregiver, 8 weeks for secondary.",
    "employee_discount": "15% discount on company products and partner services.",
}

SYSTEM_PROMPT = (
    "You are a Benefits Agent handling employee benefit inquiries.\n"
    "Return ONLY valid JSON with keys: benefits_found, recommendation, summary, needs_approval.\n"
    "recommendation: approve | needs_review | deny"
)


def process_benefits_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
        client = get_ai_client()
        benefits_ctx = "\n".join(f"- {k}: {v}" for k, v in BENEFITS_CATALOG.items())
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Benefits catalog:\n{benefits_ctx}\n\nQuery: {ticket.get('title','')} — {ticket.get('description','')}",
            model=MODEL_HAIKU,
            metadata={"agent_name": "benefits", "case_id": case_id, "ticket_type": "benefits"},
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
        logger.warning("Portkey benefits failed: %s", e)

    matched = []
    for key, desc in BENEFITS_CATALOG.items():
        if any(w in combined for w in key.replace("_", " ").split()):
            matched.append(f"{key}: {desc}")

    if matched:
        return {
            "status": "success", "ticket_id": case_id,
            "benefits_found": matched,
            "recommendation": "approve",
            "summary": f"Found {len(matched)} matching benefit(s): {'; '.join(matched)}",
            "needs_approval": False,
            "model": "rule-based",
        }

    return {
        "status": "success", "ticket_id": case_id,
        "benefits_found": [],
        "recommendation": "needs_review",
        "summary": "Benefits inquiry forwarded to HR Benefits team for detailed response.",
        "needs_approval": False,
        "model": "rule-based",
    }
