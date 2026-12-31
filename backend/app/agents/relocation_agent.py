"""Relocation Agent — handles employee relocation and office transfer requests.

Routing: always goes to HR for approval (relocation is in ALWAYS_HUMAN set).
Agent provides eligibility check + package details + AI recommendation.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

RELOCATION_POLICY = {
    "eligibility": "Minimum 1 year of continuous employment required. Must have manager pre-approval.",
    "package_standard": "Covers: moving costs (up to $3,000), temporary housing (up to 60 days), travel allowance ($500).",
    "package_executive": "For senior roles: full moving costs, 90-day housing, school search assistance, $2,000 travel.",
    "finance_approval": "Packages over $5,000 require Finance sign-off in addition to HR approval.",
    "timeline": "Relocation requests must be submitted at least 30 days before the intended move date.",
    "international": "International transfers require additional Legal and Immigration review (8-12 weeks processing).",
    "denial_conditions": "Requests denied if: tenure < 1 year, role not approved for transfer, or budget constraints.",
}

SYSTEM_PROMPT = (
    "You are an HR Relocation Agent. Assess the employee's relocation request against company policy.\n"
    "Return ONLY valid JSON with keys:\n"
    "  eligible (bool), package_tier (standard|executive|not_applicable),\n"
    "  estimated_cost (string), recommendation (approve|needs_hr_review|deny),\n"
    "  reason (string), required_approvers (list of roles),\n"
    "  next_steps (list of strings), policy_citation (string)"
)


def process_relocation_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    case_id = ticket.get("id", "unknown")
    text = f"{ticket.get('title', '')} {ticket.get('description', '')}".lower()

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_SONNET
        client = get_ai_client()
        policy_ctx = "\n".join(f"- {k}: {v}" for k, v in RELOCATION_POLICY.items())
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Relocation Policy:\n{policy_ctx}\n\nEmployee request: {ticket.get('title', '')} — {ticket.get('description', '')}",
            model=MODEL_SONNET,
            metadata={"agent_name": "relocation", "case_id": case_id, "ticket_type": "relocation"},
            max_tokens=768,
        )
        if ai_result.get("ok") and ai_result.get("parsed"):
            parsed = ai_result["parsed"]
            return {
                "status": "success",
                "ticket_id": case_id,
                "eligible": parsed.get("eligible", False),
                "package_tier": parsed.get("package_tier", "standard"),
                "estimated_cost": parsed.get("estimated_cost", "To be assessed"),
                "recommendation": parsed.get("recommendation", "needs_hr_review"),
                "summary": parsed.get("reason", "Relocation request requires HR review."),
                "required_approvers": parsed.get("required_approvers", ["manager", "hr"]),
                "next_steps": parsed.get("next_steps", ["Manager approval", "HR review", "Finance sign-off if >$5,000"]),
                "policy_citation": parsed.get("policy_citation", "Relocation Policy v1.0"),
                "needs_approval": True,
                "escalate_to_hr": True,
                "model": ai_result.get("model_used", MODEL_SONNET),
                "tokens": ai_result.get("total_tokens", 0),
            }
    except Exception as e:
        logger.warning("Portkey relocation agent failed: %s", e)

    # Rule-based fallback
    is_international = any(w in text for w in ["international", "overseas", "abroad", "visa", "country"])
    is_executive = any(w in text for w in ["director", "vp", "executive", "senior", "head of"])

    return {
        "status": "success",
        "ticket_id": case_id,
        "eligible": True,
        "package_tier": "executive" if is_executive else "standard",
        "estimated_cost": "$4,000–$8,000" if is_executive else "$2,500–$4,000",
        "recommendation": "needs_hr_review",
        "summary": (
            "International relocation requires Legal and Immigration review (8–12 weeks)."
            if is_international else
            "Relocation request forwarded to HR for eligibility check and package assessment."
        ),
        "required_approvers": ["manager", "hr", "legal"] if is_international else ["manager", "hr"],
        "next_steps": [
            "Manager pre-approval",
            "HR eligibility review",
            "Finance sign-off (if package >$5,000)",
            "Legal/Immigration review" if is_international else "Moving vendor coordination",
        ],
        "policy_citation": "Relocation Policy v1.0",
        "needs_approval": True,
        "escalate_to_hr": True,
        "model": "rule-based",
    }
