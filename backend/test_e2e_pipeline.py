"""
HireDesk — End-to-End Agent & Orchestrator Pipeline Test
=========================================================
Tests the complete workflow:
  1. Ticket Creation  → stored in PostgreSQL
  2. Triage Orchestrator (Orchestrator 1) → classifies category, priority, sensitivity
  3. Case Orchestrator (Orchestrator 2) → picks the right subagent
  4. Subagent Execution (8 agents) → processes the ticket
  5. Decision Engine → resolved / needs_approval / escalated
  6. Audit Trail → case events logged in DB
  7. DB Verification → confirm everything is persisted

Run:  .venv\\Scripts\\python.exe test_e2e_pipeline.py
"""
import sys
import os
import json
import asyncio
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import create_tables, get_session, DATABASE_URL
from db.Models import Ticket, CaseEvent, Run, RunStep

# ─── Colors for terminal output ───────────────────────────────
class C:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    END = "\033[0m"

def ok(msg):   print(f"  {C.GREEN}PASS{C.END}  {msg}")
def fail(msg): print(f"  {C.RED}FAIL{C.END}  {msg}")
def info(msg): print(f"  {C.CYAN}INFO{C.END}  {msg}")
def step(n, msg): print(f"\n{C.BOLD}{C.BLUE}[Step {n}]{C.END} {C.BOLD}{msg}{C.END}")

# ─── Test Scenarios ────────────────────────────────────────────
TEST_TICKETS = [
    {
        "id": "E2E-001", "title": "My salary was not deposited",
        "description": "December salary missing from my bank account",
        "category": "salary", "owner": "emp001",
        "expect_category": "salary", "expect_agent": "Payroll Agent",
    },
    {
        "id": "E2E-002", "title": "How many leave days do I have left?",
        "description": "Want to check my annual leave balance before planning vacation",
        "category": "leave", "owner": "emp001",
        "expect_category": "leave", "expect_agent": "Leave Agent",
    },
    {
        "id": "E2E-003", "title": "Cannot login to HR portal",
        "description": "Getting 403 forbidden error when accessing the new HR system",
        "category": "access", "owner": "emp001",
        "expect_category": "access", "expect_agent": "Access Agent",
    },
    {
        "id": "E2E-004", "title": "What is the remote work policy?",
        "description": "Can I work from home 3 days a week?",
        "category": "policy", "owner": "emp001",
        "expect_category": "policy", "expect_agent": "Policy Agent",
    },
    {
        "id": "E2E-005", "title": "Health insurance enrollment",
        "description": "I want to add my spouse to the health insurance plan",
        "category": "benefits", "owner": "emp001",
        "expect_category": "benefits", "expect_agent": "Benefits Agent",
    },
    {
        "id": "E2E-006", "title": "New employee starting Monday",
        "description": "Need system setup and orientation for new team member",
        "category": "onboarding", "owner": "mgr001",
        "expect_category": "onboarding", "expect_agent": "Onboarding Agent",
    },
    {
        "id": "E2E-007", "title": "GDPR data subject access request",
        "description": "Employee requesting all personal data under GDPR rights",
        "category": "compliance", "owner": "emp001",
        "expect_category": "compliance", "expect_agent": "Compliance Agent",
    },
    {
        "id": "E2E-008", "title": "Workplace harassment complaint",
        "description": "I need to report inappropriate behavior from a colleague",
        "category": "grievance", "owner": "emp001",
        "expect_category": "grievance", "expect_agent": "Grievance Agent",
    },
]


async def run_tests():
    print(f"\n{C.BOLD}{'=' * 70}{C.END}")
    print(f"{C.BOLD}  HireDesk — End-to-End Agent Pipeline Test{C.END}")
    print(f"{C.BOLD}{'=' * 70}{C.END}")
    db_display = DATABASE_URL.split("@")[1] if "@" in DATABASE_URL else DATABASE_URL
    info(f"Database: {db_display}")
    info(f"Test tickets: {len(TEST_TICKETS)}")
    info(f"Timestamp: {datetime.utcnow().isoformat()}")

    # ─── Step 1: Ensure tables exist ───────────────────────────
    step(1, "Database Setup")
    create_tables()
    session = get_session()
    ok("Tables verified in PostgreSQL")

    # Clean up any previous E2E test data
    session.query(CaseEvent).filter(CaseEvent.ticket_id.like("E2E-%")).delete(synchronize_session=False)
    session.query(Ticket).filter(Ticket.id.like("E2E-%")).delete(synchronize_session=False)
    session.commit()
    ok("Previous E2E test data cleaned")

    # ─── Step 2: Import agents ─────────────────────────────────
    step(2, "Agent Import Verification")
    from app.agents.triage_agent import triage_ticket
    ok("Triage Orchestrator imported")
    from app.agents.orchestrator import orchestrate_case
    ok("Case Orchestrator imported")
    from app.agents.payroll_agent import process_payroll_request
    from app.agents.leave_agent import process_leave_request
    from app.agents.policy_agent import answer_policy_question
    from app.agents.access_agent import process_access_request
    from app.agents.benefits_agent import process_benefits_request
    from app.agents.onboarding_agent import process_onboarding_request
    from app.agents.compliance_agent import process_compliance_request
    from app.agents.grievance_agent import process_grievance
    ok("All 8 subagents imported")

    # ─── Step 3: Run each ticket through the full pipeline ─────
    step(3, "Full Pipeline Execution (8 test tickets)")
    passed = 0
    failed_tests = []

    for i, scenario in enumerate(TEST_TICKETS):
        ticket_data = {
            "id": scenario["id"],
            "title": scenario["title"],
            "description": scenario["description"],
            "category": scenario["category"],
            "owner": scenario["owner"],
        }

        print(f"\n  {C.YELLOW}--- Test {i+1}/{len(TEST_TICKETS)}: {scenario['title'][:50]} ---{C.END}")

        # 3a. Triage Orchestrator
        triage_result = triage_ticket(ticket_data)
        triage_cat = triage_result.get("category", "unknown")
        triage_pri = triage_result.get("priority", "unknown")
        triage_model = triage_result.get("model", "unknown")
        sensitive = triage_result.get("sensitive", False)

        cat_match = triage_cat == scenario["expect_category"]
        if cat_match:
            ok(f"Triage: category={triage_cat}, priority={triage_pri}, sensitive={sensitive}, model={triage_model}")
        else:
            fail(f"Triage: expected {scenario['expect_category']}, got {triage_cat}")
            failed_tests.append(scenario["id"])

        # 3b. Full orchestrator pipeline (Triage → Case → Subagent → Decision)
        result = await orchestrate_case(ticket_data)
        agent_name = result.get("assigned_agent", "unknown")
        decision = result.get("decision", "unknown")
        agent_result = result.get("agent_result", {})
        trace = result.get("trace", [])

        agent_match = agent_name == scenario["expect_agent"]
        if agent_match:
            ok(f"Case Orchestrator: assigned → {agent_name}")
        else:
            fail(f"Case Orchestrator: expected {scenario['expect_agent']}, got {agent_name}")
            failed_tests.append(scenario["id"])

        # Show agent result summary
        summary = agent_result.get("summary", agent_result.get("response", ""))
        if isinstance(summary, str) and len(summary) > 100:
            summary = summary[:100] + "..."
        info(f"Agent response: {summary}")
        info(f"Decision: {C.BOLD}{decision}{C.END}")

        # 3c. Store in PostgreSQL
        db_ticket = Ticket(
            id=scenario["id"],
            title=scenario["title"],
            description=scenario["description"],
            category=triage_cat,
            priority=triage_pri,
            status=decision,
            owner=scenario["owner"],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        session.add(db_ticket)

        # Audit events
        for t in trace:
            event = CaseEvent(
                ticket_id=scenario["id"],
                event_type=t.get("step", "UNKNOWN").upper(),
                description=json.dumps(t.get("result", {}), default=str)[:500],
                user_id="system",
                occurred_at=datetime.utcnow(),
            )
            session.add(event)

        session.commit()
        ok(f"Stored in DB: ticket + {len(trace)} audit events")

        if cat_match and agent_match:
            passed += 1

    # ─── Step 4: Verify DB persistence ─────────────────────────
    step(4, "Database Verification")
    db_tickets = session.query(Ticket).filter(Ticket.id.like("E2E-%")).all()
    db_events = session.query(CaseEvent).filter(CaseEvent.ticket_id.like("E2E-%")).all()

    if len(db_tickets) == len(TEST_TICKETS):
        ok(f"{len(db_tickets)} tickets persisted in PostgreSQL")
    else:
        fail(f"Expected {len(TEST_TICKETS)} tickets, found {len(db_tickets)}")

    if len(db_events) > 0:
        ok(f"{len(db_events)} audit events persisted in PostgreSQL")
    else:
        fail("No audit events found")

    # Show DB summary
    print(f"\n  {C.CYAN}DB Contents:{C.END}")
    print(f"  {'ID':<10} {'Category':<12} {'Priority':<10} {'Status':<18} {'Agent'}")
    print(f"  {'—'*10} {'—'*12} {'—'*10} {'—'*18} {'—'*20}")
    for t in db_tickets:
        # Find the matching test to get agent name
        matching = [s for s in TEST_TICKETS if s["id"] == t.id]
        agent = matching[0]["expect_agent"] if matching else "—"
        print(f"  {t.id:<10} {t.category:<12} {t.priority:<10} {t.status:<18} {agent}")

    # ─── Step 5: Trace walkthrough ─────────────────────────────
    step(5, "Pipeline Trace (sample: E2E-001)")
    sample_events = session.query(CaseEvent).filter(CaseEvent.ticket_id == "E2E-001").order_by(CaseEvent.id).all()
    for e in sample_events:
        icon = {"TRIAGE": "🔍", "SUBAGENT": "🤖", "DECISION": "⚖️"}.get(e.event_type, "📋")
        print(f"  {icon} [{e.event_type}] {e.description[:80]}")

    # ─── Summary ───────────────────────────────────────────────
    print(f"\n{C.BOLD}{'=' * 70}{C.END}")
    total = len(TEST_TICKETS)
    if passed == total:
        print(f"  {C.GREEN}{C.BOLD}ALL {total} TESTS PASSED{C.END}")
    else:
        print(f"  {C.YELLOW}{passed}/{total} tests passed{C.END}")
        if failed_tests:
            print(f"  {C.RED}Failed: {', '.join(failed_tests)}{C.END}")

    print(f"\n  Pipeline:  Triage Orchestrator → Case Orchestrator → 8 Subagents → Decision")
    print(f"  Database:  {len(db_tickets)} tickets + {len(db_events)} events in PostgreSQL")
    print(f"  Agents:    Payroll, Leave, Policy, Access, Benefits, Onboarding, Compliance, Grievance")
    print(f"  View in DBeaver:  SELECT * FROM tickets WHERE id LIKE 'E2E-%';")
    print(f"{'=' * 70}\n")

    session.close()


if __name__ == "__main__":
    asyncio.run(run_tests())
