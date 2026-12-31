"""Intake & Triage Agent — classifies incoming tickets by category, priority,
sensitivity and intent.

Scope: Read the raw ticket text from chat or web-form and produce a structured
       TriageResult. This agent MUST NOT promise resolutions, timelines or
       outcomes.  It MUST hand the ticket to an orchestrator for further action.

Uses Haiku via Portkey for fast classification; falls back to keyword rules
when the AI gateway is unreachable. (IT1, AG1)
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict

from app.ai.models import (
    AgentResult,
    TriageResult,
    TraceStep,
    TicketCategory,
    Priority,
    Sensitivity,
)

logger = logging.getLogger(__name__)

# ── Keyword tables (fallback) ────────────────────────────────

KEYWORD_MAP: Dict[str, list] = {
    "salary":     ["salary", "pay", "bonus", "compensation", "payroll", "deduction", "payslip", "wage", "deposited", "bank account"],
    "leave":      ["leave", "vacation", "sick", "day off", "time off", "pto", "absence", "holiday"],
    "policy":     ["policy", "rule", "guideline", "procedure", "code of conduct", "handbook", "remote work"],
    "access":     ["login", "password", "vpn", "locked out", "cannot login", "403", "forbidden", "reset password"],
    "benefits":   ["benefit", "insurance", "health", "dental", "vision", "wellness", "gym", "spouse", "enrollment"],
    "onboarding": ["onboarding", "new joiner", "orientation", "first day", "new employee", "new hire", "new team member"],
    "compliance": ["compliance", "audit", "regulation", "legal", "gdpr", "hipaa", "data subject", "data request", "data protection"],
    "grievance":  ["grievance", "complaint", "harassment", "discrimination", "dispute", "conflict", "whistleblower", "hostile"],
}

KEYWORD_WEIGHTS: Dict[str, Dict[str, int]] = {
    "salary":     {"salary": 3, "payroll": 3, "deposited": 3, "payslip": 3, "bank account": 3},
    "compliance": {"gdpr": 5, "data subject": 5, "data request": 4, "data protection": 4, "hipaa": 5, "compliance": 3},
    "onboarding": {"onboarding": 5, "new employee": 4, "new hire": 4, "new joiner": 4, "new team member": 4},
    "grievance":  {"harassment": 5, "discrimination": 5, "grievance": 4, "whistleblower": 5, "hostile": 4},
}

SENSITIVITY_KEYWORDS = ["harassment", "discrimination", "whistleblower", "legal", "termination", "layoff", "assault", "threat"]

CATEGORIES = list(TicketCategory)


def _classify_by_keywords(text: str) -> str:
    text_lower = text.lower()
    scores: Dict[str, int] = {c.value: 0 for c in CATEGORIES}
    for cat, kws in KEYWORD_MAP.items():
        weights = KEYWORD_WEIGHTS.get(cat, {})
        for kw in kws:
            if kw in text_lower:
                scores[cat] += weights.get(kw, 1)
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "policy"


def _assess_priority(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ["urgent", "emergency", "asap", "critical", "immediately"]):
        return "urgent"
    if any(w in t for w in ["important", "soon", "high", "blocked"]):
        return "high"
    if any(w in t for w in ["when possible", "low", "minor"]):
        return "low"
    return "medium"


def _detect_sensitivity(text: str) -> str:
    t = text.lower()
    if any(kw in t for kw in ["harassment", "discrimination", "assault", "threat", "legal"]):
        return "critical"
    if any(kw in t for kw in ["salary", "bank", "compensation", "personal", "medical"]):
        return "high"
    if any(kw in t for kw in ["leave", "access", "transfer", "performance"]):
        return "medium"
    return "low"


# ── Main entry point ─────────────────────────────────────────

def triage_ticket(ticket: dict, case_id: str, run_id: str) -> dict:
    """Triage a ticket — uses Claude Haiku when available, keyword rules otherwise."""
    start = datetime.utcnow()
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}"

    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        raw = client.call_triage(combined, case_id)
        if raw and isinstance(raw, dict):
            # Fallback mode returns model_used="fallback-rule-based" — skip AI parsing
            if raw.get("model_used") == "fallback-rule-based":
                raise ValueError("AI unavailable, using keyword classification")
            response_text = raw.get("response_text", "")
            # Strip markdown code fences if present
            text = response_text.strip()
            if text.startswith("```"):
                text = "\n".join(text.split("\n")[1:]).rstrip("`").strip()
            parsed = json.loads(text)
            if not isinstance(parsed, dict) or "category" not in parsed:
                raise ValueError("AI response missing required 'category' field")
            result = TriageResult(
                category=parsed.get("category", "policy"),
                priority=parsed.get("priority", "medium"),
                sensitivity=parsed.get("sensitivity", "low"),
                intent=parsed.get("intent", "general_inquiry"),
                reasoning=parsed.get("reasoning", ""),
                confidence=float(parsed.get("confidence", 0.9)),
            )
            elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
            return {
                **result.model_dump(),
                "status": "success",
                "ticket_id": ticket.get("id"),
                "case_id": case_id,
                "run_id": run_id,
                "model_used": "claude-haiku",
                "duration_ms": elapsed,
            }
    except Exception as exc:
        logger.info("AI triage not available (%s), trying Gemini", exc)

    # ── Try Gemini as secondary AI ─────────────────────────────
    try:
        from app.ai.gemini_client import gemini_triage
        parsed = gemini_triage(combined)
        if parsed and "category" in parsed:
            elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
            result = TriageResult(
                category=parsed.get("category", "policy"),
                priority=parsed.get("priority", "medium"),
                sensitivity=parsed.get("sensitivity", "medium"),
                intent=parsed.get("intent", "general_inquiry"),
                reasoning=parsed.get("reasoning", "Gemini classification"),
                confidence=float(parsed.get("confidence", 0.85)),
            )
            return {
                **result.model_dump(),
                "status": "success",
                "ticket_id": ticket.get("id"),
                "case_id": case_id,
                "run_id": run_id,
                "model_used": "gemini-2.0-flash",
                "duration_ms": elapsed,
                "leave_days": parsed.get("leave_days"),
            }
    except Exception as exc2:
        logger.info("Gemini triage not available (%s), using keyword classification", exc2)

    category = _classify_by_keywords(combined)
    priority = _assess_priority(combined)
    sensitivity = _detect_sensitivity(combined)
    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)

    result = TriageResult(
        category=category,
        priority=priority,
        sensitivity=sensitivity,
        intent="general_inquiry",
        reasoning=f"Keyword-based classification → {category}",
        confidence=0.7,
    )
    return {
        **result.model_dump(),
        "status": "success",
        "ticket_id": ticket.get("id"),
        "case_id": case_id,
        "run_id": run_id,
        "model_used": "rule-based",
        "duration_ms": elapsed,
    }


def batch_triage(tickets: list, case_id: str, run_id: str) -> list:
    return [triage_ticket(t, case_id, run_id) for t in tickets]
