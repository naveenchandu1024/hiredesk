"""Compliance Agent — handles regulatory checks and audit queries."""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

COMPLIANCE_AREAS = {
    "gdpr": "General Data Protection Regulation — EU data privacy requirements.",
    "hipaa": "Health Insurance Portability and Accountability Act — health data protection.",
    "sox": "Sarbanes-Oxley — financial reporting and internal controls.",
    "eeo": "Equal Employment Opportunity — anti-discrimination laws.",
    "osha": "Occupational Safety and Health — workplace safety standards.",
    "flsa": "Fair Labor Standards Act — wage and hour requirements.",
}


class ComplianceAgent:
    def __init__(self):
        self.name = "compliance"
        self.model_name = "claude-sonnet-4"

    def execute(self, ticket_data: Dict) -> Dict:
        combined = f"{ticket_data.get('title','')} {ticket_data.get('description','')}".lower()
        matched = {k: v for k, v in COMPLIANCE_AREAS.items() if k in combined or any(w in combined for w in v.lower().split()[:3])}

        return {
            "status": "success", "ticket_id": ticket_data.get("id"),
            "compliance_areas": list(matched.keys()) if matched else ["general"],
            "details": matched or {"general": "General compliance inquiry. Forwarding to compliance team."},
            "recommendation": "needs_review",
            "summary": f"Compliance check: {', '.join(matched.keys()) if matched else 'general inquiry'}.",
            "model": "rule-based",
        }
