"""Leave Agent — handles leave requests and balance calculations.

Decision chain:
  1. Try Gemini (google-generativeai, structured JSON output)
  2. Try Portkey/Claude (if configured)
  3. Fall back to deterministic rule-based logic
"""
import json
import logging
import re
from typing import Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# In-memory leave balances (replace with DB query in production)
LEAVE_BALANCES: Dict[str, Dict[str, int]] = {
    "emp001": {"annual": 20, "sick": 10, "casual": 5},
    "emp002": {"annual": 18, "sick": 10, "casual": 5},
    "emp003": {"annual": 15, "sick": 8,  "casual": 3},
    "mgr001": {"annual": 22, "sick": 10, "casual": 5},
    "hr001":  {"annual": 22, "sick": 10, "casual": 5},
}

# Policy: auto-approve thresholds by leave type
_AUTO_APPROVE_DAYS = {"annual": 3, "sick": 3, "casual": 2}

_PORTKEY_SYSTEM = (
    "You are an HR Leave Agent. Analyse this leave request and decide auto_approve or manager_approval.\n"
    "Return ONLY valid JSON with keys: leave_type, requested_days, sufficient_balance, "
    "recommendation (auto_approve|manager_approval|deny), summary.\n"
    "leave_type: annual | sick | casual | unpaid"
)


def process_leave_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    """Main entry: returns a structured leave decision dict."""
    employee_id = ticket.get("owner", "emp001")
    balance     = LEAVE_BALANCES.get(employee_id, {"annual": 15, "sick": 10, "casual": 5})
    combined    = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id     = ticket.get("id", "unknown")

    # ── 1. Try Gemini ──────────────────────────────────────────
    try:
        from app.ai.gemini_client import gemini_leave_decision
        parsed = gemini_leave_decision(ticket, balance)
        if parsed and "recommendation" in parsed:
            leave_type    = parsed.get("leave_type", "annual")
            requested     = int(parsed.get("requested_days", 1))
            sufficient    = bool(parsed.get("sufficient_balance", False))
            recommendation = parsed.get("recommendation", "manager_approval")
            summary       = parsed.get("summary", "")
            current       = balance.get(leave_type, 0)
            logger.info("Gemini leave decision ticket=%s rec=%s", case_id, recommendation)
            return {
                "status": "success", "ticket_id": case_id,
                "leave_type": leave_type, "requested_days": requested,
                "current_balance": current, "sufficient_balance": sufficient,
                "new_balance": max(0, current - requested),
                "recommendation": recommendation, "summary": summary,
                "policy_citation": parsed.get("policy_citation", "Leave Policy v2.1"),
                "model": parsed.get("model", "gemini-3.5-flash"),
            }
    except Exception as e:
        logger.debug("Gemini leave skipped: %s", e)

    # ── 2. Try Portkey/Claude ──────────────────────────────────
    try:
        from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
        client     = get_ai_client()
        ai_result  = client.call_claude(
            _PORTKEY_SYSTEM,
            f"Leave request: {ticket.get('title','')} — {ticket.get('description','')}\n"
            f"Balance: {json.dumps(balance)}",
            model=MODEL_HAIKU,
            metadata={"agent_name": "leave", "case_id": case_id},
            max_tokens=512,
        )
        text = ai_result.get("response_text", "")
        if text and ai_result.get("model_used") != "fallback-rule-based":
            parsed = json.loads(text)
            leave_type = parsed.get("leave_type", "annual")
            requested  = int(parsed.get("requested_days", 1))
            current    = balance.get(leave_type, 0)
            return {
                "status": "success", "ticket_id": case_id, **parsed,
                "current_balance": current,
                "new_balance": max(0, current - requested),
                "model": ai_result.get("model_used", "claude-haiku"),
                "tokens": ai_result.get("total_tokens", 0),
            }
    except Exception as e:
        logger.debug("Portkey leave skipped: %s", e)

    # ── 3. Rule-based fallback ─────────────────────────────────
    return _rule_based_decision(ticket, balance, combined, case_id)


def _rule_based_decision(ticket: dict, balance: dict, combined: str, case_id: str) -> dict:
    leave_type = "sick" if "sick" in combined else "casual" if "casual" in combined else "annual"
    current    = balance.get(leave_type, 0)

    # Extract day count
    requested  = 1
    for token in combined.split():
        if token.isdigit():
            requested = min(int(token), 30)  # cap at 30 for sanity
            break
    m = re.search(r"(\d+)\s*(?:day|days|working day)", combined)
    if m:
        requested = min(int(m.group(1)), 30)

    sufficient    = current >= requested
    threshold     = _AUTO_APPROVE_DAYS.get(leave_type, 3)
    recommendation = "auto_approve" if sufficient and requested <= threshold else "manager_approval"
    summary = (
        f"{leave_type.title()} leave: {requested} day(s) requested. "
        f"Balance: {current} days. "
        f"{'Sufficient — policy allows auto-approval.' if recommendation == 'auto_approve' else 'Requires manager review per policy.'}"
    )
    return {
        "status": "success", "ticket_id": case_id,
        "leave_type": leave_type, "requested_days": requested,
        "current_balance": current, "sufficient_balance": sufficient,
        "new_balance": max(0, current - requested),
        "recommendation": recommendation, "summary": summary,
        "policy_citation": "Leave Policy v2.1 §3 (auto-approve ≤3 annual/sick, ≤2 casual)",
        "model": "rule-based",
    }


def get_leave_balance(employee_id: str) -> Dict[str, Any]:
    balance = LEAVE_BALANCES.get(employee_id, {"annual": 0, "sick": 0, "casual": 0})
    return {"employee_id": employee_id, **balance, "total_available": sum(balance.values())}


def calculate_leave_days(start_date: str, end_date: str) -> int:
    try:
        start   = datetime.strptime(start_date, "%Y-%m-%d")
        end     = datetime.strptime(end_date,   "%Y-%m-%d")
        days, current = 0, start
        while current <= end:
            if current.weekday() < 5:
                days += 1
            current += timedelta(days=1)
        return days
    except Exception:
        return 0
