"""Policy & Compliance Agent — checks company handbooks and labour laws to
draft compliant answers citing exact sources.

Scope: Answer policy questions strictly from approved company documents.  MUST
       cite the source document and version.  MUST explicitly state when no
       matching information is found rather than guessing.  MUST NOT promise
       legal outcomes or override HR decisions. (IT1, IT3)
"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, Dict

from app.ai.models import AgentResult

logger = logging.getLogger(__name__)

# ── Company policy store (would be database / vector store in production) ──

POLICIES: Dict[str, Dict[str, str]] = {
    "leave":      {"title": "Leave Policy v2.1",         "content": "Annual leave: 20 days/year. Sick leave: 10 days/year. Casual: 5 days. Carry forward max 5 days. Notice: 3 days for planned leave. Emergency leave requires manager approval within 24h."},
    "salary":     {"title": "Compensation Policy v3.0",  "content": "Salary reviews: annually in March. Adjustments require manager + HR approval. Bank changes require identity verification. Pay cycle: monthly, 25th. Overtime: 1.5x for >40h/week."},
    "access":     {"title": "IT Access Policy v1.5",     "content": "New joiners: access within 48h. Password reset: self-service or IT ticket. VPN: manager approval required. Admin access: security review mandatory. Leavers: access revoked on last day."},
    "benefits":   {"title": "Benefits Policy v2.0",      "content": "Health insurance: 80% covered. Dental: optional add-on. Gym: $50/month. Training budget: $2000/year. WFH equipment: $500 one-time."},
    "compliance": {"title": "Compliance Handbook v4.0",   "content": "Data protection: GDPR compliant. Background checks: mandatory for finance roles. Code of conduct: reviewed annually. Whistleblower: anonymous reporting via ethics@company.com."},
    "grievance":  {"title": "Grievance Procedure v1.2",  "content": "Step 1: Raise with manager. Step 2: HR mediation. Step 3: Formal investigation. Step 4: Appeal panel. 5 working days per step. Confidential throughout."},
    "onboarding": {"title": "Onboarding Checklist v2.3", "content": "Day 1: IT setup, badge, orientation. Week 1: Team intros, tool access, buddy. Month 1: Role training, first 1:1. Month 3: Probation review."},
}


def _find_policy(text: str) -> tuple:
    """Return (topic_key, policy_dict) best matching the query."""
    t = text.lower()
    matches = []
    for key, pol in POLICIES.items():
        score = sum(1 for word in key.split() if word in t)
        score += sum(1 for word in pol["content"].lower().split() if word in t.split())
        matches.append((score, key, pol))
    matches.sort(key=lambda x: x[0], reverse=True)
    if matches and matches[0][0] > 0:
        return matches[0][1], matches[0][2]
    return None, None


# ── Main entry point ─────────────────────────────────────────

def check_policy(ticket: dict, case_id: str, run_id: str) -> dict:
    """Answer a policy question — uses Sonnet for complex reasoning, falls back
    to keyword-based policy lookup."""
    start = datetime.utcnow()
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}"
    topic_key, policy = _find_policy(combined)

    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        context = f"Question: {combined}"
        if policy:
            context += f"\n\nRelevant policy — {policy['title']}:\n{policy['content']}"
        else:
            context += "\n\nNo matching company policy was found."

        system = (
            "You are the HireDesk Policy & Compliance Agent. "
            "Answer ONLY from the provided policy documents. "
            "Cite the exact document title and version. "
            "If no matching policy exists, say so explicitly — never guess. "
            "Keep answers under 200 words."
        )
        raw = client.call_reasoning(system, context, case_id, "policy_compliance")
        if raw:
            elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
            citation = f"Source: {policy['title']}" if policy else "No matching policy found"
            return AgentResult(
                status="success",
                response=raw,
                recommendation="Policy information provided",
                confidence=0.92 if policy else 0.5,
                tools_used=["policy_search"],
                model_used="claude-sonnet",
                source_citation=citation,
            ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "policy_compliance", "duration_ms": elapsed, "ticket_id": ticket.get("id")}
    except Exception as exc:
        logger.warning("AI policy check failed: %s", exc)

    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
    if policy:
        response = f"Policy reference: {policy['title']}\n\n{policy['content']}\n\nIf you need further clarification, please contact HR."
        citation = f"Source: {policy['title']}"
    else:
        response = "No matching company policy was found for your query. Please contact HR for assistance."
        citation = "No matching policy"

    return AgentResult(
        status="success",
        response=response,
        recommendation="Policy information provided" if policy else "No policy match — escalate to HR",
        confidence=0.85 if policy else 0.3,
        tools_used=["policy_search"],
        model_used="rule-based",
        source_citation=citation,
    ).model_dump() | {"case_id": case_id, "run_id": run_id, "agent": "policy_compliance", "duration_ms": elapsed, "ticket_id": ticket.get("id")}
