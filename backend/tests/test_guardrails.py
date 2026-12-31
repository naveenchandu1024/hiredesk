"""Tests for deterministic guardrails (SP1, SP2, AR1, CS1, CS4)."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.rules.guardrails import (
    check_permission,
    prevent_self_approval,
    prevent_conflict_of_interest,
    is_sensitive_action,
    requires_human_approval,
    sanitize_input,
    validate_ticket_input,
    mask_pii,
    validate_status_transition,
)


class TestRBAC:
    def test_employee_can_create_ticket(self):
        assert check_permission("employee", "ticket:create") is True

    def test_employee_cannot_close_ticket(self):
        assert check_permission("employee", "ticket:close") is False

    def test_hr_can_close_ticket(self):
        assert check_permission("hr", "ticket:close") is True

    def test_admin_can_configure_system(self):
        assert check_permission("admin", "system:configure") is True

    def test_payroll_limited_to_payroll(self):
        assert check_permission("payroll", "ticket:read:payroll") is True
        assert check_permission("payroll", "ticket:close") is False

    def test_unknown_role_has_no_permissions(self):
        assert check_permission("unknown_role", "ticket:create") is False

    def test_manager_can_approve(self):
        assert check_permission("manager", "approval:approve") is True

    def test_employee_cannot_approve(self):
        assert check_permission("employee", "approval:approve") is False


class TestSelfApproval:
    def test_self_approval_blocked(self):
        result = prevent_self_approval("emp001", "emp001")
        assert result is not None
        assert "not permitted" in result.lower()

    def test_different_approver_allowed(self):
        result = prevent_self_approval("emp001", "mgr001")
        assert result is None


class TestConflictOfInterest:
    def test_cannot_review_own_grievance(self):
        result = prevent_conflict_of_interest("emp001", "emp001", "grievance_review")
        assert result is not None
        assert "conflict" in result.lower()

    def test_can_review_others_grievance(self):
        result = prevent_conflict_of_interest("hr001", "emp001", "grievance_review")
        assert result is None

    def test_non_conflict_action_allowed(self):
        result = prevent_conflict_of_interest("emp001", "emp001", "ticket:create")
        assert result is None


class TestSensitiveActions:
    def test_salary_adjustment_is_sensitive(self):
        assert is_sensitive_action("salary_adjustment") is True

    def test_termination_is_sensitive(self):
        assert is_sensitive_action("termination") is True

    def test_regular_action_not_sensitive(self):
        assert is_sensitive_action("ticket_comment") is False

    def test_sensitive_requires_approval(self):
        assert requires_human_approval("salary_adjustment", 0.99) is True

    def test_low_confidence_requires_approval(self):
        assert requires_human_approval("ticket_comment", 0.50) is True

    def test_high_confidence_routine_ok(self):
        assert requires_human_approval("ticket_comment", 0.95) is False


class TestInputSanitization:
    def test_sql_injection_blocked(self):
        result = sanitize_input("'; DROP TABLE tickets; --")
        assert "DROP TABLE" not in result
        assert "[REDACTED]" in result

    def test_xss_blocked(self):
        result = sanitize_input('<script>alert("xss")</script>')
        assert "<script" not in result

    def test_normal_input_unchanged(self):
        result = sanitize_input("I need help with my salary")
        assert result == "I need help with my salary"

    def test_long_input_truncated(self):
        long_text = "x" * 20000
        result = sanitize_input(long_text)
        assert len(result) == 10000

    def test_null_bytes_removed(self):
        result = sanitize_input("hello\x00world")
        assert "\x00" not in result

    def test_password_patterns_blocked(self):
        result = sanitize_input("password: my_secret_123")
        assert "my_secret_123" not in result


class TestTicketValidation:
    def test_valid_ticket(self):
        assert validate_ticket_input("Salary issue", "Need help", "salary") is None

    def test_empty_title_rejected(self):
        result = validate_ticket_input("", "desc", "salary")
        assert result is not None

    def test_short_title_rejected(self):
        result = validate_ticket_input("ab", "desc", "salary")
        assert result is not None

    def test_invalid_category_rejected(self):
        result = validate_ticket_input("Title", "desc", "invalid_cat")
        assert result is not None
        assert "Invalid category" in result

    def test_long_description_rejected(self):
        result = validate_ticket_input("Title", "x" * 6000, "salary")
        assert result is not None


class TestPIIMasking:
    def test_ssn_masked(self):
        result = mask_pii("SSN: 123-45-6789")
        assert "123-45-6789" not in result
        assert "[SSN-MASKED]" in result

    def test_email_masked(self):
        result = mask_pii("Contact: john@example.com")
        assert "john@example.com" not in result
        assert "[EMAIL-MASKED]" in result

    def test_card_masked(self):
        result = mask_pii("Card: 4111 2222 3333 4444")
        assert "4111" not in result
        assert "[CARD-MASKED]" in result

    def test_normal_text_unchanged(self):
        result = mask_pii("Hello, how are you?")
        assert result == "Hello, how are you?"


class TestStatusTransitions:
    def test_new_to_triaged_allowed(self):
        assert validate_status_transition("NEW", "TRIAGED") is None

    def test_new_to_resolved_blocked(self):
        result = validate_status_transition("NEW", "RESOLVED")
        assert result is not None

    def test_resolved_to_closed_allowed(self):
        assert validate_status_transition("RESOLVED", "CLOSED") is None

    def test_closed_to_reopened_allowed(self):
        assert validate_status_transition("CLOSED", "REOPENED") is None

    def test_closed_to_in_progress_blocked(self):
        result = validate_status_transition("CLOSED", "IN_PROGRESS")
        assert result is not None

    def test_escalated_to_human_takeover(self):
        assert validate_status_transition("ESCALATED", "HUMAN_TAKEOVER") is None

    def test_waiting_approval_to_resolved(self):
        assert validate_status_transition("WAITING_APPROVAL", "RESOLVED") is None

    def test_waiting_approval_to_rejected(self):
        assert validate_status_transition("WAITING_APPROVAL", "REJECTED") is None
