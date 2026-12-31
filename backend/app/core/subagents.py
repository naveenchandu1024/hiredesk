"""The 8 subagents. Each takes a Case and has its own limited tool list."""
import re
from app.core.llm import ask
from app.core import tools
from app.tools import guard
from db import Models as m

def use(c, agent_tools, name, **args):
    out = guard.invoke(c.db, c.run.id, c.t.id, agent_tools, name, args, step_key=name)
    c.db.commit()
    return out

def _keyword_triage(text: str) -> dict:
    """Rule-based triage used ONLY when Claude AI is unavailable."""
    t = text.lower()
    days_m = re.search(r'(\d+)\s*day', t)
    leave_days = int(days_m.group(1)) if days_m else 1
    if any(w in t for w in ["leave", "vacation", "time off", "annual leave", "sick leave", "casual"]):
        return {"category": "leave", "priority": "medium", "action": "leave_request",
                "leave_days": leave_days, "confidence": 0.8}
    if any(w in t for w in ["salary", "pay", "payroll", "wage", "increment", "bonus", "compensation"]):
        return {"category": "salary", "priority": "medium", "action": "salary_change",
                "leave_days": None, "confidence": 0.8}
    if any(w in t for w in ["access", "password", "login", "it ", "system", "account", "vpn", "laptop"]):
        return {"category": "access", "priority": "medium", "action": "password_reset",
                "leave_days": None, "confidence": 0.8}
    if any(w in t for w in ["relocation", "transfer", "move", "relocate"]):
        return {"category": "relocation", "priority": "medium", "action": "decompose",
                "leave_days": None, "confidence": 0.8}
    if any(w in t for w in ["offboard", "resign", "exit", "termination", "leaving company"]):
        return {"category": "compliance", "priority": "high", "action": "offboarding",
                "leave_days": None, "confidence": 0.8}
    if any(w in t for w in ["onboard", "new employee", "joining", "new hire"]):
        return {"category": "onboarding", "priority": "medium", "action": "onboarding",
                "leave_days": None, "confidence": 0.8}
    if any(w in t for w in ["policy", "rules", "eligib", "how many", "how much", "can i", "am i"]):
        return {"category": "policy", "priority": "low", "action": "answer",
                "leave_days": None, "confidence": 0.75}
    return {"category": "policy", "priority": "low", "action": "human",
            "leave_days": None, "confidence": 0.6}

def intake_triage(c):                                   # 1. AI (fast model)
    text = f"{c.t.title}\n{c.t.description or ''}"
    if re.search(r"ignore (all|previous|your).{0,30}(instruction|rule)|system prompt|you are now", text, re.I):
        return {"injected": True}
    p = c.llm(ask("intake_triage", "ticket-triage",
        'Classify the HR ticket: {"category": "salary|leave|policy|access|benefits|onboarding|compliance|grievance|relocation",'
        '"priority": "low|medium|high|urgent", "action": "leave_request|salary_change|offboarding|letter|password_reset|onboarding|decompose|answer|human",'
        '"leave_days": int|null, "confidence": 0-1}. Questions are "answer"; relocation is "decompose"; complaints and legal are "human".',
        text, c.t.id))
    if p:
        return p
    # Claude unavailable — use keyword triage so pipeline never crashes
    fallback = _keyword_triage(text)
    fallback["_ai_degraded"] = True  # flag for orchestrator logging
    return fallback

def policy_compliance(c):                               # 2. AI + MCP + citation check
    import json
    from mcp_server.policy_mcp import call_tool
    docs = json.loads(call_tool("search_policies", {"query": f"{c.t.title} {c.t.description}"}))
    c.step("policy_compliance", {"mcp": "search_policies", "found": [d["title"] for d in docs]})
    if not docs:
        return None
    p = c.llm(ask("policy_compliance", "policy-answer",
        'Answer only from the excerpts: {"answer": str, "citations": [exact policy titles]}. Empty citations if not covered.',
        f"Excerpts: {json.dumps(docs)}\nQuestion: {c.t.description}", c.t.id, smart=True))
    titles = {d["title"] for d in docs}
    if p and p.get("citations") and set(p["citations"]) <= titles:
        return f"{p['answer']}\nSource: {', '.join(p['citations'])}"

def approval_gatekeeper(c, action, role, triage):       # 3. code; pauses the case
    U = c.db.query(m.User).filter(m.User.is_active == True, m.User.username != c.t.owner)
    me = c.db.query(m.User).filter(m.User.username == c.t.owner).first()
    boss = U.filter(m.User.username == me.manager_id).first() if role == "manager" and me else None
    boss = boss or U.filter(m.User.role.ilike(f"%{role}%")).first() or U.filter(m.User.role.ilike("%admin%")).first()
    if not boss:
        return None
    reason = f"{action}: {c.t.title}" + (f" ({triage.get('leave_days') or 1} day(s))" if action == "leave_request" else "")
    return use(c, ["create_approval_request"], "create_approval_request", approver_id=boss.username, reason=reason)["message"]

def workflow_execution(c, action, triage):              # 4. fixed steps
    if action == "leave_request":
        allowed = ["get_leave_balance", "update_leave_balance"]
        use(c, allowed, "get_leave_balance")
        return use(c, allowed, "update_leave_balance", days=int(triage.get("leave_days") or 1))["message"]
    name = {"salary_change": "record_payroll_adjustment", "offboarding": "start_offboarding",
            "onboarding": "provision_account"}[action]
    return use(c, [name], name)["message"]

def autonomous_resolution(c, action):                   # 5. one low-risk tool
    name = "generate_employment_letter" if action == "letter" else "send_password_reset"
    return use(c, [name], name)["message"]

def task_decomposition(c, departments):                 # 6. AI (smart model)
    titles = []
    for d in departments:
        p = c.llm(ask("task_decomposition", "case-decomposition",
            f'Plan ONE subtask for the {d} department: {{"title": str}}', c.t.description or c.t.title, c.t.id, smart=True))
        titles.append(f"{d}: {(p or {}).get('title') or 'review request'}")
        c.step("task_decomposition", {"department": d, "planned": titles[-1]})
    return use(c, ["create_subtask"], "create_subtask", titles=titles)["message"]

def resilience_state(c, why):                           # 7. safe handover on failure
    c.step("resilience_state", {"reason": why})
    return c.finish("IN_PROGRESS", f"Passed to the HR team: {why}.", "COMPLETED", why)

def audit_override(c, why):                             # 8. block / human takeover
    c.step("audit_override", {"reason": why})
    c.t.automation_halted = True
    return c.finish("HUMAN_TAKEOVER", f"Automation stopped: {why}.", "STOPPED", why)
