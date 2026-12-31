"""Case Orchestrator — Orchestrator 2 in the 2-orchestrator architecture.

Receives triage results from the Triage Orchestrator, delegates to the
appropriate subagent, collects results, and decides: resolved / needs
approval / escalate to human HR.
"""
import logging
from typing import Dict, Any
from datetime import datetime

from app.agents.triage_agent import triage_ticket
from app.agents.payroll_agent import process_payroll_request
from app.agents.policy_agent import answer_policy_question
from app.agents.leave_agent import process_leave_request
from app.agents.access_agent import process_access_request
from app.agents.benefits_agent import process_benefits_request
from app.agents.onboarding_agent import process_onboarding_request
from app.agents.compliance_agent import process_compliance_request
from app.agents.grievance_agent import process_grievance
from app.agents.relocation_agent import process_relocation_request

logger = logging.getLogger(__name__)

AGENT_MAP = {
    "salary":     ("Payroll Agent",     process_payroll_request),
    "leave":      ("Leave Agent",       process_leave_request),
    "policy":     ("Policy Agent",      answer_policy_question),
    "access":     ("Access Agent",      process_access_request),
    "benefits":   ("Benefits Agent",    process_benefits_request),
    "onboarding": ("Onboarding Agent",  process_onboarding_request),
    "compliance": ("Compliance Agent",  process_compliance_request),
    "grievance":  ("Grievance Agent",   process_grievance),
    "relocation": ("Relocation Agent",  process_relocation_request),
}


class TicketOrchestrator:
    """Main orchestrator for ticket processing — 2-orchestrator + 8-subagent pipeline."""

    async def process_ticket(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        timestamp = datetime.utcnow().isoformat()
        trace = []

        # --- Orchestrator 1: Triage ---
        triage_result = triage_ticket(ticket)
        trace.append({"step": "triage", "agent": "Triage Orchestrator", "result": triage_result, "ts": timestamp})

        if triage_result.get("status") == "error":
            return {"status": "error", "ticket_id": ticket.get("id"), "error": triage_result.get("error"), "trace": trace}

        category = triage_result.get("category", "policy")
        priority = triage_result.get("priority", "medium")
        sensitive = triage_result.get("sensitive", False)

        # --- Orchestrator 2: Case delegation ---
        agent_name, agent_fn = AGENT_MAP.get(category, ("Policy Agent", answer_policy_question))
        try:
            agent_result = agent_fn(ticket)
        except Exception as e:
            logger.error("Subagent %s failed: %s", agent_name, e)
            agent_result = {"status": "error", "error": str(e)}

        trace.append({"step": "subagent", "agent": agent_name, "result": agent_result, "ts": datetime.utcnow().isoformat()})

        # --- Decision ---
        needs_approval = agent_result.get("needs_approval", False) or sensitive
        escalate = agent_result.get("escalate_to_hr", False) or sensitive
        handled = agent_result.get("status") == "success" and not escalate

        if escalate:
            decision = "ESCALATED"
        elif needs_approval:
            decision = "WAITING_APPROVAL"
        elif handled:
            decision = "RESOLVED"
        else:
            decision = "IN_PROGRESS"

        trace.append({"step": "decision", "agent": "Case Orchestrator", "result": {"decision": decision, "needs_approval": needs_approval, "escalated": escalate}, "ts": datetime.utcnow().isoformat()})

        return {
            "status": "success",
            "ticket_id": ticket.get("id"),
            "category": category,
            "priority": priority,
            "assigned_agent": agent_name,
            "agent_result": agent_result,
            "decision": decision,
            "needs_approval": needs_approval,
            "escalated": escalate,
            "trace": trace,
            "timestamp": timestamp,
        }

    async def handle_approval(self, approval_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "success",
            "ticket_id": approval_data.get("ticket_id"),
            "action": approval_data.get("action"),
            "approver": approval_data.get("approver_id"),
            "timestamp": datetime.utcnow().isoformat(),
        }

    async def escalate_ticket(self, ticket_id: str, reason: str) -> Dict[str, Any]:
        return {
            "status": "escalated",
            "ticket_id": ticket_id,
            "reason": reason,
            "assigned_to": "hr_manager",
            "priority": "high",
            "timestamp": datetime.utcnow().isoformat(),
        }


orchestrator = TicketOrchestrator()


async def orchestrate_case(ticket: Dict[str, Any]) -> Dict[str, Any]:
    return await orchestrator.process_ticket(ticket)


async def handle_approval_action(approval: Dict[str, Any]) -> Dict[str, Any]:
    return await orchestrator.handle_approval(approval)
