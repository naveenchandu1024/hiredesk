"""Payroll Agent — handles salary, compensation, and payroll requests.

Uses Claude via Portkey when available; falls back to rule-based processing.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class PayrollAgent:
    """Subagent for salary and payroll operations."""

    def __init__(self):
        self.name = "payroll"
        self.model_name = "claude-sonnet-4"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()

        try:
            from app.ai.portkey_client import get_ai_client, MODEL_SONNET
            client = get_ai_client()
            ai_result = client.call_claude(
                "You are a Payroll Agent. Return ONLY JSON.",
                f"Process: {ticket_data.get('title','')} - {ticket_data.get('description','')}\nReturn JSON: {{\"issue_type\":\"salary_inquiry|adjustment_request|bonus_calculation|deduction_query\",\"analysis\":\"...\",\"recommendation\":\"...\",\"requires_approval\":true}}",
                model=MODEL_SONNET,
                metadata={"agent_name": "payroll", "case_id": ticket_data.get("id", "unknown"), "ticket_type": "payroll"},
                max_tokens=512,
            )
            response_text = ai_result.get("response_text", "")
            if response_text and ai_result.get("model_used") != "fallback-rule-based":
                result = json.loads(response_text)
                return {"status": "success", "ticket_id": ticket_data.get("id"), **result, "model": ai_result.get("model_used", "claude-sonnet")}
        except Exception as e:
            logger.warning("Portkey payroll failed: %s", e)

        if any(w in combined for w in ["bonus", "increment", "raise", "promotion"]):
            return {"status": "success", "ticket_id": ticket_data.get("id"), "issue_type": "adjustment_request", "analysis": "Compensation adjustment request detected.", "recommendation": "Forward to payroll team for review.", "requires_approval": True, "model": "rule-based"}

        return {"status": "success", "ticket_id": ticket_data.get("id"), "issue_type": "salary_inquiry", "analysis": "Standard salary inquiry.", "recommendation": "Provide payslip and breakdown from HR portal.", "requires_approval": False, "model": "rule-based"}
