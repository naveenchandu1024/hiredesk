"""Benefits Agent — handles health insurance, perks, and wellness queries."""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

BENEFITS_CATALOG = {
    "health_insurance": "Comprehensive medical, dental, and vision coverage. Family plan available.",
    "life_insurance": "2x annual salary, additional voluntary coverage available.",
    "retirement_401k": "Company matches up to 6% of salary. Vesting over 3 years.",
    "wellness": "Annual $500 wellness stipend (gym, mental health, ergonomic equipment).",
    "education": "Up to $5,000/year for professional development and certifications.",
    "parental_leave": "16 weeks paid parental leave for primary caregiver, 8 weeks for secondary.",
}


class BenefitsAgent:
    def __init__(self):
        self.name = "benefits"
        self.model_name = "claude-haiku-3-5"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()
        matched = [f"{k}: {v}" for k, v in BENEFITS_CATALOG.items() if any(w in combined for w in k.replace("_", " ").split())]

        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "benefits_found": matched,
            "recommendation": "approve" if matched else "needs_review",
            "summary": f"Found {len(matched)} matching benefit(s)." if matched else "Forwarded to HR Benefits team.",
            "model": "rule-based",
        }
