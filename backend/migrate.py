"""
Add missing columns to existing hiredesk.db without dropping data.
Run: cd backend && .venv/Scripts/python migrate.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from db.database import engine
from sqlalchemy import text

MIGRATIONS = [
    # Approvals
    "ALTER TABLE approvals ADD COLUMN agent_recommendation TEXT",
    "ALTER TABLE approvals ADD COLUMN agent_decision VARCHAR(20)",
    # Notifications
    "ALTER TABLE notifications ADD COLUMN is_read BOOLEAN DEFAULT 0",
    "ALTER TABLE notifications ADD COLUMN related_ticket_id VARCHAR(50)",
    "ALTER TABLE notifications ADD COLUMN related_approval_id INTEGER",
    "ALTER TABLE notifications ADD COLUMN created_at DATETIME",
    # Runs
    "ALTER TABLE runs ADD COLUMN total_tokens INTEGER DEFAULT 0",
    "ALTER TABLE runs ADD COLUMN stop_reason VARCHAR(100)",
    "ALTER TABLE runs ADD COLUMN started_at DATETIME",
    "ALTER TABLE runs ADD COLUMN completed_at DATETIME",
    "ALTER TABLE runs ADD COLUMN estimated_cost REAL DEFAULT 0.0",
    # RunSteps
    "ALTER TABLE run_steps ADD COLUMN step_name VARCHAR(100)",
    "ALTER TABLE run_steps ADD COLUMN agent VARCHAR(100)",
    "ALTER TABLE run_steps ADD COLUMN output_data JSON",
    "ALTER TABLE run_steps ADD COLUMN tokens INTEGER DEFAULT 0",
    "ALTER TABLE run_steps ADD COLUMN latency_ms INTEGER DEFAULT 0",
    "ALTER TABLE run_steps ADD COLUMN occurred_at DATETIME",
    "ALTER TABLE run_steps ADD COLUMN error TEXT",
    # Tickets
    "ALTER TABLE tickets ADD COLUMN automation_halted BOOLEAN DEFAULT 0",
    "ALTER TABLE tickets ADD COLUMN resolution TEXT",
    # Users
    "ALTER TABLE users ADD COLUMN backup_approver_id VARCHAR(128)",
    "ALTER TABLE users ADD COLUMN team VARCHAR(100)",
    "ALTER TABLE users ADD COLUMN language VARCHAR(10) DEFAULT 'en'",
]

with engine.connect() as conn:
    for sql in MIGRATIONS:
        try:
            conn.execute(text(sql))
            print(f"  OK: {sql[:60]}")
        except Exception as e:
            if "duplicate column" in str(e).lower():
                print(f"  skip (exists): {sql[:60]}")
            else:
                print(f"  skip: {e}")
    conn.commit()

print("\nMigration complete. Now run: .venv/Scripts/python -m app.db.seed")
