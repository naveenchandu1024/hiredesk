"""View all data stored in the HireDesk SQLite database."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import get_session, DATABASE_URL
from db.Models import User, Ticket, CaseEvent, Policy, Approval, Notification, Run

db_display = DATABASE_URL.split("@")[1] if "@" in DATABASE_URL else DATABASE_URL
print("=" * 70)
print("  HireDesk — Database Viewer")
print("=" * 70)
print(f"  Database: {db_display}")

session = get_session()

# Users
print("\n" + "-" * 70)
print("  USERS")
print("-" * 70)
users = session.query(User).all()
if users:
    print(f"  {'ID':<5} {'Username':<15} {'Name':<20} {'Role':<12} {'Department':<15} {'Active'}")
    print(f"  {'—'*5} {'—'*15} {'—'*20} {'—'*12} {'—'*15} {'—'*6}")
    for u in users:
        print(f"  {u.id:<5} {u.username:<15} {u.full_name or '':<20} {u.role:<12} {u.department or '':<15} {'Yes' if u.is_active else 'No'}")
else:
    print("  No users found.")

# Tickets
print("\n" + "-" * 70)
print("  TICKETS")
print("-" * 70)
tickets = session.query(Ticket).order_by(Ticket.created_at.desc()).all()
if tickets:
    print(f"  {'ID':<12} {'Title':<35} {'Category':<12} {'Priority':<10} {'Status':<18} {'Owner'}")
    print(f"  {'—'*12} {'—'*35} {'—'*12} {'—'*10} {'—'*18} {'—'*10}")
    for t in tickets:
        title = t.title[:33] + ".." if len(t.title) > 35 else t.title
        print(f"  {t.id:<12} {title:<35} {t.category:<12} {t.priority:<10} {t.status:<18} {t.owner}")
else:
    print("  No tickets found.")

# Case Events
print("\n" + "-" * 70)
print("  CASE EVENTS (latest 15)")
print("-" * 70)
events = session.query(CaseEvent).order_by(CaseEvent.occurred_at.desc()).limit(15).all()
if events:
    print(f"  {'Ticket':<12} {'Type':<18} {'Description':<40} {'By'}")
    print(f"  {'—'*12} {'—'*18} {'—'*40} {'—'*10}")
    for e in events:
        desc = e.description[:38] + ".." if len(e.description) > 40 else e.description
        print(f"  {e.ticket_id:<12} {e.event_type:<18} {desc:<40} {e.user_id}")
else:
    print("  No events found.")

# Policies
print("\n" + "-" * 70)
print("  POLICIES")
print("-" * 70)
policies = session.query(Policy).all()
if policies:
    print(f"  {'ID':<5} {'Title':<25} {'Version':<10} {'Country':<10} {'Active'}")
    print(f"  {'—'*5} {'—'*25} {'—'*10} {'—'*10} {'—'*6}")
    for p in policies:
        print(f"  {p.id:<5} {p.title:<25} {p.version:<10} {p.country or '':<10} {'Yes' if p.is_active else 'No'}")
else:
    print("  No policies found.")

# Approvals
print("\n" + "-" * 70)
print("  APPROVALS")
print("-" * 70)
approvals = session.query(Approval).all()
if approvals:
    for a in approvals:
        print(f"  Ticket: {a.ticket_id} | Requester: {a.requester_id} | Approver: {a.approver_id or 'pending'} | Status: {a.status}")
else:
    print("  No approvals found.")

# Runs
print("\n" + "-" * 70)
print("  AGENT RUNS")
print("-" * 70)
runs = session.query(Run).all()
if runs:
    for r in runs:
        print(f"  Run: {r.id} | Ticket: {r.ticket_id} | Status: {r.status} | Tokens: {r.total_tokens}")
else:
    print("  No agent runs recorded yet.")

# Summary
print("\n" + "=" * 70)
print(f"  Summary: {len(users)} users | {len(tickets)} tickets | {len(events)} events | {len(policies)} policies")
print("=" * 70)

session.close()
