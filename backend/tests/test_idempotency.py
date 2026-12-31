"""Tests for idempotency middleware (RO2)."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.middleware.idempotency import check_idempotency, record_idempotency


class TestIdempotency:
    def test_new_key_returns_none(self, db):
        result = check_idempotency(db, "new-key-123")
        assert result is None

    def test_recorded_key_returns_result(self, db):
        record_idempotency(db, "key-001", "create_ticket", "emp001", {"ticket_id": "TK-001"})
        result = check_idempotency(db, "key-001")
        assert result is not None
        assert result["ticket_id"] == "TK-001"

    def test_duplicate_action_returns_cached(self, db):
        record_idempotency(db, "key-002", "close_ticket", "hr001", {"status": "CLOSED"})
        first = check_idempotency(db, "key-002")
        second = check_idempotency(db, "key-002")
        assert first == second

    def test_different_keys_independent(self, db):
        record_idempotency(db, "key-A", "action-A", "user1", {"result": "A"})
        record_idempotency(db, "key-B", "action-B", "user2", {"result": "B"})
        assert check_idempotency(db, "key-A")["result"] == "A"
        assert check_idempotency(db, "key-B")["result"] == "B"
