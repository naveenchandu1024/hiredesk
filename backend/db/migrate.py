"""Create all tables and seed default configuration rows.

Run standalone:  .venv\\Scripts\\python.exe db/migrate.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from db.database import create_tables, get_session, DATABASE_URL
from db.Models import SLAConfig, AgentRegistry

_now = lambda: datetime.now(timezone.utc)


def seed_sla_configs(session):
    if session.query(SLAConfig).count() > 0:
        print("  SLA configs already seeded — skipping.")
        return 0
    rows = [
        SLAConfig(priority="low", target_hours=72, warning_hours=48),
        SLAConfig(priority="medium", target_hours=48, warning_hours=24),
        SLAConfig(priority="high", target_hours=24, warning_hours=12),
        SLAConfig(priority="urgent", target_hours=8, warning_hours=4),
    ]
    session.add_all(rows)
    session.commit()
    print(f"  Seeded {len(rows)} SLA configs.")
    return len(rows)


def seed_agent_registry(session):
    if session.query(AgentRegistry).count() > 0:
        print("  Agent registry already seeded — skipping.")
        return 0
    agents = [
        AgentRegistry(
            name="HR Operations Orchestrator", agent_type="orchestrator",
            owner="system", purpose="Employee lifecycle, onboarding, leave, policy cases",
            tools=["employee_lookup", "policy_search", "ticket_management"],
            model="claude-sonnet-4-20250514", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Payroll & Finance Orchestrator", agent_type="orchestrator",
            owner="system", purpose="Compensation, tax deductions, reimbursements",
            tools=["employee_lookup", "payroll_lookup", "ticket_management"],
            model="claude-sonnet-4-20250514", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Intake & Triage Agent", agent_type="subagent",
            owner="system", purpose="Classify category, priority, and intent from chat or web-form tickets",
            tools=["ticket_management"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Policy & Compliance Agent", agent_type="subagent",
            owner="system", purpose="Check company handbooks and labor laws, draft compliant answers with citations",
            tools=["policy_search"],
            model="claude-sonnet-4-20250514", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Workflow Execution Agent", agent_type="subagent",
            owner="system", purpose="Run deterministic fixed-order steps: provisioning accounts, updating leave balances",
            tools=["employee_lookup", "workflow_engine"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Task Decomposition Agent", agent_type="subagent",
            owner="system", purpose="Split complex multi-department requests into parallel subtasks",
            tools=["ticket_management", "project_management"],
            model="claude-sonnet-4-20250514", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Autonomous Resolution Agent", agent_type="subagent",
            owner="system", purpose="Handle low-risk routine requests independently within strict limits",
            tools=["employee_lookup", "policy_search", "workflow_engine"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Approval Gatekeeper Agent", agent_type="subagent",
            owner="system", purpose="Pause sensitive actions for human manager or HR officer approval",
            tools=["approval_management"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Resilience & State Agent", agent_type="subagent",
            owner="system", purpose="Resolve conflicting outputs, handle partial failures, checkpoint long-running cases",
            tools=["state_management"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
        AgentRegistry(
            name="Audit & Override Agent", agent_type="subagent",
            owner="system", purpose="Log every agent action and reasoning, allow authorized staff to halt and take over",
            tools=["audit_log"],
            model="claude-haiku-4-20250414", version="1.0.0", status="active",
        ),
    ]
    session.add_all(agents)
    session.commit()
    print(f"  Seeded {len(agents)} agents (2 orchestrators + 8 subagents).")
    return len(agents)


def main():
    db_display = DATABASE_URL.split("@")[1] if "@" in DATABASE_URL else DATABASE_URL
    print("=" * 60)
    print("  HireDesk — Database Migration")
    print("=" * 60)
    print(f"\n  Target: {db_display}\n")

    print("[1/3] Creating / updating tables...")
    create_tables()

    session = get_session()
    try:
        print("[2/3] Seeding SLA configurations...")
        seed_sla_configs(session)

        print("[3/3] Seeding agent registry...")
        seed_agent_registry(session)
    finally:
        session.close()

    # Print table summary
    from sqlalchemy import inspect
    from db.database import engine

    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"\n  Tables in database ({len(tables)}):")
    for t in sorted(tables):
        print(f"    - {t}")

    print(f"\n{'=' * 60}")
    print("  Migration complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()
