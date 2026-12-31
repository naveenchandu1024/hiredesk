"""Tests for Pydantic validation — structured output validation (IT2)."""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ai.models import (
    TriageResult, AgentResult, TraceStep, PipelineResult,
    TicketCategory, Priority, Sensitivity, Decision, StopReason,
    ApprovalCheck, WorkflowStep, AuditEntry,
)


class TestTriageResult:
    def test_valid_triage(self):
        result = TriageResult(
            category=TicketCategory.SALARY,
            priority=Priority.URGENT,
            sensitivity=Sensitivity.HIGH,
            intent="salary_dispute",
            reasoning="Keyword match on salary",
            confidence=0.92,
        )
        assert result.category == "salary"
        assert result.priority == "urgent"

    def test_invalid_confidence_rejected(self):
        with pytest.raises(Exception):
            TriageResult(confidence=1.5)

    def test_defaults(self):
        result = TriageResult()
        assert result.category == TicketCategory.POLICY
        assert result.priority == Priority.MEDIUM
        assert result.confidence == 0.0


class TestAgentResult:
    def test_valid_agent_result(self):
        result = AgentResult(
            status="success",
            response="Leave balance: 20 days",
            recommendation="No action needed",
            confidence=0.95,
            tools_used=["leave_balance"],
        )
        assert result.needs_approval is False
        assert len(result.tools_used) == 1

    def test_escalation_result(self):
        result = AgentResult(
            status="escalated",
            escalate_to_hr=True,
            confidence=0.60,
        )
        assert result.escalate_to_hr is True


class TestPipelineResult:
    def test_complete_pipeline(self):
        result = PipelineResult(
            ticket_id="TK-001",
            run_id="run-001",
            decision=Decision.RESOLVED,
            stop_reason=StopReason.COMPLETED,
            total_tokens=500,
            total_cost=0.001,
        )
        assert result.decision == "resolved"
        assert result.stop_reason == "completed"


class TestApprovalCheck:
    def test_approval_required(self):
        check = ApprovalCheck(
            requires_approval=True,
            approval_type="salary_adjustment",
            reason="Salary change requires manager approval",
            approver_role="manager",
            risk_level="high",
        )
        assert check.requires_approval is True


class TestStopReason:
    def test_all_stop_reasons_valid(self):
        for reason in StopReason:
            assert reason.value in [
                "completed", "handover", "rejected", "failed",
                "limit_exhausted", "manual_override", "timeout",
            ]
