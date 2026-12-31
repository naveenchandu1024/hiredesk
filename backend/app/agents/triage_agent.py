"""Triage Orchestrator — classifies, prioritizes, and routes incoming tickets.

This is Orchestrator 1 in the 2-orchestrator architecture.
Uses Claude via Portkey AI Gateway; falls back to keyword rules when unavailable.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

CATEGORIES = [
    "salary", "leave", "policy", "access",
    "benefits", "onboarding", "compliance", "grievance", "relocation",
]

KEYWORD_MAP: Dict[str, list] = {
    "salary":      ["salary", "pay", "bonus", "compensation", "increment", "payroll", "deduction", "payslip", "wage", "deposited", "bank account", "not paid", "reimbursement"],
    "leave":       ["leave", "vacation", "sick", "day off", "time off", "pto", "absence", "holiday"],
    "policy":      ["policy", "rule", "guideline", "procedure", "code of conduct", "handbook", "remote work"],
    "access":      ["login", "password", "vpn", "locked out", "cannot login", "403", "forbidden", "reset password"],
    "benefits":    ["benefit", "insurance", "health", "dental", "vision", "wellness", "perk", "gym", "spouse", "enrollment"],
    "onboarding":  ["onboarding", "new joiner", "induction", "orientation", "first day", "welcome", "new employee", "new hire", "starting monday", "new team member"],
    "compliance":  ["compliance", "audit", "regulation", "legal", "gdpr", "hipaa", "investigation", "data subject", "data request", "privacy", "data protection"],
    "grievance":   ["grievance", "complaint", "harassment", "discrimination", "dispute", "conflict", "whistleblower", "inappropriate", "hostile", "bully"],
    "relocation":  ["relocation", "relocate", "transfer", "move city", "move office", "new location", "shifting", "moving expenses", "relocation package", "city transfer"],
}

KEYWORD_WEIGHTS: Dict[str, Dict[str, int]] = {
    "salary": {"salary": 3, "payroll": 3, "deposited": 3, "payslip": 3, "bank account": 3, "not paid": 3},
    "compliance": {"gdpr": 5, "data subject": 5, "data request": 4, "data protection": 4, "hipaa": 5, "compliance": 3},
    "onboarding": {"onboarding": 5, "new employee": 4, "new hire": 4, "new joiner": 4, "first day": 3, "new team member": 4, "starting monday": 3},
    "grievance": {"harassment": 5, "discrimination": 5, "grievance": 4, "whistleblower": 5, "hostile": 4, "inappropriate": 3},
}

SENSITIVITY_KEYWORDS = ["harassment", "discrimination", "whistleblower", "legal", "termination", "layoff"]


def _classify_by_keywords(text: str) -> str:
    text_lower = text.lower()
    scores: Dict[str, int] = {c: 0 for c in CATEGORIES}
    for cat, kws in KEYWORD_MAP.items():
        weights = KEYWORD_WEIGHTS.get(cat, {})
        for kw in kws:
            if kw in text_lower:
                scores[cat] += weights.get(kw, 1)
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "policy"


def _assess_priority(text: str) -> str:
    text_lower = text.lower()
    if any(w in text_lower for w in ["urgent", "emergency", "asap", "critical", "immediately"]):
        return "urgent"
    if any(w in text_lower for w in ["important", "soon", "high"]):
        return "high"
    if any(w in text_lower for w in ["when possible", "low", "minor"]):
        return "low"
    return "medium"


def _detect_sensitivity(text: str) -> bool:
    return any(kw in text.lower() for kw in SENSITIVITY_KEYWORDS)


def triage_ticket(ticket: Dict[str, Any]) -> Dict[str, Any]:
    """Triage a ticket — uses Claude via Portkey when available, keyword rules otherwise."""
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}"

    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        case_id = ticket.get("id", "unknown")

        ai_result = client.call_triage(
            f"Title: {ticket.get('title', '')}\nDescription: {ticket.get('description', '')}",
            case_id,
        )
        # Use pre-parsed field first (handles markdown-wrapped JSON automatically)
        result = ai_result.get("parsed")
        if not result and ai_result.get("model_used") != "fallback-rule-based":
            import re as _re
            raw = ai_result.get("response_text", "")
            clean = _re.sub(r"```(?:json)?", "", raw).strip().strip("`")
            try:
                result = json.loads(clean)
            except (json.JSONDecodeError, ValueError):
                pass
        if result and isinstance(result, dict) and "category" in result:
            return {
                "status": "success",
                "ticket_id": ticket.get("id"),
                "category": result.get("category", "policy"),
                "priority": result.get("priority", "medium"),
                "sensitive": result.get("sensitivity", "low") in ("high", "critical"),
                "reasoning": result.get("reasoning", ""),
                "model": ai_result.get("model_used", "claude-haiku"),
                "tokens": ai_result.get("total_tokens", 0),
                "cost": ai_result.get("estimated_cost", 0.0),
            }
    except Exception as e:
        logger.warning("Portkey triage failed, falling back to rules: %s", e)

    category = _classify_by_keywords(combined)
    priority = _assess_priority(combined)
    sensitive = _detect_sensitivity(combined)

    return {
        "status": "success",
        "ticket_id": ticket.get("id"),
        "category": category,
        "priority": priority,
        "sensitive": sensitive,
        "reasoning": f"Keyword-based classification -> {category}",
        "model": "rule-based",
        "tokens": 0,
        "cost": 0.0,
    }


def batch_triage(tickets: list) -> list:
    return [triage_ticket(t) for t in tickets]
