"""Case Orchestrator — Orchestrator 2 in the 2-orchestrator architecture.

Routes triaged tickets to the appropriate subagent, combines results,
and decides: resolved / needs_approval / escalate_to_human.
"""
import json, logging
from typing import Dict, Any
from datetime import datetime

from agents.triage import get_triage_agent
from agents.payroll import PayrollAgent
from agents.policy import PolicyAgent
from agents.leave import LeaveAgent
from agents.access import AccessAgent
from agents.benefits import BenefitsAgent
from agents.onboarding import OnboardingAgent
from agents.compliance import ComplianceAgent
from agents.grievance import GrievanceAgent

logger = logging.getLogger(__name__)


class CaseOrchestrator:
    """Orchestrator 2 — delegates to subagents and manages case lifecycle."""

    def __init__(self):
        self.name = "case-orchestrator"
        self.triage_agent = get_triage_agent()
        self.agents = {
            "salary": PayrollAgent(),
            "leave": LeaveAgent(),
            "policy": PolicyAgent(),
            "access": AccessAgent(),
            "benefits": BenefitsAgent(),
            "onboarding": OnboardingAgent(),
            "compliance": ComplianceAgent(),
            "grievance": GrievanceAgent(),
        }

    def orchestrate_case(self, ticket_data: Dict) -> Dict:
        result = {
            "ticket_id": ticket_data.get("id"),
            "workflow_stage": "triage",
            "routing_decision": None,
            "subagent_results": {},
            "requires_approval": False,
            "next_action": None,
        }

        triage_result = self.triage_agent.execute(ticket_data)
        result["subagent_results"]["triage"] = triage_result

        category = triage_result.get("recommended_category") or ticket_data.get("category", "policy")
        priority = triage_result.get("priority", "medium")

        result["workflow_stage"] = "routing"
        result["routing_decision"] = {"category": category, "priority": priority}

        result["workflow_stage"] = "delegation"
        agent = self.agents.get(category)
        if agent:
            agent_result = agent.execute(ticket_data)
            result["subagent_results"][category] = agent_result

            if category == "grievance":
                result["requires_approval"] = False
                result["next_action"] = "escalate_to_hr"
            elif agent_result.get("requires_approval") or agent_result.get("recommendation") in ("needs_review", "manager_approval", "security_review"):
                result["requires_approval"] = True
                result["next_action"] = "awaiting_approval"
            elif agent_result.get("can_approve") is False:
                result["requires_approval"] = True
                result["next_action"] = "awaiting_approval"
            else:
                result["next_action"] = "respond_to_employee"
        else:
            result["next_action"] = "escalate_to_hr"

        result["workflow_stage"] = "complete"
        result["completed_at"] = datetime.utcnow().isoformat()
        return result

    def handle_approval_decision(self, ticket_id: str, approved: bool, approver_id: str) -> Dict:
        return {
            "ticket_id": ticket_id,
            "approval_status": "APPROVED" if approved else "REJECTED",
            "approver": approver_id,
            "processed_at": datetime.utcnow().isoformat(),
            "next_action": "execute" if approved else "request_modifications",
        }

    def escalate_case(self, ticket_id: str, reason: str) -> Dict:
        return {
            "ticket_id": ticket_id,
            "escalation_reason": reason,
            "escalated_at": datetime.utcnow().isoformat(),
            "status": "escalated",
            "next_stage": "hr_review",
        }
