"""Triage Agent — classifies, prioritizes, and routes incoming tickets.

Orchestrator 1 in the 2-orchestrator architecture.
Uses Claude via Portkey when available; falls back to keyword rules.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

CATEGORIES = ["salary", "leave", "policy", "access", "benefits", "onboarding", "compliance", "grievance"]

KEYWORD_MAP: Dict[str, list] = {
    "salary":     ["salary", "pay", "bonus", "compensation", "increment", "payroll", "deduction", "payslip"],
    "leave":      ["leave", "vacation", "sick", "day off", "time off", "pto", "absence", "holiday"],
    "policy":     ["policy", "rule", "guideline", "procedure", "code of conduct", "handbook"],
    "access":     ["access", "permission", "login", "password", "vpn", "account", "system", "it"],
    "benefits":   ["benefit", "insurance", "health", "dental", "vision", "wellness", "perk", "gym"],
    "onboarding": ["onboarding", "new joiner", "induction", "orientation", "first day", "welcome"],
    "compliance": ["compliance", "audit", "regulation", "legal", "gdpr", "hipaa", "investigation"],
    "grievance":  ["grievance", "complaint", "harassment", "discrimination", "dispute", "conflict", "whistleblower"],
}

SENSITIVITY_KEYWORDS = ["harassment", "discrimination", "whistleblower", "legal", "termination", "layoff"]


def _classify_by_keywords(text: str) -> str:
    text_lower = text.lower()
    scores: Dict[str, int] = {c: 0 for c in CATEGORIES}
    for cat, kws in KEYWORD_MAP.items():
        for kw in kws:
            if kw in text_lower:
                scores[cat] += 1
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


class TriageAgent:
    """Triage Orchestrator — classifies and routes tickets."""

    def __init__(self):
        self.name = "triage"
        self.model_name = "claude-haiku-3-5"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title', '')} {ticket_data.get('description', '')}"

        try:
            from app.ai.portkey_client import get_ai_client
            client = get_ai_client()
            case_id = ticket_data.get("id", "unknown")
            ai_result = client.call_triage(combined, case_id)
            response_text = ai_result.get("response_text", "")
            if response_text and ai_result.get("model_used") != "fallback-rule-based":
                result = json.loads(response_text)
                return {
                    "status": "success",
                    "ticket_id": ticket_data.get("id"),
                    "recommended_category": result.get("category", "policy"),
                    "priority": result.get("priority", "medium"),
                    "sensitive": result.get("sensitivity", "low") in ("high", "critical"),
                    "reasoning": result.get("reasoning", ""),
                    "model": ai_result.get("model_used", "claude-haiku"),
                }
        except Exception as e:
            logger.warning("Portkey triage failed, falling back to rules: %s", e)

        category = _classify_by_keywords(combined)
        priority = _assess_priority(combined)
        sensitive = _detect_sensitivity(combined)

        return {
            "status": "success",
            "ticket_id": ticket_data.get("id"),
            "recommended_category": category,
            "priority": priority,
            "sensitive": sensitive,
            "reasoning": f"Keyword-based classification -> {category}",
            "model": "rule-based",
        }


def get_triage_agent() -> TriageAgent:
    return TriageAgent()
