"""Gemini AI client for HireDesk agents.

Provides structured JSON responses for leave decisions, policy answers,
and HR compliance recommendations. Falls back to rule-based logic when
no API key is configured.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

MODEL_FLASH = "gemini-3.5-flash"
MODEL_PRO   = "gemini-3.5-flash"


def _get_key() -> Optional[str]:
    key = os.getenv("GEMINI_API_KEY", "")
    if key and key not in ("your_gemini_api_key_here", ""):
        return key
    return None


def _extract_json(text: str) -> Optional[dict]:
    """Extract the first JSON object from a Gemini response."""
    # Strip markdown code fences
    clean = re.sub(r"```(?:json)?", "", text).strip().strip("`")
    # Try direct parse
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass
    # Find first {...} block
    m = re.search(r"\{.*\}", clean, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return None


def call_gemini(
    system_prompt: str,
    user_message: str,
    *,
    model: str = MODEL_FLASH,
    max_tokens: int = 1024,
    expect_json: bool = True,
) -> Dict[str, Any]:
    """Call Gemini API and return a normalised result.

    Returns:
        {
            "response_text": str | None,
            "parsed": dict | None,       # if expect_json and parse succeeded
            "model": str,
            "tokens": int,
            "latency_ms": int,
            "ok": bool,
        }
    """
    key = _get_key()
    if not key:
        logger.debug("Gemini key not set — skipping AI call")
        return {"response_text": None, "parsed": None, "model": "fallback",
                "tokens": 0, "latency_ms": 0, "ok": False}

    start = time.perf_counter()
    try:
        from google import genai  # type: ignore
        from google.genai import types as gtypes  # type: ignore

        client   = genai.Client(api_key=key)
        contents = user_message
        config   = gtypes.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_tokens,
            temperature=0.25,
        )
        response   = client.models.generate_content(model=model, contents=contents, config=config)
        latency_ms = int((time.perf_counter() - start) * 1000)

        text   = response.text if hasattr(response, "text") else ""
        tokens = 0
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            tokens = getattr(response.usage_metadata, "total_token_count", 0) or 0

        parsed = _extract_json(text) if expect_json else None

        logger.info("Gemini  model=%s  tokens=%d  latency=%dms  ok=%s",
                    model, tokens, latency_ms, bool(parsed or not expect_json))
        return {
            "response_text": text,
            "parsed": parsed,
            "model": model,
            "tokens": tokens,
            "latency_ms": latency_ms,
            "ok": True,
        }

    except Exception as exc:
        latency_ms = int((time.perf_counter() - start) * 1000)
        logger.warning("Gemini call failed (%dms): %s", latency_ms, exc)
        return {"response_text": None, "parsed": None, "model": "fallback",
                "tokens": 0, "latency_ms": latency_ms, "ok": False}


# ── Specialised callers used by agents ───────────────────────────────────────

def gemini_leave_decision(ticket: dict, balance: dict) -> Optional[dict]:
    """Ask Gemini to decide auto_approve / manager_approval / deny for leave."""
    system = (
        "You are an HR Leave Agent making policy-driven leave decisions.\n"
        "Rules:\n"
        "- Annual leave ≤ 3 days with sufficient balance → auto_approve\n"
        "- Annual leave > 3 days OR insufficient balance → manager_approval\n"
        "- Sick leave ≤ 3 consecutive days → auto_approve (no cert needed)\n"
        "- Sick leave > 3 consecutive days → manager_approval (cert required)\n"
        "- Casual leave ≤ 2 days → auto_approve\n"
        "- Unpaid leave → always manager_approval\n"
        "Return ONLY valid JSON with keys:\n"
        "  leave_type (annual|sick|casual|unpaid),\n"
        "  requested_days (integer),\n"
        "  sufficient_balance (boolean),\n"
        "  recommendation (auto_approve|manager_approval|deny),\n"
        "  summary (one sentence explaining the decision),\n"
        "  policy_citation (which rule was applied)"
    )
    user = (
        f"Ticket: {ticket.get('title', '')} — {ticket.get('description', '')}\n"
        f"Employee: {ticket.get('owner', 'unknown')}\n"
        f"Current balances: Annual={balance.get('annual', 0)}d  "
        f"Sick={balance.get('sick', 0)}d  Casual={balance.get('casual', 0)}d"
    )
    result = call_gemini(system, user, max_tokens=512)
    return result.get("parsed") if result["ok"] else None


def gemini_policy_answer(question: str, policies: dict) -> Optional[dict]:
    """Ask Gemini to answer a policy question using the provided policy context."""
    policy_ctx = "\n".join(f"[{k}]: {v}" for k, v in policies.items())
    system = (
        "You are an HR Policy Agent. Answer questions using ONLY the provided company policies.\n"
        "NEVER invent policies or make promises. If not covered, say so.\n"
        "Return ONLY valid JSON with keys:\n"
        "  answer (clear, helpful response),\n"
        "  policy_section (key from the policies list, or 'not_found'),\n"
        "  compliance_status (compliant|needs_review|non_compliant|not_found),\n"
        "  citations (list of policy keys referenced)"
    )
    user = (
        f"Company Policies:\n{policy_ctx}\n\n"
        f"Employee Question: {question}"
    )
    result = call_gemini(system, user, max_tokens=1024)
    return result.get("parsed") if result["ok"] else None


def gemini_hr_recommendation(ticket: dict, action: str, policy_note: str) -> Optional[str]:
    """Ask Gemini to generate a detailed HR recommendation for a sensitive action."""
    system = (
        "You are an HR Compliance Agent generating approval recommendations.\n"
        "Be specific, cite policies, flag risks, suggest required steps.\n"
        "Return ONLY valid JSON with keys:\n"
        "  recommendation (APPROVE|REVIEW|ESCALATE),\n"
        "  reasoning (2-3 sentences),\n"
        "  required_steps (list of action items),\n"
        "  risk_level (low|medium|high|critical),\n"
        "  policy_references (list of policy names)"
    )
    user = (
        f"Action type: {action.replace('_', ' ').upper()}\n"
        f"Ticket: {ticket.get('title', '')} — {ticket.get('description', '')[:200]}\n"
        f"Employee: {ticket.get('owner', 'unknown')}\n"
        f"Relevant policy: {policy_note}"
    )
    result = call_gemini(system, user, max_tokens=768)
    if not result["ok"] or not result.get("parsed"):
        return None

    parsed = result["parsed"]
    steps = parsed.get("required_steps", [])
    steps_text = " → ".join(steps) if steps else "Standard HR review process"
    return (
        f"Gemini Analysis [{parsed.get('risk_level','medium').upper()} RISK]: "
        f"{parsed.get('reasoning', '')} "
        f"Required steps: {steps_text}. "
        f"Recommendation: {parsed.get('recommendation', 'REVIEW')}."
    )


def gemini_triage(ticket_text: str) -> Optional[dict]:
    """Ask Gemini to classify a ticket (used as fallback when Portkey is unavailable)."""
    system = (
        "You are an HR Intake & Triage Agent. Classify this HR ticket.\n"
        "Return ONLY valid JSON with keys:\n"
        "  category (salary|leave|policy|access|benefits|onboarding|compliance|grievance),\n"
        "  priority (low|medium|high|urgent),\n"
        "  intent (leave_request|salary_change|password_reset|employment_letter|"
        "policy_question|onboarding|termination|grievance|access_vpn|decompose|answer),\n"
        "  confidence (float 0-1),\n"
        "  reasoning (one sentence),\n"
        "  leave_days (integer, only if leave request, else null)"
    )
    result = call_gemini(system, ticket_text, max_tokens=512)
    return result.get("parsed") if result["ok"] else None
