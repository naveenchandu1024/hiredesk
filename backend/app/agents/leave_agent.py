"""Leave Agent — handles leave requests and balance calculations.

Decision chain:
  1. Try Portkey/Claude AI (structured JSON output)
  2. Fall back to deterministic rule-based logic

Policy:
  - Annual/Sick ≤ 3 days + sufficient balance → auto_approve
  - Casual ≤ 2 days + sufficient balance → auto_approve
  - Everything else → manager_approval
"""
import json
import logging
import re
from typing import Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

LEAVE_BALANCES: Dict[str, Dict[str, int]] = {
    "emp001": {"annual": 24, "sick": 12, "casual": 5},
    "emp002": {"annual": 24, "sick": 12, "casual": 5},
    "emp003": {"annual": 24, "sick": 12, "casual": 5},
    "mgr001": {"annual": 24, "sick": 12, "casual": 5},
    "mgr002": {"annual": 24, "sick": 12, "casual": 5},
    "mgr003": {"annual": 24, "sick": 12, "casual": 5},
    "hr001":  {"annual": 24, "sick": 12, "casual": 5},
    "hr002":  {"annual": 24, "sick": 12, "casual": 5},
    "hr003":  {"annual": 24, "sick": 12, "casual": 5},
}

# Policy: requests <= 3 days auto-approve; > 3 and <= 10 → manager; > 10 → HR
_AUTO_APPROVE_DAYS = {"annual": 3, "sick": 3, "casual": 2}


def process_leave_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    """Main entry: returns a structured leave decision dict."""
    employee_id = ticket.get("owner", "emp001")
    balance = LEAVE_BALANCES.get(employee_id, {"annual": 15, "sick": 10, "casual": 5})
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}".lower()
    case_id = ticket.get("id", "unknown")

    # ── 1. Try Portkey/Claude AI ──────────────────────────────
    try:
        from app.ai.portkey_client import get_ai_client
        client = get_ai_client()
        if client.is_available:
            parsed = client.call_leave_decision(ticket, balance)
            if parsed and "recommendation" in parsed:
                leave_type = parsed.get("leave_type", "annual")
                requested = int(parsed.get("requested_days", 1))
                current = balance.get(leave_type, 0)
                sufficient = bool(parsed.get("sufficient_balance", current >= requested))
                recommendation = parsed.get("recommendation", "manager_approval")
                summary = parsed.get("summary", "")

                logger.info("AI leave decision ticket=%s rec=%s model=portkey", case_id, recommendation)
                return {
                    "status": "success", "ticket_id": case_id,
                    "leave_type": leave_type, "requested_days": requested,
                    "current_balance": current, "sufficient_balance": sufficient,
                    "new_balance": max(0, current - requested),
                    "recommendation": recommendation, "summary": summary,
                    "policy_citation": parsed.get("policy_citation", "Leave Policy v2.1"),
                    "model": "claude-via-portkey",
                }
    except Exception as e:
        logger.warning("AI leave decision failed: %s", e)

    # ── 2. Rule-based fallback ────────────────────────────────
    return _rule_based_decision(ticket, balance, combined, case_id)


def _rule_based_decision(ticket: dict, balance: dict, combined: str, case_id: str) -> dict:
    leave_type = "sick" if "sick" in combined else "casual" if "casual" in combined else "annual"
    current = balance.get(leave_type, 0)

    requested = 1
    m = re.search(r"(\d+)\s*(?:day|days|working day)", combined)
    if m:
        requested = min(int(m.group(1)), 30)
    else:
        for token in combined.split():
            if token.isdigit():
                requested = min(int(token), 30)
                break

    sufficient = current >= requested
    threshold = _AUTO_APPROVE_DAYS.get(leave_type, 3)

    if sufficient and requested <= threshold:
        recommendation = "auto_approve"
        reason = (
            f"Auto-approved: {requested} day(s) {leave_type} leave. "
            f"Balance: {current} days available (sufficient). "
            f"Within {threshold}-day auto-approval threshold per Leave Policy v2.1 §3."
        )
    elif not sufficient:
        recommendation = "manager_approval"
        reason = (
            f"Requires manager approval: {requested} day(s) {leave_type} leave requested "
            f"but only {current} day(s) available. Insufficient balance — manager must review."
        )
    else:
        recommendation = "manager_approval"
        reason = (
            f"Requires manager approval: {requested} day(s) {leave_type} leave requested. "
            f"Exceeds {threshold}-day auto-approval threshold per Leave Policy v2.1 §3. "
            f"Balance: {current} days available (sufficient). Agent recommends APPROVE."
        )

    return {
        "status": "success", "ticket_id": case_id,
        "leave_type": leave_type, "requested_days": requested,
        "current_balance": current, "sufficient_balance": sufficient,
        "new_balance": max(0, current - requested),
        "recommendation": recommendation, "summary": reason,
        "policy_citation": "Leave Policy v2.1 §3 (auto-approve ≤3 annual/sick, ≤2 casual)",
        "model": "rule-based",
    }


def get_leave_balance(employee_id: str) -> Dict[str, Any]:
    balance = LEAVE_BALANCES.get(employee_id, {"annual": 0, "sick": 0, "casual": 0})
    return {"employee_id": employee_id, **balance, "total_available": sum(balance.values())}


def calculate_leave_days(start_date: str, end_date: str) -> int:
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        days, current = 0, start
        while current <= end:
            if current.weekday() < 5:
                days += 1
            current += timedelta(days=1)
        return days
    except Exception:
        return 0
