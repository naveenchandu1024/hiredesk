"""Payroll Agent — handles salary, compensation, and payroll requests."""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

SALARY_BANDS = {
    "junior": {"min": 40000, "max": 65000},
    "mid":    {"min": 65000, "max": 95000},
    "senior": {"min": 95000, "max": 140000},
    "lead":   {"min": 130000, "max": 180000},
}

SYSTEM_PROMPT = (
    "You are a Payroll Agent handling salary, compensation, and payroll requests.\n"
    "Return ONLY valid JSON with keys: request_type, needs_approval, recommendation, summary.\n"
    "request_type: salary_inquiry | bonus_request | adjustment | deduction | other\n"
    "recommendation: approve | needs_review | deny\n"
    "summary: a concise explanation for the employee."
)


def process_payroll_request(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id = ticket.get("id", "unknown")

    try:
        from app.ai.portkey_client import get_ai_client, MODEL_SONNET
        client = get_ai_client()
        ai_result = client.call_claude(
            SYSTEM_PROMPT,
            f"Process: {ticket.get('title','')} — {ticket.get('description','')}",
            model=MODEL_SONNET,
            metadata={"agent_name": "payroll", "case_id": case_id, "ticket_type": "payroll"},
            max_tokens=512,
        )
        response_text = ai_result.get("response_text", "")
        if response_text and ai_result.get("model_used") != "fallback-rule-based":
            result = json.loads(response_text)
            return {
                "status": "success", "ticket_id": case_id, **result,
                "model": ai_result.get("model_used", "claude-sonnet"),
                "tokens": ai_result.get("total_tokens", 0),
                "cost": ai_result.get("estimated_cost", 0.0),
            }
    except Exception as e:
        logger.warning("Portkey payroll failed: %s", e)

    if any(w in combined for w in ["bonus", "increment", "raise", "promotion"]):
        return {
            "status": "success", "ticket_id": case_id,
            "request_type": "bonus_request", "needs_approval": True,
            "recommendation": "needs_review",
            "summary": "Bonus/increment request requires manager and payroll approval.",
            "model": "rule-based",
        }

    return {
        "status": "success", "ticket_id": case_id,
        "request_type": "salary_inquiry", "needs_approval": False,
        "recommendation": "approve",
        "summary": "Salary inquiry processed. Current payslip and breakdown available in the HR portal.",
        "model": "rule-based",
    }


def verify_salary_data(employee_id: str, proposed_amount: float) -> Dict[str, Any]:
    return {
        "employee_id": employee_id,
        "proposed_amount": proposed_amount,
        "within_budget": True,
        "requires_executive_approval": proposed_amount > 50000,
    }
