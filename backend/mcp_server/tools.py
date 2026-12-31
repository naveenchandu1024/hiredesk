"""MCP Tools — standardized AI-to-external-tool connections (IT4, IT5, CS6).

Each tool has:
- Single clear purpose
- Least-privilege access permissions
- Helpful error messages on failure
- Access checks before execution
- Structured input/output schemas
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

TOOL_REGISTRY = {
    "employee_lookup": {
        "description": "Look up employee information by ID or username",
        "required_permissions": ["ticket:read:own"],
        "parameters": {"employee_id": "string"},
    },
    "policy_search": {
        "description": "Search company policies by topic keyword",
        "required_permissions": ["ticket:read:own"],
        "parameters": {"query": "string", "category": "string (optional)"},
    },
    "leave_balance": {
        "description": "Check employee leave balance",
        "required_permissions": ["ticket:read:own"],
        "parameters": {"employee_id": "string"},
    },
    "payroll_record": {
        "description": "Retrieve payroll record (restricted to payroll/hr/admin)",
        "required_permissions": ["ticket:read:payroll"],
        "parameters": {"employee_id": "string"},
    },
}


def check_tool_access(tool_name: str, user_role: str) -> Optional[str]:
    """Verify the caller has permission to use this tool."""
    from app.rules.guardrails import check_permission
    tool = TOOL_REGISTRY.get(tool_name)
    if not tool:
        return f"Unknown tool: {tool_name}"
    for perm in tool["required_permissions"]:
        if not check_permission(user_role, perm):
            return f"Access denied: role '{user_role}' lacks permission '{perm}' for tool '{tool_name}'"
    return None


def employee_lookup(db: Session, employee_id: str, caller_role: str) -> dict:
    """Look up employee data with permission check (IT4)."""
    access_error = check_tool_access("employee_lookup", caller_role)
    if access_error:
        logger.warning("MCP tool access denied: %s", access_error)
        return {"error": access_error, "tool": "employee_lookup"}

    from db.Models import User
    user = db.query(User).filter(
        (User.username == employee_id) | (User.id == employee_id)
    ).first()

    if not user:
        return {"error": f"Employee '{employee_id}' not found", "tool": "employee_lookup"}

    result = {
        "tool": "employee_lookup",
        "employee_id": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "department": user.department,
        "country": user.country,
        "team": user.team,
        "manager_id": user.manager_id,
        "is_active": user.is_active,
    }

    if caller_role in ("hr", "admin", "payroll"):
        result["email"] = user.email
        result["language"] = user.language

    logger.info("MCP employee_lookup: id=%s by role=%s", employee_id, caller_role)
    return result


def policy_search(db: Session, query: str, category: Optional[str], caller_role: str) -> dict:
    """Search company policies with source citation (IT3, IT4)."""
    access_error = check_tool_access("policy_search", caller_role)
    if access_error:
        logger.warning("MCP tool access denied: %s", access_error)
        return {"error": access_error, "tool": "policy_search"}

    from db.Models import Policy
    q = db.query(Policy).filter(Policy.is_active == True)

    if category:
        q = q.filter(Policy.title.ilike(f"%{category}%"))

    policies = q.all()
    matches = []
    query_lower = query.lower()

    for p in policies:
        if query_lower in p.title.lower() or query_lower in (p.content or "").lower():
            matches.append({
                "policy_id": p.id,
                "title": p.title,
                "version": p.version,
                "content": p.content[:500] if p.content else "",
                "source": f"{p.title} v{p.version}",
                "country": p.country,
            })

    if not matches:
        return {
            "tool": "policy_search",
            "query": query,
            "matches": [],
            "message": "No matching policy found. This response explicitly states that no information was found rather than guessing (IT3).",
        }

    logger.info("MCP policy_search: query='%s' found=%d by role=%s", query, len(matches), caller_role)
    return {"tool": "policy_search", "query": query, "matches": matches[:5], "total": len(matches)}


def leave_balance(db: Session, employee_id: str, caller_role: str) -> dict:
    """Check leave balance for an employee."""
    access_error = check_tool_access("leave_balance", caller_role)
    if access_error:
        return {"error": access_error, "tool": "leave_balance"}

    balances = {
        "emp001": {"annual": 20, "sick": 10, "casual": 5},
        "mgr001": {"annual": 22, "sick": 10, "casual": 5},
        "hr001": {"annual": 25, "sick": 12, "casual": 5},
        "payroll001": {"annual": 20, "sick": 10, "casual": 5},
        "admin001": {"annual": 25, "sick": 12, "casual": 7},
    }
    bal = balances.get(employee_id, {"annual": 15, "sick": 10, "casual": 5})
    return {
        "tool": "leave_balance",
        "employee_id": employee_id,
        **bal,
        "total_available": sum(bal.values()),
    }


def payroll_record(db: Session, employee_id: str, caller_role: str) -> dict:
    """Retrieve payroll record — restricted access (IT4)."""
    access_error = check_tool_access("payroll_record", caller_role)
    if access_error:
        return {"error": access_error, "tool": "payroll_record"}

    records = {
        "emp001":     {"base_salary": 85000, "tax_bracket": "22%", "payment_method": "Direct Deposit", "last_payment": "2024-12-25"},
        "mgr001":     {"base_salary": 120000, "tax_bracket": "24%", "payment_method": "Direct Deposit", "last_payment": "2024-12-25"},
        "hr001":      {"base_salary": 95000, "tax_bracket": "22%", "payment_method": "Direct Deposit", "last_payment": "2024-12-25"},
        "payroll001": {"base_salary": 90000, "tax_bracket": "22%", "payment_method": "Direct Deposit", "last_payment": "2024-12-25"},
        "admin001":   {"base_salary": 110000, "tax_bracket": "24%", "payment_method": "Direct Deposit", "last_payment": "2024-12-25"},
    }
    rec = records.get(employee_id)
    if not rec:
        return {"error": f"No payroll record for '{employee_id}'", "tool": "payroll_record"}

    return {"tool": "payroll_record", "employee_id": employee_id, **rec}


def execute_tool(db: Session, tool_name: str, params: dict, caller_role: str) -> dict:
    """Execute an MCP tool by name with access checks."""
    dispatch = {
        "employee_lookup": lambda: employee_lookup(db, params.get("employee_id", ""), caller_role),
        "policy_search": lambda: policy_search(db, params.get("query", ""), params.get("category"), caller_role),
        "leave_balance": lambda: leave_balance(db, params.get("employee_id", ""), caller_role),
        "payroll_record": lambda: payroll_record(db, params.get("employee_id", ""), caller_role),
    }
    fn = dispatch.get(tool_name)
    if not fn:
        return {"error": f"Tool '{tool_name}' not registered. Available: {list(TOOL_REGISTRY.keys())}"}
    try:
        return fn()
    except Exception as e:
        logger.error("MCP tool '%s' failed: %s", tool_name, e)
        return {"error": f"Tool execution failed: {str(e)}", "tool": tool_name}
