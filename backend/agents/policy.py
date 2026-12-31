"""Policy Agent — answers policy questions using company knowledge base.

Uses Claude via Portkey when available; falls back to keyword matching.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

COMPANY_POLICIES = {
    "work_hours": "9 AM - 5 PM, flexible within team approval.",
    "remote_work": "Up to 2 days/week without manager approval.",
    "pto": "Minimum 20 days/year.",
    "sick_leave": "Up to 10 days/year, medical cert if >3 consecutive.",
    "bereavement": "3-5 days paid leave.",
    "code_of_conduct": "Must be signed annually.",
    "expense_policy": "Pre-approval required for expenses > $500.",
    "data_privacy": "All data handled per GDPR/local regulations.",
    "dress_code": "Business casual; smart casual on Fridays.",
}


class PolicyAgent:
    """Subagent for policy Q&A (read-only)."""

    def __init__(self):
        self.name = "policy"
        self.model_name = "claude-sonnet-4"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()

        try:
            from app.ai.portkey_client import get_ai_client, MODEL_SONNET
            client = get_ai_client()
            policy_ctx = "\n".join(f"- {k}: {v}" for k, v in COMPANY_POLICIES.items())
            ai_result = client.call_claude(
                "You are a Policy Agent with access to company policies. Return ONLY JSON.",
                f"Policies:\n{policy_ctx}\n\nQuestion: {ticket_data.get('title','')} - {ticket_data.get('description','')}\nReturn JSON: {{\"policy_section\":\"...\",\"answer\":\"...\",\"is_read_only\":true}}",
                model=MODEL_SONNET,
                metadata={"agent_name": "policy", "case_id": ticket_data.get("id", "unknown"), "ticket_type": "policy"},
                max_tokens=1024,
            )
            response_text = ai_result.get("response_text", "")
            if response_text and ai_result.get("model_used") != "fallback-rule-based":
                result = json.loads(response_text)
                return {"status": "success", "ticket_id": ticket_data.get("id"), **result, "model": ai_result.get("model_used", "claude-sonnet")}
        except Exception as e:
            logger.warning("Portkey policy failed: %s", e)

        matched = []
        for key, value in COMPANY_POLICIES.items():
            if any(w in combined for w in key.replace("_", " ").split()):
                matched.append(f"{key}: {value}")

        answer = "\n".join(matched) if matched else "Please contact HR for detailed policy information."
        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "policy_section": ", ".join(m.split(":")[0] for m in matched) if matched else "general",
            "answer": answer, "is_read_only": True,
            "model": "rule-based",
        }
