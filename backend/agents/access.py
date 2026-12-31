"""Access Agent — handles system access and permission requests.

Uses Claude via Portkey when available; falls back to rule-based processing.
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

SYSTEM_RESOURCES = ["email", "vpn", "github", "jira", "confluence", "slack", "salesforce", "aws", "gcp"]


class AccessAgent:
    """Subagent for IT access management."""

    def __init__(self):
        self.name = "access"
        self.model_name = "claude-haiku-3-5"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()

        try:
            from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
            client = get_ai_client()
            ai_result = client.call_claude(
                "You are an Access Agent. Return ONLY JSON.",
                f"Process: {ticket_data.get('title','')} - {ticket_data.get('description','')}\nSystems: {', '.join(SYSTEM_RESOURCES)}\nReturn JSON: {{\"tasks\":[{{\"type\":\"...\",\"assignee\":\"IT\",\"description\":\"...\"}}],\"status\":\"pending\"}}",
                model=MODEL_HAIKU,
                metadata={"agent_name": "access", "case_id": ticket_data.get("id", "unknown"), "ticket_type": "access"},
                max_tokens=512,
            )
            response_text = ai_result.get("response_text", "")
            if response_text and ai_result.get("model_used") != "fallback-rule-based":
                result = json.loads(response_text)
                return {"status": "success", "ticket_id": ticket_data.get("id"), **result, "model": ai_result.get("model_used", "claude-haiku")}
        except Exception as e:
            logger.warning("Portkey access failed: %s", e)

        detected = [s for s in SYSTEM_RESOURCES if s in combined]
        is_revoke = any(w in combined for w in ["revoke", "remove", "disable"])

        tasks = [{"type": "revoke" if is_revoke else "new_access", "assignee": "IT", "description": f"{'Revoke' if is_revoke else 'Grant'} {s} access"} for s in (detected or ["general"])]
        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "tasks": tasks,
            "model": "rule-based",
        }
