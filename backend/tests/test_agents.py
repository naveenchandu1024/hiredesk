"""Tests for the agent pipeline — triage, orchestration, and subagents."""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.agents.triage_agent import triage_ticket, _classify_by_keywords, _assess_priority, _detect_sensitivity


class TestTriageClassification:
    def test_salary_ticket_classified(self, sample_ticket):
        result = triage_ticket(sample_ticket)
        assert result["status"] == "success"
        assert result["category"] == "salary"

    def test_policy_ticket_classified(self, sample_policy_ticket):
        result = triage_ticket(sample_policy_ticket)
        assert result["status"] == "success"
        assert result["category"] == "policy"

    def test_grievance_ticket_detected(self, sample_grievance_ticket):
        result = triage_ticket(sample_grievance_ticket)
        assert result["status"] == "success"
        assert result["category"] == "grievance"
        assert result["sensitive"] is True

    def test_leave_keyword(self):
        assert _classify_by_keywords("I need vacation days off") == "leave"

    def test_access_keyword(self):
        assert _classify_by_keywords("cannot login password reset") == "access"

    def test_benefits_keyword(self):
        assert _classify_by_keywords("health insurance enrollment") == "benefits"

    def test_onboarding_keyword(self):
        assert _classify_by_keywords("new employee onboarding setup") == "onboarding"

    def test_compliance_keyword(self):
        assert _classify_by_keywords("GDPR data subject access request") == "compliance"

    def test_unknown_defaults_to_policy(self):
        assert _classify_by_keywords("random unrelated text") == "policy"


class TestPriorityAssessment:
    def test_urgent_detected(self):
        assert _assess_priority("emergency salary missing immediately") == "urgent"

    def test_high_detected(self):
        assert _assess_priority("important access issue") == "high"

    def test_low_detected(self):
        assert _assess_priority("low priority minor question") == "low"

    def test_default_medium(self):
        assert _assess_priority("general question about leave") == "medium"


class TestSensitivityDetection:
    def test_harassment_is_sensitive(self):
        assert _detect_sensitivity("workplace harassment") is True

    def test_discrimination_is_sensitive(self):
        assert _detect_sensitivity("discrimination complaint") is True

    def test_whistleblower_is_sensitive(self):
        assert _detect_sensitivity("whistleblower report") is True

    def test_normal_not_sensitive(self):
        assert _detect_sensitivity("leave balance check") is False


class TestTriageResult:
    def test_result_has_required_fields(self, sample_ticket):
        result = triage_ticket(sample_ticket)
        assert "status" in result
        assert "ticket_id" in result
        assert "category" in result
        assert "priority" in result
        assert "sensitive" in result
        assert "model" in result

    def test_model_is_rule_based_without_api_key(self, sample_ticket):
        old = os.environ.get("ANTHROPIC_API_KEY")
        os.environ.pop("ANTHROPIC_API_KEY", None)
        result = triage_ticket(sample_ticket)
        assert result["model"] == "rule-based"
        if old:
            os.environ["ANTHROPIC_API_KEY"] = old


class TestPayrollAgent:
    def test_salary_inquiry(self, sample_ticket):
        from app.agents.payroll_agent import process_payroll_request
        result = process_payroll_request(sample_ticket)
        assert result["status"] == "success"
        assert "request_type" in result

    def test_bonus_needs_approval(self):
        from app.agents.payroll_agent import process_payroll_request
        ticket = {"id": "TK-B", "title": "Bonus request", "description": "I want a bonus increment"}
        result = process_payroll_request(ticket)
        assert result["needs_approval"] is True


class TestPolicyAgent:
    def test_policy_answer(self, sample_policy_ticket):
        from app.agents.policy_agent import answer_policy_question
        result = answer_policy_question(sample_policy_ticket)
        assert result["status"] == "success"
        assert "answer" in result or "summary" in result

    def test_remote_work_matches_policy(self):
        from app.agents.policy_agent import answer_policy_question
        ticket = {"id": "TK-P", "title": "Remote work policy", "description": "What is the work hours policy?"}
        result = answer_policy_question(ticket)
        assert result["status"] == "success"


class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_orchestrate_salary(self, sample_ticket):
        from app.agents.orchestrator import orchestrate_case
        result = await orchestrate_case(sample_ticket)
        assert result["status"] == "success"
        assert result["assigned_agent"] == "Payroll Agent"
        assert "trace" in result
        assert len(result["trace"]) >= 2

    @pytest.mark.asyncio
    async def test_orchestrate_grievance_escalates(self, sample_grievance_ticket):
        from app.agents.orchestrator import orchestrate_case
        result = await orchestrate_case(sample_grievance_ticket)
        assert result["assigned_agent"] == "Grievance Agent"
        assert result["escalated"] is True or result["decision"] == "ESCALATED"

    @pytest.mark.asyncio
    async def test_trace_recorded(self, sample_ticket):
        from app.agents.orchestrator import orchestrate_case
        result = await orchestrate_case(sample_ticket)
        trace = result["trace"]
        agents_in_trace = [t["agent"] for t in trace]
        assert "Triage Orchestrator" in agents_in_trace
