"""Onboarding Agent — handles new joiner setup, orientation, and induction."""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

ONBOARDING_CHECKLIST = [
    "IT account creation (email, Slack, VPN)",
    "Badge and building access",
    "Assign buddy/mentor",
    "Schedule orientation session",
    "Distribute employee handbook",
    "Set up payroll and direct deposit",
    "Enroll in benefits",
    "Assign equipment (laptop, monitor)",
    "Manager introduction meeting",
    "Complete compliance training",
]


class OnboardingAgent:
    def __init__(self):
        self.name = "onboarding"
        self.model_name = "claude-haiku-3-5"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()
        relevant = [item for item in ONBOARDING_CHECKLIST if any(w in combined for w in item.lower().split()[:3])]
        if not relevant:
            relevant = ONBOARDING_CHECKLIST[:5]

        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "checklist": relevant,
            "recommendation": "approve",
            "summary": f"Onboarding checklist prepared with {len(relevant)} items.",
            "model": "rule-based",
        }
