"""Tests for immutable audit log (SP4, AG9)."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.middleware.audit import log_audit, get_audit_trail, get_actor_history


class TestAuditLog:
    def test_log_audit_creates_entry(self, db):
        entry_id = log_audit(
            db, actor="hr001", action="approve",
            target_type="ticket", target_id="TK-001",
            new_value={"status": "RESOLVED"},
        )
        assert entry_id is not None

    def test_audit_trail_retrievable(self, db):
        log_audit(db, actor="hr001", action="create", target_type="ticket", target_id="TK-002")
        log_audit(db, actor="system", action="triage", target_type="ticket", target_id="TK-002")
        trail = get_audit_trail(db, "ticket", "TK-002")
        assert len(trail) == 2

    def test_actor_history(self, db):
        log_audit(db, actor="admin001", action="configure", target_type="system", target_id="sla")
        log_audit(db, actor="admin001", action="update", target_type="agent", target_id="triage")
        history = get_actor_history(db, "admin001")
        assert len(history) == 2

    def test_old_and_new_values_recorded(self, db):
        log_audit(
            db, actor="hr001", action="update_status",
            target_type="ticket", target_id="TK-003",
            old_value={"status": "NEW"},
            new_value={"status": "IN_PROGRESS"},
        )
        trail = get_audit_trail(db, "ticket", "TK-003")
        assert trail[0]["old_value"]["status"] == "NEW"
        assert trail[0]["new_value"]["status"] == "IN_PROGRESS"

    def test_metadata_recorded(self, db):
        log_audit(
            db, actor="system", action="agent_run",
            target_type="run", target_id="run-001",
            metadata={"agent": "triage", "tokens": 150},
        )
        trail = get_audit_trail(db, "run", "run-001")
        assert trail[0]["metadata"]["agent"] == "triage"
