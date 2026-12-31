"""Leave Agent — handles leave requests and balance calculations.

Uses Claude via Portkey when available; falls back to rule-based processing.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

LEAVE_BALANCES = {
    "emp001": {"annual": 20, "sick": 10, "casual": 5},
    "emp002": {"annual": 18, "sick": 10, "casual": 5},
    "emp003": {"annual": 15, "sick": 8, "casual": 3},
}


class LeaveAgent:
    """Subagent for leave management."""

    def __init__(self):
        self.name = "leave"
        self.model_name = "claude-haiku-3-5"

    def execute(self, ticket_data: Dict) -> Dict:
        employee_id = ticket_data.get("owner", "emp001")
        balance = LEAVE_BALANCES.get(employee_id, {"annual": 15, "sick": 10, "casual": 5})
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()

        try:
            from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
            client = get_ai_client()
            ai_result = client.call_claude(
                "You are a Leave Agent. Return ONLY JSON.",
                f"Process leave request: {ticket_data.get('title','')} - {ticket_data.get('description','')}\nBalance: {json.dumps(balance)}\nReturn JSON: {{\"leave_type\":\"annual|sick|casual|unpaid\",\"requested_days\":N,\"can_approve\":bool,\"reasoning\":\"...\"}}",
                model=MODEL_HAIKU,
                metadata={"agent_name": "leave", "case_id": ticket_data.get("id", "unknown"), "ticket_type": "leave"},
                max_tokens=512,
            )
            response_text = ai_result.get("response_text", "")
            if response_text and ai_result.get("model_used") != "fallback-rule-based":
                result = json.loads(response_text)
                return {"status": "success", "ticket_id": ticket_data.get("id"), **result, "balance": balance, "model": ai_result.get("model_used", "claude-haiku")}
        except Exception as e:
            logger.warning("Portkey leave failed: %s", e)

        leave_type = "sick" if "sick" in combined else "casual" if "casual" in combined else "annual"
        current = balance.get(leave_type, 0)
        requested = 1
        for word in combined.split():
            if word.isdigit():
                requested = int(word)
                break
        sufficient = current >= requested

        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "leave_type": leave_type, "requested_days": requested,
            "balance": balance, "can_approve": sufficient and requested <= 3,
            "reasoning": f"{leave_type.title()} leave: {requested} day(s). Balance: {current}.",
            "model": "rule-based",
        }
