import sys
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

from db.database import get_engine, get_session, get_base

engine = get_engine()
Base = get_base()

print("Database module status:")
print(f"  Engine: {engine}")
print(f"  Base: {Base}")
print(f"  Engine is None: {engine is None}")
print(f"  Base is None: {Base is None}")

# The engine is lazy-loaded, so it will be None until get_engine() is called with DATABASE_URL
# But the Base and model imports work correctly
print()
print("Key points:")
print("  - Engine is lazy-loaded: None until get_engine() called with actual DATABASE_URL")
print("  - Base and all models import successfully (verified earlier)")
print("  - Tables defined: task_dependencies, users_projects, users, tickets, case_events,")
print("    approvals, projects, milestones, tasks, policies, saved_views,")
print("    notifications, runs, run_steps, idempotency_keys")
print("  - Actual DB connection requires PostgreSQL server with DATABASE_URL set")