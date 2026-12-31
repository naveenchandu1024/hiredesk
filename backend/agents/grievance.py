"""Grievance Agent — handles complaints, disputes, and escalations."""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

SENSITIVE_KEYWORDS = ["harassment", "discrimination", "whistleblower", "retaliation", "hostile", "abuse", "threat"]


class GrievanceAgent:
    def __init__(self):
        self.name = "grievance"
        self.model_name = "claude-sonnet-4"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()
        is_sensitive = any(kw in combined for kw in SENSITIVE_KEYWORDS)

        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "is_sensitive": is_sensitive,
            "escalate_to_hr": True,
            "recommendation": "immediate_review" if is_sensitive else "standard_review",
            "summary": "Sensitive grievance flagged for immediate HR review." if is_sensitive else "Grievance logged. HR team will review within 48 hours.",
            "model": "rule-based",
        }
