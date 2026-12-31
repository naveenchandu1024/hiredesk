"""Tests for MCP tools — access checks and tool execution (IT4, IT5, CS6)."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mcp_server.tools import check_tool_access, execute_tool, TOOL_REGISTRY


class TestToolAccess:
    def test_employee_can_lookup_employee(self):
        assert check_tool_access("employee_lookup", "employee") is None

    def test_employee_cannot_access_payroll(self):
        result = check_tool_access("payroll_record", "employee")
        assert result is not None
        assert "denied" in result.lower()

    def test_hr_can_access_payroll(self):
        result = check_tool_access("payroll_record", "hr")
        assert result is None

    def test_unknown_tool_rejected(self):
        result = check_tool_access("nonexistent_tool", "admin")
        assert result is not None
        assert "Unknown tool" in result

    def test_all_tools_in_registry(self):
        expected = {"employee_lookup", "policy_search", "leave_balance", "payroll_record"}
        assert set(TOOL_REGISTRY.keys()) == expected


class TestToolExecution:
    def test_leave_balance_returns_data(self, db):
        result = execute_tool(db, "leave_balance", {"employee_id": "emp001"}, "employee")
        assert result["tool"] == "leave_balance"
        assert "annual" in result
        assert "sick" in result
        assert "total_available" in result

    def test_payroll_record_access_denied_for_employee(self, db):
        result = execute_tool(db, "payroll_record", {"employee_id": "emp001"}, "employee")
        assert "error" in result
        assert "denied" in result["error"].lower()

    def test_payroll_record_works_for_hr(self, db):
        result = execute_tool(db, "payroll_record", {"employee_id": "emp001"}, "hr")
        assert "base_salary" in result

    def test_nonexistent_tool_error(self, db):
        result = execute_tool(db, "fake_tool", {}, "admin")
        assert "error" in result
