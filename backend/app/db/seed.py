"""Seed HireDesk with rich demo data covering all roles.

Run:  cd backend && .venv/Scripts/python -m app.db.seed
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from datetime import datetime, timedelta, timezone
import uuid
from passlib.hash import bcrypt
from db.database import engine, SessionLocal, Base
from db.Models import (
    User, Ticket, CaseEvent, Approval, Run, RunStep,
    Notification, SLAConfig, AgentRegistry, Policy,
    Project, Milestone, Task,
)

DEFAULT_PW = bcrypt.hash("demo123")


def _now():
    return datetime.now(timezone.utc)


def _ago(hours=0, days=0, minutes=0):
    return _now() - timedelta(hours=hours, days=days, minutes=minutes)


def seed():
    from db.database import create_tables
    create_tables()
    db = SessionLocal()

    print("Seeding users …")
    users = [
        # ── Employees ──
        User(username="emp001", email="john@hiredesk.dev",    full_name="John Employee",   role="employee", department="Engineering",     country="USA",   team="Platform",   manager_id="mgr001", password_hash=DEFAULT_PW),
        User(username="emp002", email="maria@hiredesk.dev",   full_name="Maria Engineer",  role="employee", department="Engineering",     country="UK",    team="Platform",   manager_id="mgr001", password_hash=DEFAULT_PW),
        User(username="emp003", email="raj@hiredesk.dev",     full_name="Raj Analyst",     role="employee", department="Finance",         country="India", team="Analytics",  manager_id="mgr003", password_hash=DEFAULT_PW),
        # ── Managers ──
        User(username="mgr001", email="sarah@hiredesk.dev",   full_name="Sarah Manager",   role="manager",  department="Engineering",     country="USA",   team="Platform",   password_hash=DEFAULT_PW),
        User(username="mgr002", email="james@hiredesk.dev",   full_name="James Manager",   role="manager",  department="Product",         country="USA",   team="Product",    password_hash=DEFAULT_PW),
        User(username="mgr003", email="anita@hiredesk.dev",   full_name="Anita Manager",   role="manager",  department="Finance",         country="India", team="Finance",    password_hash=DEFAULT_PW),
        # ── HR ──
        User(username="hr001",  email="david@hiredesk.dev",   full_name="David HR",        role="hr",       department="Human Resources", country="USA",   team="HR Ops",     password_hash=DEFAULT_PW),
        User(username="hr002",  email="priya@hiredesk.dev",   full_name="Priya HR",        role="hr",       department="Human Resources", country="India", team="HR Ops",     password_hash=DEFAULT_PW),
        User(username="hr003",  email="michael@hiredesk.dev", full_name="Michael HR",      role="hr",       department="Human Resources", country="UK",    team="HR Ops",     password_hash=DEFAULT_PW),
        # ── Payroll ──
        User(username="payroll001", email="lisa@hiredesk.dev",    full_name="Lisa Payroll",  role="payroll", department="Finance",  country="USA",   team="Payroll", password_hash=DEFAULT_PW),
        User(username="payroll002", email="tom@hiredesk.dev",     full_name="Tom Payroll",   role="payroll", department="Finance",  country="USA",   team="Payroll", password_hash=DEFAULT_PW),
        User(username="payroll003", email="nina@hiredesk.dev",    full_name="Nina Payroll",  role="payroll", department="Finance",  country="UK",    team="Payroll", password_hash=DEFAULT_PW),
        # ── Admin (single) ──
        User(username="admin001",   email="admin@hiredesk.dev",   full_name="Admin User",    role="admin",   department="IT",       country="USA",   team="IT Ops",  password_hash=DEFAULT_PW),
    ]
    for u in users:
        if not db.query(User).filter(User.username == u.username).first():
            db.add(u)
    db.flush()

    # ── SLA Config ──────────────────────────────────────────────────────────
    for pri, target, warn in [("urgent", 4, 2), ("high", 8, 4), ("medium", 24, 12), ("low", 72, 36)]:
        if not db.query(SLAConfig).filter(SLAConfig.priority == pri).first():
            db.add(SLAConfig(priority=pri, target_hours=target, warning_hours=warn))

    # ── Policies ─────────────────────────────────────────────────────────────
    pol_data = [
        ("2.1", "Leave Policy",        "Annual: 20 days. Sick: 10 days. Casual: 5 days. Carry-forward max 5 days. Notice: 3 working days for planned leave. Auto-approve ≤3 days if balance sufficient."),
        ("3.0", "Compensation Policy", "Annual salary reviews in March. All adjustments require manager + HR co-approval. Bank-detail changes require identity verification. Pay cycle: monthly, 25th."),
        ("1.5", "IT Access Policy",    "New joiners get access within 48h. Password reset: self-service. VPN requires manager approval. Admin access requires security review and CISO sign-off."),
        ("2.0", "Benefits Policy",     "Health insurance: 80% company-covered. Dental: optional add-on. Gym: $50/month. Training budget: $2000/year. WFH equipment: $500 one-time allowance."),
        ("1.2", "Grievance Procedure", "Step 1: Raise with manager. Step 2: HR mediation. Step 3: Formal investigation. Step 4: Appeal panel. 5 working days per step. Strictly confidential."),
        ("1.0", "Remote Work Policy",  "Hybrid: 3 days office, 2 days remote per week. Full remote requires VP approval. Home-office equipment provided on request."),
        ("4.0", "Data Protection",     "GDPR-compliant. Access to personal data requires documented justification. Data subject requests must be fulfilled within 30 days. DPO co-approval for sensitive data."),
    ]
    for ver, title, content in pol_data:
        if not db.query(Policy).filter(Policy.title == title).first():
            db.add(Policy(version=ver, title=title, content=content, country="ALL"))
    db.flush()

    # ── Agent Registry ────────────────────────────────────────────────────────
    agent_data = [
        ("Intake & Triage",      "orchestrator", "Classifies and routes all incoming tickets",           "claude-haiku-3-5"),
        ("HR Ops Orchestrator",  "orchestrator", "Owns leave, policy, onboarding, complaint cases",      "claude-sonnet-4"),
        ("Payroll Orchestrator", "orchestrator", "Owns salary, tax, reimbursement, compensation cases",  "claude-sonnet-4"),
        ("Leave Agent",          "subagent",     "Policy gate for leave: auto-approves or escalates",    "claude-haiku-3-5"),
        ("Policy Agent",         "subagent",     "Answers policy questions from approved documents",     "claude-sonnet-4"),
        ("Workflow Execution",   "subagent",     "Runs deterministic post-approval steps",               "claude-haiku-3-5"),
        ("Approval Gatekeeper",  "subagent",     "Creates approvals, finds approver, pauses case",       "rule-based"),
        ("Autonomous Resolution","subagent",     "Resolves low-risk requests (letter, password reset)",  "claude-haiku-3-5"),
        ("Task Decomposition",   "subagent",     "Splits multi-dept cases into parallel subtasks",       "claude-sonnet-4"),
        ("Audit & Override",     "subagent",     "Records handovers, blocks injection, verifies output", "rule-based"),
    ]
    for name, atype, purpose, model in agent_data:
        if not db.query(AgentRegistry).filter(AgentRegistry.name == name).first():
            db.add(AgentRegistry(name=name, agent_type=atype, owner="system", purpose=purpose, model=model))
    db.flush()

    print("Seeding tickets, runs, approvals, events, notifications …")

    # ─────────────────────────────────────────────────────────────────────────
    # Helper: add a ticket + full history
    # ─────────────────────────────────────────────────────────────────────────
    def _ticket(tid, title, desc, cat, pri, status, owner, created_ago_h=0, **kw):
        if db.query(Ticket).filter(Ticket.id == tid).first():
            return
        t = Ticket(
            id=tid, title=title, description=desc, category=cat,
            priority=pri, status=status, owner=owner,
            created_at=_ago(hours=created_ago_h),
            updated_at=_ago(hours=max(0, created_ago_h - 2)),
            **kw,
        )
        db.add(t)
        db.add(CaseEvent(ticket_id=tid, event_type="CREATED",
                         description=f"Ticket created by {owner}: {title}",
                         occurred_at=_ago(hours=created_ago_h), user_id=owner))

    def _event(tid, etype, desc, actor, ago_h=0):
        db.add(CaseEvent(ticket_id=tid, event_type=etype, description=desc,
                         occurred_at=_ago(hours=ago_h), user_id=actor))

    def _run(rid, tid, status, stop_reason, ago_h=0, steps=None):
        if db.query(Run).filter(Run.id == rid).first():
            return
        db.add(Run(id=rid, ticket_id=tid, status=status, stop_reason=stop_reason,
                   started_at=_ago(hours=ago_h), completed_at=_ago(hours=max(0, ago_h - 1)),
                   total_tokens=steps and sum(s.get("tokens", 0) for s in steps) or 0))
        for i, s in enumerate(steps or []):
            db.add(RunStep(run_id=rid, step_name=s["name"], agent=s["agent"],
                           output_data=s.get("output", {}),
                           tokens=s.get("tokens", 0), latency_ms=s.get("ms", 50),
                           occurred_at=_ago(hours=ago_h, minutes=-(i * 2))))

    def _approval(tid, requester, approver, status, reason, rec=None, decision=None, ago_h=0, resolved_ago_h=None):
        if db.query(Approval).filter(Approval.ticket_id == tid).first():
            return
        a = Approval(
            ticket_id=tid, requester_id=requester, approver_id=approver,
            status=status, reason=reason,
            agent_recommendation=rec, agent_decision=decision,
            created_at=_ago(hours=ago_h),
            resolved_at=_ago(hours=resolved_ago_h) if resolved_ago_h else None,
        )
        db.add(a)

    def _notif(uid, title, msg, ntype, tid=None, ago_h=0):
        db.add(Notification(user_id=uid, title=title, message=msg, type=ntype,
                            related_ticket_id=tid,
                            created_at=_ago(hours=ago_h)))

    # ══════════════════════════════════════════════════════════════════════════
    # EMPLOYEE TICKETS (emp001 — John)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-E001", "2 days annual leave — dentist & recovery",
            "Need Monday and Tuesday off for a dental procedure and recovery.",
            "leave", "low", "RESOLVED", "emp001", created_ago_h=48)
    _event("TK-E001", "TRIAGED",       "Intake agent: category=leave, priority=low, confidence=0.94", "intake_triage", 47)
    _event("TK-E001", "AGENT_DECISION","Agent (rule-based): AUTO-APPROVED 2d annual leave. Balance: 20 days. Sufficient. ≤3 days policy threshold met.", "leave_agent", 47)
    _event("TK-E001", "RESOLVED",      "Ticket resolved by leave_agent — auto-approved.", "leave_agent", 47)
    _run("run-e001-a", "TK-E001", "COMPLETED", "agent_auto_approved", ago_h=47, steps=[
        {"name": "triage",           "agent": "intake_triage",    "tokens": 180, "ms": 820,
         "output": {"category": "leave", "priority": "low", "confidence": 0.94, "intent": "leave_request"}},
        {"name": "policy_gate_leave","agent": "leave_agent",      "tokens": 210, "ms": 640,
         "output": {"recommendation": "auto_approve", "requested_days": 2, "leave_type": "annual",
                    "sufficient_balance": True, "summary": "2d annual leave. Balance 20d. Auto-approved."}},
    ])

    _ticket("TK-E002", "5 days annual leave — Christmas holiday",
            "Requesting 5 days leave Dec 23–27 for family Christmas travel.",
            "leave", "medium", "WAITING_APPROVAL", "emp001", created_ago_h=6)
    _event("TK-E002", "TRIAGED",        "Intake agent: category=leave, priority=medium, confidence=0.92", "intake_triage", 5)
    _event("TK-E002", "AGENT_DECISION", "Agent: 5 days > 3-day auto-approve threshold. Escalating to manager with recommendation.", "leave_agent", 5)
    _event("TK-E002", "STATUS_CHANGE",  "Status: TRIAGED → WAITING_APPROVAL", "leave_agent", 5)
    _run("run-e002-a", "TK-E002", "PAUSED", "paused", ago_h=5, steps=[
        {"name": "triage",            "agent": "intake_triage", "tokens": 190, "ms": 790,
         "output": {"category": "leave", "priority": "medium", "confidence": 0.92}},
        {"name": "policy_gate_leave", "agent": "leave_agent",   "tokens": 240, "ms": 710,
         "output": {"recommendation": "manager_approval", "requested_days": 5,
                    "leave_type": "annual", "sufficient_balance": True,
                    "summary": "5d leave exceeds 3-day auto-approve threshold. Manager approval required."}},
        {"name": "approval_gate",     "agent": "approval_gatekeeper", "tokens": 0, "ms": 20,
         "output": {"action": "leave_request", "approver_id": "mgr001", "agent_decision": "escalate"}},
    ])
    _approval("TK-E002", "emp001", "mgr001", "PENDING",
              "Leave request: 5 day(s) annual",
              rec="Agent (rule-based): 5d annual leave. Balance: 20 days available — sufficient. "
                  "5 days exceeds the 3-day auto-approve threshold per Leave Policy v2.1. "
                  "Recommendation: APPROVE — balance is adequate and request is reasonable.",
              decision="escalate", ago_h=5)
    _notif("mgr001", "Approval Required: Leave Request",
           "John Employee has requested 5 days annual leave (Dec 23–27). Agent recommends approval.", "approval_required", "TK-E002", 5)

    _ticket("TK-E003", "Locked out of Slack account",
            "My Slack account is locked after too many failed sign-in attempts.",
            "access", "high", "RESOLVED", "emp001", created_ago_h=72)
    _event("TK-E003", "TRIAGED",   "Intake agent: category=access, action=password_reset, confidence=0.97", "intake_triage", 71)
    _event("TK-E003", "RESOLVED",  "Autonomous resolution: password reset link sent to john@hiredesk.dev", "autonomous_resolution", 71)
    _run("run-e003-a", "TK-E003", "COMPLETED", "completed", ago_h=71, steps=[
        {"name": "triage",               "agent": "intake_triage",        "tokens": 150, "ms": 600,
         "output": {"category": "access", "action": "password_reset", "confidence": 0.97}},
        {"name": "autonomous_resolution","agent": "autonomous_resolution", "tokens": 80,  "ms": 320,
         "output": {"status": "success", "response": "Password reset link sent to john@hiredesk.dev"}},
    ])

    _ticket("TK-E004", "December salary not deposited",
            "My salary for December 2026 has not appeared in my bank account as of today.",
            "salary", "urgent", "WAITING_APPROVAL", "emp001", created_ago_h=12)
    _event("TK-E004", "TRIAGED",       "Intake agent: category=salary, priority=urgent, confidence=0.96", "intake_triage", 11)
    _event("TK-E004", "AGENT_DECISION","Agent: Salary issue — high-stakes action. Escalating to HR with policy recommendation.", "orchestrator", 11)
    _event("TK-E004", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL", "orchestrator", 11)
    _run("run-e004-a", "TK-E004", "PAUSED", "paused", ago_h=11, steps=[
        {"name": "triage",       "agent": "intake_triage", "tokens": 210, "ms": 950,
         "output": {"category": "salary", "intent": "salary_change", "priority": "urgent", "confidence": 0.96}},
        {"name": "approval_gate","agent": "approval_gatekeeper", "tokens": 0, "ms": 15,
         "output": {"action": "salary_change", "approver_id": "hr001", "approver_role": "hr",
                    "agent_decision": "escalate_to_human"}},
    ])
    _approval("TK-E004", "emp001", "hr001", "PENDING",
              "High-stakes action requires HR approval: salary change",
              rec="Agent (policy_compliance): Compensation Policy v3.0 — salary adjustments and payment issues "
                  "require HR review. Verify: payroll run status, bank details on file, and any system errors "
                  "in the December pay cycle. This is URGENT — employee is without pay. Recommend immediate investigation.",
              decision="escalate_to_human", ago_h=11)
    _notif("hr001", "URGENT: Salary Issue — Requires HR Action",
           "John Employee reports December salary not deposited. Agent flagged URGENT. Immediate review needed.", "approval_required", "TK-E004", 11)

    _ticket("TK-E005", "Can I work from home 3 days a week?",
            "The new hybrid policy is unclear. I'd like to work remotely Mon, Tue, Thu each week.",
            "policy", "low", "RESOLVED", "emp001", created_ago_h=96)
    _event("TK-E005", "TRIAGED",  "Intake agent: category=policy, action=answer, confidence=0.91", "intake_triage", 95)
    _event("TK-E005", "RESOLVED", "Policy agent answered: Remote Work Policy v1.0 allows up to 2 days/week without approval. 3 days requires manager approval.", "policy_compliance", 95)
    _run("run-e005-a", "TK-E005", "COMPLETED", "completed", ago_h=95, steps=[
        {"name": "triage",        "agent": "intake_triage",    "tokens": 170, "ms": 710,
         "output": {"category": "policy", "action": "answer", "confidence": 0.91}},
        {"name": "policy_answer", "agent": "policy_compliance", "tokens": 420, "ms": 1240,
         "output": {"status": "success", "answer": "Per Remote Work Policy v1.0: up to 2 days/week is allowed without approval. For 3 days, you need manager approval. Please raise a request with Sarah Manager.", "citations": ["Remote Work Policy v1.0"]}},
    ])

    # ══════════════════════════════════════════════════════════════════════════
    # EMPLOYEE TICKETS (emp002 — Maria)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-E006", "Sick leave — 3 days fever",
            "I have a fever and need 3 sick days (Mon–Wed).",
            "leave", "medium", "RESOLVED", "emp002", created_ago_h=36)
    _event("TK-E006", "TRIAGED",       "Intake agent: category=leave, priority=medium, confidence=0.95", "intake_triage", 35)
    _event("TK-E006", "AGENT_DECISION","Agent: AUTO-APPROVED 3d sick leave. Balance: 10 days. Sufficient. At threshold.", "leave_agent", 35)
    _event("TK-E006", "RESOLVED",      "Auto-approved by leave_agent.", "leave_agent", 35)
    _run("run-e006-a", "TK-E006", "COMPLETED", "agent_auto_approved", ago_h=35, steps=[
        {"name": "triage",            "agent": "intake_triage", "tokens": 180, "ms": 790,
         "output": {"category": "leave", "priority": "medium", "confidence": 0.95, "intent": "leave_request"}},
        {"name": "policy_gate_leave", "agent": "leave_agent",   "tokens": 220, "ms": 680,
         "output": {"recommendation": "auto_approve", "requested_days": 3, "leave_type": "sick",
                    "sufficient_balance": True, "summary": "3d sick leave. Balance 10d. At auto-approve threshold. Approved."}},
    ])

    _ticket("TK-E007", "VPN access broken — cannot connect from home",
            "Getting 'Error 403 Forbidden' when connecting to company VPN. Blocking my work.",
            "access", "high", "WAITING_APPROVAL", "emp002", created_ago_h=8)
    _event("TK-E007", "TRIAGED",       "Intake agent: category=access/VPN, action=access_vpn, confidence=0.93", "intake_triage", 7)
    _event("TK-E007", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (VPN requires manager approval)", "policy_agent", 7)
    _approval("TK-E007", "emp002", "mgr001", "PENDING",
              "VPN/Access request requires manager approval",
              rec="Agent (policy_check): IT Access Policy v1.5 requires manager approval for VPN access. "
                  "Verify: business justification and ensure endpoint security compliance (up-to-date OS, antivirus). "
                  "Recommendation: APPROVE if device is compliant. Check IT security posture first.",
              decision="escalate", ago_h=7)
    _notif("mgr001", "Approval Required: VPN Access",
           "Maria Engineer requests VPN access. Agent checked IT policy — manager approval needed.", "approval_required", "TK-E007", 7)

    _ticket("TK-E008", "Health insurance — add spouse",
            "I recently got married. I'd like to add my spouse to the company health plan.",
            "benefits", "medium", "RESOLVED", "emp002", created_ago_h=120)
    _event("TK-E008", "TRIAGED",  "Intake agent: category=benefits, action=answer, confidence=0.89", "intake_triage", 119)
    _event("TK-E008", "RESOLVED", "Policy agent: Benefits Policy v2.0 — spouse enrollment available during open enrollment (Jan 1–15) or within 30 days of a qualifying life event (marriage). Contact benefits@hiredesk.dev.", "policy_compliance", 119)

    # ══════════════════════════════════════════════════════════════════════════
    # EMPLOYEE TICKETS (emp003 — Raj)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-E009", "Payslip shows wrong tax deductions",
            "November payslip shows $800 more tax deducted than expected. Need correction.",
            "salary", "medium", "WAITING_APPROVAL", "emp003", created_ago_h=30)
    _event("TK-E009", "TRIAGED",       "Intake agent: category=salary, intent=salary_change, confidence=0.88", "intake_triage", 29)
    _event("TK-E009", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (salary issue — HR required)", "orchestrator", 29)
    _approval("TK-E009", "emp003", "hr001", "PENDING",
              "Salary discrepancy requires HR + Payroll review",
              rec="Agent (policy_compliance): Compensation Policy v3.0 — payslip errors require Payroll team investigation. "
                  "Verify: tax code on file, any recent salary changes, and payroll run audit log for November. "
                  "Coordinate with Lisa Payroll to issue corrected payslip and adjustment in next cycle.",
              decision="escalate_to_human", ago_h=29)

    _ticket("TK-E010", "Gym allowance — how do I claim?",
            "I joined a gym last month. How do I submit my $50 monthly gym allowance claim?",
            "benefits", "low", "RESOLVED", "emp003", created_ago_h=168)
    _event("TK-E010", "TRIAGED",  "Intake agent: category=benefits, action=answer, confidence=0.93", "intake_triage", 167)
    _event("TK-E010", "RESOLVED", "Policy agent: Submit receipts via the Expenses portal (expenses.hiredesk.dev) under 'Wellness'. Claims must be submitted by the 20th for same-month reimbursement.", "policy_compliance", 167)

    _ticket("TK-E011", "Maternity leave — policy details",
            "Planning ahead — what maternity leave am I entitled to and how do I apply?",
            "leave", "low", "RESOLVED", "emp003", created_ago_h=200)
    _event("TK-E011", "TRIAGED",  "Intake agent: category=leave, action=answer, confidence=0.90", "intake_triage", 199)
    _event("TK-E011", "RESOLVED", "Policy agent: Leave Policy v2.1 — 16 weeks fully paid maternity leave (12 weeks compulsory + 4 optional). Submit request via HR portal 8 weeks in advance.", "policy_compliance", 199)

    # ══════════════════════════════════════════════════════════════════════════
    # MANAGER TICKETS (mgr001 — Sarah)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-M001", "New hire onboarding — Alex Chen starts Monday",
            "Alex Chen (Snr Engineer) joins Jan 6. Needs: MacBook Pro, GitHub org access, Slack, JIRA, AWS dev credentials.",
            "onboarding", "high", "RESOLVED", "mgr001", created_ago_h=56)
    _event("TK-M001", "TRIAGED",  "Intake agent: category=onboarding, action=onboarding, confidence=0.95", "intake_triage", 55)
    _event("TK-M001", "RESOLVED", "Workflow agent: Onboarding steps completed — employee record created, email provisioned, badge issued, orientation scheduled, buddy assigned.", "workflow_execution", 54)
    _run("run-m001-a", "TK-M001", "COMPLETED", "completed", ago_h=55, steps=[
        {"name": "triage",             "agent": "intake_triage",     "tokens": 200, "ms": 870,
         "output": {"category": "onboarding", "action": "onboarding", "confidence": 0.95}},
        {"name": "autonomous_resolution","agent": "workflow_execution","tokens": 0,   "ms": 180,
         "output": {"status": "success", "steps_completed": ["create_employee_record", "provision_email", "provision_badge", "assign_orientation", "assign_buddy", "notify_manager"], "response": "Onboarding workflow completed for Alex Chen."}},
    ])

    _ticket("TK-M002", "Team conflict — two engineers not collaborating",
            "Two senior engineers have an ongoing dispute that is affecting sprint velocity and team morale.",
            "grievance", "high", "WAITING_APPROVAL", "mgr001", created_ago_h=18)
    _event("TK-M002", "TRIAGED",       "Intake agent: category=grievance, priority=high, confidence=0.91", "intake_triage", 17)
    _event("TK-M002", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (grievance — HR-only handling)", "orchestrator", 17)
    _approval("TK-M002", "mgr001", "hr001", "PENDING",
              "Grievance / team conflict — HR handling required",
              rec="Agent (policy_compliance): Grievance Procedure v1.2 — formal team conflict requires HR mediation. "
                  "Step 1 (manager informal) already attempted. Escalate to Step 2: HR-facilitated mediation session. "
                  "Recommend scheduling within 5 working days per policy. Treat as confidential.",
              decision="escalate_to_human", ago_h=17)
    _notif("hr001", "HR Action Required: Team Conflict Grievance",
           "Sarah Manager reported a team conflict. Grievance Procedure Step 2 — HR mediation required.", "approval_required", "TK-M002", 17)

    _ticket("TK-M003", "Promotion request for Maria Engineer",
            "Maria has exceeded her targets for 3 consecutive quarters. Requesting a promotion to Lead Engineer.",
            "salary", "medium", "WAITING_APPROVAL", "mgr001", created_ago_h=40)
    _event("TK-M003", "TRIAGED",       "Intake agent: category=salary, intent=promotion, confidence=0.87", "intake_triage", 39)
    _event("TK-M003", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (promotion — HR approval required)", "orchestrator", 39)
    _approval("TK-M003", "mgr001", "hr001", "PENDING",
              "Promotion requires HR + compensation band review",
              rec="Agent (policy_compliance): Compensation Policy v3.0 — promotions require HR review for headcount "
                  "approval, compensation band alignment, and equity check across the team. "
                  "Verify: performance review on file (3 consecutive quarters above target confirmed). "
                  "Recommend APPROVE — strong performance record meets promotion criteria.",
              decision="escalate_to_human", ago_h=39)
    _notif("hr001", "Promotion Request: Maria Engineer → Lead Engineer",
           "Sarah Manager requests promotion for Maria Engineer. Agent: strong performance record, recommend approval.", "approval_required", "TK-M003", 39)

    # ══════════════════════════════════════════════════════════════════════════
    # MANAGER TICKETS (mgr002 — James)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-M004", "New product designer onboarding — Kim Lee",
            "Kim Lee (UX Designer) starts Jan 13. Needs Figma license, Slack, JIRA, design system access.",
            "onboarding", "medium", "RESOLVED", "mgr002", created_ago_h=80)
    _event("TK-M004", "TRIAGED",  "Intake agent: category=onboarding, confidence=0.93", "intake_triage", 79)
    _event("TK-M004", "RESOLVED", "Workflow agent: Onboarding completed — Figma, Slack, JIRA provisioned.", "workflow_execution", 78)

    _ticket("TK-M005", "Team budget increase request for Q1",
            "Product team needs additional $15k training budget for Q1 AI upskilling program.",
            "policy", "medium", "WAITING_APPROVAL", "mgr002", created_ago_h=14)
    _event("TK-M005", "TRIAGED",       "Intake agent: category=policy, confidence=0.86", "intake_triage", 13)
    _event("TK-M005", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL", "orchestrator", 13)
    _approval("TK-M005", "mgr002", "hr002", "PENDING",
              "Budget increase request requires HR review",
              rec="Agent: Benefits Policy v2.0 — training budget is $2000/year/employee. Team of 8 = $16k standard. "
                  "$15k additional exceeds standard allocation. Requires HR + Finance co-approval.",
              decision="escalate_to_human", ago_h=13)
    _notif("hr002", "Budget Request: Product Team Q1 Training",
           "James Manager requests $15k additional training budget. Agent: exceeds standard allocation.", "approval_required", "TK-M005", 13)

    # ══════════════════════════════════════════════════════════════════════════
    # MANAGER TICKETS (mgr003 — Anita)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-M006", "Transfer request — Raj Analyst to Data Science",
            "Raj wants to move from Finance Analytics to the Data Science team effective Feb 1.",
            "policy", "medium", "WAITING_APPROVAL", "mgr003", created_ago_h=22)
    _event("TK-M006", "TRIAGED",       "Intake agent: category=policy, confidence=0.84", "intake_triage", 21)
    _event("TK-M006", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL", "orchestrator", 21)
    _approval("TK-M006", "mgr003", "hr003", "PENDING",
              "Internal transfer requires HR approval",
              rec="Agent: Internal transfers require HR sign-off for headcount adjustment, "
                  "compensation band review, and receiving manager agreement. Raj's performance is strong.",
              decision="escalate_to_human", ago_h=21)
    _notif("hr003", "Internal Transfer: Raj Analyst → Data Science",
           "Anita Manager requests transfer for Raj. Requires HR approval and receiving manager sign-off.", "approval_required", "TK-M006", 21)

    # ══════════════════════════════════════════════════════════════════════════
    # HR TICKETS (hr001 — David)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-H001", "GDPR data subject access request — ex-employee",
            "Former employee James Wilson submitted a formal DSAR. Deadline: 30 days from Dec 1.",
            "compliance", "urgent", "IN_PROGRESS", "hr001", created_ago_h=48)
    _event("TK-H001", "TRIAGED",       "Intake agent: category=compliance, priority=urgent, confidence=0.94", "intake_triage", 47)
    _event("TK-H001", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (data_access — DPO required)", "orchestrator", 47)
    _event("TK-H001", "STATUS_CHANGE", "Status: WAITING_APPROVAL → IN_PROGRESS (David HR approved, DPO notified)", "hr001", 24)
    _run("run-h001-a", "TK-H001", "COMPLETED", "completed", ago_h=47, steps=[
        {"name": "triage",       "agent": "intake_triage",     "tokens": 230, "ms": 980,
         "output": {"category": "compliance", "intent": "data_access", "priority": "urgent", "confidence": 0.94}},
        {"name": "approval_gate","agent": "approval_gatekeeper","tokens": 0,  "ms": 10,
         "output": {"action": "data_access", "approver_role": "hr",
                    "policy_note": "GDPR DSAR: 30-day response window. DPO sign-off required for sensitive categories."}},
    ])

    _ticket("TK-H002", "Termination paperwork — Raj Analyst",
            "Raj has resigned effective Jan 15. Need offboarding: access revocation, final settlement, exit interview.",
            "compliance", "high", "WAITING_APPROVAL", "hr001", created_ago_h=20)
    _event("TK-H002", "TRIAGED",       "Intake agent: category=compliance, intent=termination, confidence=0.96", "intake_triage", 19)
    _event("TK-H002", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (termination — HR co-approval)", "orchestrator", 19)
    _approval("TK-H002", "hr001", "admin001", "PENDING",
              "Termination requires HR + Admin co-approval for system access revocation",
              rec="Agent (policy_compliance): Termination Policy — offboarding checklist: "
                  "(1) Revoke all system access on last day, "
                  "(2) Process final settlement within 3 business days, "
                  "(3) Schedule exit interview, "
                  "(4) Collect company equipment. "
                  "IT access revocation requires Admin co-approval. Last day: Jan 15.",
              decision="escalate_to_human", ago_h=19)
    _notif("admin001", "Co-approval Required: Employee Termination",
           "David HR processing Raj Analyst termination. Admin co-approval needed for access revocation.", "approval_required", "TK-H002", 19)

    _ticket("TK-H003", "Annual salary review — Engineering team",
            "Initiating March salary review cycle for Platform Engineering (6 employees).",
            "salary", "medium", "IN_PROGRESS", "hr001", created_ago_h=72)
    _event("TK-H003", "TRIAGED",       "Intake agent: category=salary, priority=medium, confidence=0.90", "intake_triage", 71)
    _event("TK-H003", "STATUS_CHANGE", "Status: TRIAGED → IN_PROGRESS (task decomposition initiated)", "task_decomposition", 70)
    _event("TK-H003", "TASK_CREATED",  "Subtask created: Payroll review — Platform Engineering compensation bands", "task_decomposition", 70)
    _event("TK-H003", "TASK_CREATED",  "Subtask created: HR review — performance ratings and equity check", "task_decomposition", 70)

    # ══════════════════════════════════════════════════════════════════════════
    # HR TICKETS (hr002 — Priya)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-H004", "Workplace harassment complaint — confidential",
            "Anonymous report of inappropriate behaviour in the Sales department. Requires formal investigation.",
            "grievance", "urgent", "IN_PROGRESS", "hr002", created_ago_h=16)
    _event("TK-H004", "TRIAGED",       "Intake agent: category=grievance, priority=urgent, confidence=0.97, SENSITIVE", "intake_triage", 15)
    _event("TK-H004", "STATUS_CHANGE", "Status: TRIAGED → IN_PROGRESS (grievance — HR-only, confidential)", "hr002", 14)
    _notif("hr002", "CONFIDENTIAL: Harassment Complaint Filed",
           "Anonymous harassment report in Sales. Formal investigation required per Grievance Procedure v1.2.", "escalation", "TK-H004", 15)

    _ticket("TK-H005", "New employee orientation schedule — January batch",
            "5 new employees joining in January. Need orientation slots, buddy assignments, and IT provisioning.",
            "onboarding", "medium", "RESOLVED", "hr002", created_ago_h=100)
    _event("TK-H005", "TRIAGED",  "Intake agent: category=onboarding, confidence=0.92", "intake_triage", 99)
    _event("TK-H005", "RESOLVED", "Workflow agent: 5 orientation slots scheduled, buddies assigned, IT provisioning tickets created.", "workflow_execution", 96)

    # ══════════════════════════════════════════════════════════════════════════
    # HR TICKETS (hr003 — Michael)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-H006", "Background check — new hire Alex Chen",
            "Pre-employment background check and reference verification for Alex Chen (Engineering).",
            "compliance", "high", "RESOLVED", "hr003", created_ago_h=65)
    _event("TK-H006", "TRIAGED",  "Intake agent: category=compliance, confidence=0.91", "intake_triage", 64)
    _event("TK-H006", "RESOLVED", "Background check complete. All clear — no issues found.", "hr003", 50)

    _ticket("TK-H007", "Update employee handbook — remote work section",
            "Legal reviewed the remote work section. Need to update policy v1.0 → v1.1 with new provisions.",
            "policy", "low", "IN_PROGRESS", "hr003", created_ago_h=45)
    _event("TK-H007", "TRIAGED",       "Intake agent: category=policy, confidence=0.88", "intake_triage", 44)
    _event("TK-H007", "STATUS_CHANGE", "Status: TRIAGED → IN_PROGRESS", "hr003", 43)

    # ══════════════════════════════════════════════════════════════════════════
    # PAYROLL TICKETS (payroll001 — Lisa)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-P001", "Salary adjustment — John Employee +8%",
            "Manager-approved 8% merit increase for John Employee. Effective Feb 1.",
            "salary", "medium", "WAITING_APPROVAL", "payroll001", created_ago_h=10)
    _event("TK-P001", "TRIAGED",       "Intake agent: category=salary, intent=salary_change, confidence=0.93", "intake_triage", 9)
    _event("TK-P001", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (salary_change — HR required)", "orchestrator", 9)
    _approval("TK-P001", "payroll001", "hr001", "PENDING",
              "Salary adjustment requires HR co-approval",
              rec="Agent (policy_compliance): Compensation Policy v3.0 — merit increases require both manager approval "
                  "(already obtained) and HR co-approval for equity review and budget sign-off. "
                  "8% increase is within the standard merit band (5–10%). Recommend APPROVE.",
              decision="escalate_to_human", ago_h=9)
    _notif("hr001", "Salary Adjustment: John Employee +8%",
           "Lisa Payroll submitted salary increase request for John Employee. Agent: within merit band, recommend approval.", "approval_required", "TK-P001", 9)

    _ticket("TK-P002", "Bank details update — Maria Engineer",
            "Maria Engineer requests bank account change for salary deposit.",
            "salary", "high", "WAITING_APPROVAL", "payroll001", created_ago_h=5)
    _event("TK-P002", "TRIAGED",       "Intake agent: category=salary, priority=high, confidence=0.95", "intake_triage", 4)
    _event("TK-P002", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL (bank details — identity verification required)", "orchestrator", 4)
    _approval("TK-P002", "payroll001", "hr001", "PENDING",
              "Bank detail change requires identity verification + HR approval",
              rec="Agent (policy_compliance): Compensation Policy v3.0 — bank detail changes require: "
                  "(1) identity verification via two forms of ID, "
                  "(2) HR co-approval, "
                  "(3) 3-business-day freeze before first payment to new account. "
                  "HIGH RISK: verify employee identity in person or via secure video call before proceeding.",
              decision="escalate_to_human", ago_h=4)
    _notif("hr001", "URGENT: Bank Detail Change — Identity Verification Required",
           "Maria Engineer requests bank account update. Policy requires identity verification before HR approval.", "approval_required", "TK-P002", 4)

    _ticket("TK-P003", "Overtime payment — December crunch",
            "Three engineers worked overtime in December (>40h/week). Need to process 1.5x rate payments.",
            "salary", "medium", "RESOLVED", "payroll001", created_ago_h=96)
    _event("TK-P003", "TRIAGED",   "Intake agent: category=salary, confidence=0.88", "intake_triage", 95)
    _event("TK-P003", "RESOLVED",  "Payroll processed: 3 overtime payments at 1.5x per Compensation Policy. Total: $4,320. Next pay cycle: Jan 25.", "payroll001", 48)

    _ticket("TK-P004", "Reimbursement — training course fees",
            "5 engineers attended AWS certification training ($800 each). Submit for reimbursement.",
            "benefits", "medium", "RESOLVED", "payroll001", created_ago_h=140)
    _event("TK-P004", "TRIAGED",  "Intake agent: category=benefits, action=answer, confidence=0.87", "intake_triage", 139)
    _event("TK-P004", "RESOLVED", "Policy agent: Benefits Policy v2.0 — training budget $2000/year/employee. $800 is within limit. Submit receipts via Expenses portal. Payroll will reimburse in next cycle.", "policy_compliance", 139)

    # ══════════════════════════════════════════════════════════════════════════
    # PAYROLL TICKETS (payroll002 — Tom)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-P005", "Year-end tax forms — W-2 distribution",
            "Prepare and distribute W-2 forms for all US-based employees by Jan 31 deadline.",
            "salary", "high", "IN_PROGRESS", "payroll002", created_ago_h=36)
    _event("TK-P005", "TRIAGED",       "Intake agent: category=salary, confidence=0.90", "intake_triage", 35)
    _event("TK-P005", "STATUS_CHANGE", "Status: TRIAGED → IN_PROGRESS", "payroll002", 34)

    _ticket("TK-P006", "Bonus payout — Q4 performance bonuses",
            "Process Q4 performance bonuses for 12 employees. Total: $48,000. Requires HR + Finance sign-off.",
            "salary", "high", "WAITING_APPROVAL", "payroll002", created_ago_h=18)
    _event("TK-P006", "TRIAGED",       "Intake agent: category=salary, confidence=0.92", "intake_triage", 17)
    _event("TK-P006", "STATUS_CHANGE", "Status: TRIAGED → WAITING_APPROVAL", "orchestrator", 17)
    _approval("TK-P006", "payroll002", "hr002", "PENDING",
              "Bonus payout requires HR co-approval",
              rec="Agent: Compensation Policy v3.0 — bonuses require manager sign-off (obtained) + HR review "
                  "for equity and budget compliance. $48k total across 12 employees ($4k avg) is within band.",
              decision="escalate_to_human", ago_h=17)
    _notif("hr002", "Bonus Payout: Q4 Performance — $48k",
           "Tom Payroll requests Q4 bonus processing for 12 employees. Agent: within standard band.", "approval_required", "TK-P006", 17)

    # ══════════════════════════════════════════════════════════════════════════
    # PAYROLL TICKETS (payroll003 — Nina)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-P007", "Currency conversion — UK employee salary",
            "Maria Engineer (UK) salary needs GBP conversion update due to exchange rate change.",
            "salary", "medium", "RESOLVED", "payroll003", created_ago_h=55)
    _event("TK-P007", "TRIAGED",  "Intake agent: category=salary, confidence=0.87", "intake_triage", 54)
    _event("TK-P007", "RESOLVED", "Exchange rate updated: 1 GBP = 1.27 USD. Payslip recalculated for January.", "payroll003", 50)

    _ticket("TK-P008", "Pension contributions audit — Q4",
            "Quarterly audit of employer pension contributions for UK-based employees.",
            "compliance", "medium", "IN_PROGRESS", "payroll003", created_ago_h=28)
    _event("TK-P008", "TRIAGED",       "Intake agent: category=compliance, confidence=0.89", "intake_triage", 27)
    _event("TK-P008", "STATUS_CHANGE", "Status: TRIAGED → IN_PROGRESS", "payroll003", 26)

    # ══════════════════════════════════════════════════════════════════════════
    # ADMIN TICKETS
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-A001", "Data breach — shared drive exposed employee data",
            "A shared Google Drive folder containing employee salary data was accidentally made public for 2 hours.",
            "compliance", "urgent", "IN_PROGRESS", "hr001", created_ago_h=3)
    _event("TK-A001", "TRIAGED",       "Intake agent: category=compliance, priority=urgent, confidence=0.98", "intake_triage", 2)
    _event("TK-A001", "STATUS_CHANGE", "ESCALATED to Admin + HR. Incident response protocol activated.", "admin001", 2)
    _notif("admin001", "URGENT: Data Breach Incident",
           "Potential GDPR breach — employee salary data exposed. Incident response required immediately.", "escalation", "TK-A001", 3)
    _notif("hr001",    "URGENT: Data Breach Incident",
           "Shared drive exposed salary data for 2 hours. Admin + HR incident response required.", "escalation", "TK-A001", 3)

    _ticket("TK-A002", "Agent system health check",
            "Monthly verification that all 10 agents are operational and within token budget thresholds.",
            "compliance", "low", "RESOLVED", "admin001", created_ago_h=168)
    _event("TK-A002", "RESOLVED", "Admin verification: all 10 agents healthy. Portkey gateway: 99.8% uptime. Avg triage latency: 820ms. Token usage within budget.", "admin001", 120)

    # ══════════════════════════════════════════════════════════════════════════
    # APPROVED & RESOLVED APPROVALS (history)
    # ══════════════════════════════════════════════════════════════════════════

    _ticket("TK-OLD1", "1 day casual leave — medical appointment",
            "Doctor's appointment tomorrow morning.",
            "leave", "low", "RESOLVED", "emp001", created_ago_h=240)
    _event("TK-OLD1", "AGENT_DECISION","Agent: AUTO-APPROVED 1d casual leave. Balance: 5 days. Within threshold.", "leave_agent", 239)
    _event("TK-OLD1", "RESOLVED",      "Auto-approved by agent.", "leave_agent", 239)

    _ticket("TK-OLD2", "Salary review — emp002 +5%",
            "Annual merit review: Maria Engineer +5% to $89,250 effective March 1.",
            "salary", "medium", "RESOLVED", "payroll001", created_ago_h=720)
    _event("TK-OLD2", "TRIAGED",       "Intake agent: salary_change, confidence=0.91", "intake_triage", 719)
    _event("TK-OLD2", "STATUS_CHANGE", "WAITING_APPROVAL → APPROVED by hr001", "hr001", 700)
    _event("TK-OLD2", "RESOLVED",      "Salary adjustment processed: Maria Engineer $85,000 → $89,250 (effective March 1).", "payroll001", 698)
    _approval("TK-OLD2", "payroll001", "hr001", "APPROVED",
              "Annual merit review — 5% increase within policy band",
              rec="Agent: 5% increase within standard merit band (5-10%). Prior year performance: exceeded targets. RECOMMEND APPROVE.",
              decision="escalate_to_human", ago_h=720, resolved_ago_h=700)

    # ══════════════════════════════════════════════════════════════════════════
    # NOTIFICATIONS
    # ══════════════════════════════════════════════════════════════════════════

    _notif("emp001", "Leave Request Submitted",          "Your 5-day leave request (TK-E002) is with Sarah Manager for approval.",              "info",              "TK-E002", 5)
    _notif("emp001", "Ticket Resolved: Slack Reset",     "TK-E003 resolved — password reset link sent to your email.",                         "success",           "TK-E003", 71)
    _notif("emp001", "Policy Answer: Remote Work",       "TK-E005 answered — 2 days WFH without approval; 3 days needs manager sign-off.",      "success",           "TK-E005", 95)
    _notif("emp002", "Sick Leave Auto-Approved",         "TK-E006: 3 days sick leave approved by agent. Feel better soon!",                    "success",           "TK-E006", 35)
    _notif("emp002", "VPN Request Pending",              "TK-E007: VPN access request is awaiting manager approval.",                           "info",              "TK-E007", 7)
    _notif("emp003", "Payslip Query Raised",             "TK-E009: Payslip discrepancy reported — HR + Payroll are reviewing.",                 "info",              "TK-E009", 29)
    _notif("mgr001", "2 Approvals Waiting",              "You have 2 pending approvals: leave (TK-E002) and VPN (TK-E007).",                    "warning",           None,       3)
    _notif("mgr002", "1 Approval Waiting",               "Budget increase request (TK-M005) is pending your team's HR review.",                 "info",              "TK-M005", 13)
    _notif("mgr003", "Transfer Request Submitted",       "Raj Analyst transfer request (TK-M006) is with HR for approval.",                     "info",              "TK-M006", 21)
    _notif("hr001",  "4 Approvals Waiting",              "You have 4 pending HR approvals across salary, grievance, and promotion.",            "warning",           None,       2)
    _notif("hr002",  "2 Items Requiring Attention",      "Harassment investigation (TK-H004) + bonus payout (TK-P006) need your review.",      "warning",           None,       4)
    _notif("hr003",  "Transfer Request Assigned",        "Internal transfer request for Raj Analyst (TK-M006) assigned to you.",                "approval_required", "TK-M006", 21)
    _notif("payroll002", "Tax Forms Due",                "W-2 distribution deadline Jan 31. TK-P005 in progress.",                              "warning",           "TK-P005", 35)
    _notif("payroll003", "Pension Audit Underway",       "Q4 pension contributions audit (TK-P008) is in progress.",                            "info",              "TK-P008", 27)
    _notif("admin001","System: 15 agent runs today",     "Agent pipeline processed 15 tickets. 3 auto-approved, 7 escalated, 5 resolved.",      "info",              None,       1)

    db.commit()
    db.close()
    print("Seed complete — all demo data loaded.")
    print()
    print("  ┌────────────────────────────────────────────────────┐")
    print("  │  CREDENTIALS (all passwords: demo123)              │")
    print("  ├──────────────┬──────────────────┬─────────────────┤")
    print("  │ Role         │ Username         │ Name            │")
    print("  ├──────────────┼──────────────────┼─────────────────┤")
    print("  │ Employee     │ emp001           │ John Employee   │")
    print("  │ Employee     │ emp002           │ Maria Engineer  │")
    print("  │ Employee     │ emp003           │ Raj Analyst     │")
    print("  │ Manager      │ mgr001           │ Sarah Manager   │")
    print("  │ Manager      │ mgr002           │ James Manager   │")
    print("  │ Manager      │ mgr003           │ Anita Manager   │")
    print("  │ HR Officer   │ hr001            │ David HR        │")
    print("  │ HR Officer   │ hr002            │ Priya HR        │")
    print("  │ HR Officer   │ hr003            │ Michael HR      │")
    print("  │ Payroll      │ payroll001       │ Lisa Payroll    │")
    print("  │ Payroll      │ payroll002       │ Tom Payroll     │")
    print("  │ Payroll      │ payroll003       │ Nina Payroll    │")
    print("  │ Admin        │ admin001         │ Admin User      │")
    print("  └──────────────┴──────────────────┴─────────────────┘")


if __name__ == "__main__":
    seed()
