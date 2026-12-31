"""Initialize the SQLite database, create tables, and seed with demo data."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from db.database import create_tables, get_session, DATABASE_URL
from db.Models import User, Ticket, CaseEvent, Policy, Approval

print("=" * 60)
print("  HireDesk — Database Setup")
print("=" * 60)
db_display = DATABASE_URL.split("@")[1] if "@" in DATABASE_URL else DATABASE_URL
print(f"\nDatabase: {db_display}")

# Step 1: Create all tables
print("\n[1/3] Creating tables...")
create_tables()

# Step 2: Seed users
print("[2/3] Seeding demo users and policies...")
session = get_session()

existing_users = session.query(User).count()
if existing_users > 0:
    print(f"  -> {existing_users} users already exist, skipping user seed.")
else:
    users = [
        User(username="emp001", email="john@hiredesk.com", full_name="John Employee", role="employee", department="Engineering", country="USA"),
        User(username="mgr001", email="sarah@hiredesk.com", full_name="Sarah Manager", role="manager", department="Engineering", country="USA"),
        User(username="hr001", email="david@hiredesk.com", full_name="David HR", role="hr", department="Human Resources", country="USA"),
        User(username="payroll001", email="lisa@hiredesk.com", full_name="Lisa Payroll", role="payroll", department="Finance", country="USA"),
        User(username="admin001", email="admin@hiredesk.com", full_name="Admin User", role="admin", department="IT", country="USA"),
    ]
    session.add_all(users)
    session.commit()
    print(f"  -> Seeded {len(users)} users")

existing_policies = session.query(Policy).count()
if existing_policies > 0:
    print(f"  -> {existing_policies} policies already exist, skipping.")
else:
    policies = [
        Policy(version="2.1", title="Leave Policy", content="Annual leave: 20 days/year. Sick leave: 10 days/year. Casual: 5 days. Carry forward max 5 days. Notice: 3 days for planned leave.", country="USA"),
        Policy(version="3.0", title="Compensation Policy", content="Salary reviews: annually in March. Adjustments require manager + HR approval. Pay cycle: monthly, 25th. Overtime: 1.5x for >40h/week.", country="USA"),
        Policy(version="1.5", title="IT Access Policy", content="New joiners: access within 48h. Password reset: self-service or IT ticket. VPN: manager approval required.", country="USA"),
        Policy(version="2.0", title="Benefits Policy", content="Health insurance: 80% covered. Dental: optional. Gym: $50/month. Training budget: $2000/year. WFH equipment: $500 one-time.", country="USA"),
        Policy(version="4.0", title="Compliance Handbook", content="Data protection: GDPR compliant. Background checks: mandatory for finance. Code of conduct: reviewed annually.", country="USA"),
        Policy(version="1.2", title="Grievance Procedure", content="Step 1: Raise with manager. Step 2: HR mediation. Step 3: Formal investigation. Step 4: Appeal panel. 5 days per step.", country="USA"),
        Policy(version="2.3", title="Onboarding Checklist", content="Day 1: IT setup, badge. Week 1: Team intros, buddy. Month 1: Role training. Month 3: Probation review.", country="USA"),
    ]
    session.add_all(policies)
    session.commit()
    print(f"  -> Seeded {len(policies)} policies")

# Step 3: Seed sample tickets
print("[3/3] Seeding sample tickets...")
existing_tickets = session.query(Ticket).count()
if existing_tickets > 0:
    print(f"  -> {existing_tickets} tickets already exist, skipping.")
else:
    now = datetime.utcnow()
    tickets = [
        Ticket(id="TK-000001", title="Salary not deposited this month", description="My December salary hasn't been deposited. Please check.", category="salary", priority="urgent", status="ESCALATED", owner="emp001", created_at=now - timedelta(days=5)),
        Ticket(id="TK-000002", title="Leave balance check", description="How many vacation days do I have remaining?", category="leave", priority="medium", status="RESOLVED", owner="emp001", created_at=now - timedelta(days=3)),
        Ticket(id="TK-000003", title="Cannot login to HR system", description="Getting 403 error when accessing the new HR portal.", category="access", priority="high", status="IN_PROGRESS", owner="emp001", assigned_to="admin001", created_at=now - timedelta(days=2)),
        Ticket(id="TK-000004", title="Parental leave policy question", description="What is the paternity leave duration?", category="policy", priority="low", status="RESOLVED", owner="mgr001", created_at=now - timedelta(days=7)),
        Ticket(id="TK-000005", title="Health insurance enrollment", description="I want to add my spouse to the insurance plan.", category="benefits", priority="medium", status="WAITING_APPROVAL", owner="emp001", assigned_to="hr001", created_at=now - timedelta(days=1)),
        Ticket(id="TK-000006", title="Salary adjustment request", description="Request for annual salary review and adjustment.", category="salary", priority="high", status="WAITING_APPROVAL", owner="emp001", assigned_to="payroll001", created_at=now - timedelta(days=4)),
        Ticket(id="TK-000007", title="New joiner onboarding", description="New employee starting next Monday, need system setup.", category="onboarding", priority="high", status="IN_PROGRESS", owner="mgr001", assigned_to="admin001", created_at=now - timedelta(days=1)),
        Ticket(id="TK-000008", title="GDPR data request", description="Employee requesting all personal data under GDPR rights.", category="compliance", priority="urgent", status="ESCALATED", owner="emp001", assigned_to="hr001", created_at=now - timedelta(days=2)),
        Ticket(id="TK-000009", title="VPN access request", description="Need VPN access for remote work from next week.", category="access", priority="medium", status="NEW", owner="emp001", created_at=now - timedelta(hours=6)),
        Ticket(id="TK-000010", title="Workplace harassment report", description="Uncomfortable situation with a colleague that needs attention.", category="grievance", priority="urgent", status="ESCALATED", owner="emp001", assigned_to="hr001", created_at=now - timedelta(hours=3)),
    ]
    session.add_all(tickets)
    session.commit()
    print(f"  -> Seeded {len(tickets)} tickets")

    events = [
        CaseEvent(ticket_id="TK-000001", event_type="CREATED", description="Ticket created by emp001", user_id="emp001", occurred_at=now - timedelta(days=5)),
        CaseEvent(ticket_id="TK-000001", event_type="TRIAGED", description="Classified as salary/urgent by Triage Agent", user_id="system", occurred_at=now - timedelta(days=5, hours=-1)),
        CaseEvent(ticket_id="TK-000001", event_type="ESCALATED", description="Escalated to HR — payroll discrepancy", user_id="system", occurred_at=now - timedelta(days=4)),
        CaseEvent(ticket_id="TK-000002", event_type="CREATED", description="Ticket created by emp001", user_id="emp001", occurred_at=now - timedelta(days=3)),
        CaseEvent(ticket_id="TK-000002", event_type="RESOLVED", description="Leave balance: Annual 20, Sick 10, Casual 5", user_id="system", occurred_at=now - timedelta(days=3, hours=-1)),
        CaseEvent(ticket_id="TK-000003", event_type="CREATED", description="Ticket created by emp001", user_id="emp001", occurred_at=now - timedelta(days=2)),
        CaseEvent(ticket_id="TK-000003", event_type="ASSIGNED", description="Assigned to admin001 (IT)", user_id="system", occurred_at=now - timedelta(days=2, hours=-1)),
    ]
    session.add_all(events)
    session.commit()
    print(f"  -> Seeded {len(events)} case events")

session.close()

print("\n" + "=" * 60)
print("  Setup complete!")
print("=" * 60)
print(f"\n  Database: {db_display}")
print("  To view data:  python view_db.py")
print("  To run server:  python -m uvicorn server:app --reload")
