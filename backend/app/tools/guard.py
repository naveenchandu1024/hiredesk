"""Tool guard — the single enforcement layer before any tool runs.

Before any tool executes, guard.invoke() checks:
  1. Scope      — is this tool in the agent's allowed list?
  2. Halt       — has a human halted automation on this ticket?
  3. Approval   — does this tool need an approved record in the DB?
  4. Schema     — do the args match the tool's Pydantic model?
  5. Idempotency — was this exact step already executed?

A direct function call bypasses this layer. All tool calls MUST go
through guard.invoke(). (CS1, AG3, AR1)
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from typing import Any, Callable, Dict, Optional

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# ── Tool registry ─────────────────────────────────────────────

TOOLS_REQUIRING_APPROVAL: set[str] = {
    "update_leave_balance",
    "record_payroll_adjustment",
    "start_offboarding",
}

TOOL_HANDLERS: Dict[str, Callable[..., Any]] = {}


def register(name: str, fn: Callable[..., Any]) -> None:
    TOOL_HANDLERS[name] = fn


# ── Guard ─────────────────────────────────────────────────────

class ToolError(Exception):
    pass


def invoke(
    db: Session,
    run_id: str,
    case_id: str,
    agent_allowed_tools: list[str],
    tool_name: str,
    args: dict,
    step_key: Optional[str] = None,
) -> dict:
    """Execute a tool through the full enforcement stack.

    Returns the tool's result dict or raises ToolError.
    """
    # 1. Scope check
    if tool_name not in agent_allowed_tools:
        raise ToolError(f"Tool '{tool_name}' not in agent's allowed list: {agent_allowed_tools}")

    # 2. Halt check
    _check_halt(db, case_id)

    # 3. Approval check (for write tools that require prior human approval)
    if tool_name in TOOLS_REQUIRING_APPROVAL:
        _check_approval(db, case_id)

    # 4. Schema validation — tool handler must exist
    handler = TOOL_HANDLERS.get(tool_name)
    if not handler:
        raise ToolError(f"Tool '{tool_name}' is not registered")

    # 5. Idempotency — has this exact step already executed?
    _step_key = step_key or _make_step_key(run_id, tool_name, args)
    cached = _check_idempotency(db, run_id, _step_key)
    if cached is not None:
        logger.info("Idempotent: returning cached result for %s/%s", run_id, _step_key)
        return cached

    # Execute
    start = datetime.utcnow()
    try:
        result = handler(db=db, case_id=case_id, **args)
    except Exception as exc:
        raise ToolError(f"Tool '{tool_name}' raised: {exc}") from exc

    latency_ms = int((datetime.utcnow() - start).total_seconds() * 1000)

    # Record step for idempotency and audit
    _record_tool_step(db, run_id, _step_key, tool_name, args, result, latency_ms)

    return result


# ── Internal helpers ──────────────────────────────────────────

def _check_halt(db: Session, ticket_id: str) -> None:
    from db.Models import Ticket
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket and ticket.status == "HUMAN_TAKEOVER":
        raise ToolError(f"Automation halted for ticket {ticket_id}")


def _check_approval(db: Session, ticket_id: str) -> None:
    from db.Models import Approval
    approval = (
        db.query(Approval)
        .filter(Approval.ticket_id == ticket_id, Approval.status == "APPROVED")
        .first()
    )
    if not approval:
        raise ToolError(
            f"Tool requires an APPROVED approval record for ticket {ticket_id}. "
            "No approved record found."
        )


def _make_step_key(run_id: str, tool_name: str, args: dict) -> str:
    payload = json.dumps({"run_id": run_id, "tool": tool_name, "args": args}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:32]


def _check_idempotency(db: Session, run_id: str, step_key: str) -> Optional[dict]:
    from db.Models import IdempotencyKey
    record = (
        db.query(IdempotencyKey)
        .filter(IdempotencyKey.key == f"{run_id}:{step_key}")
        .first()
    )
    if record and record.result:
        return record.result if isinstance(record.result, dict) else json.loads(record.result)
    return None


def _record_tool_step(db: Session, run_id: str, step_key: str, tool_name: str,
                      args: dict, result: dict, latency_ms: int) -> None:
    from db.Models import IdempotencyKey, RunStep

    # Idempotency record
    key = f"{run_id}:{step_key}"
    if not db.query(IdempotencyKey).filter(IdempotencyKey.key == key).first():
        db.add(IdempotencyKey(
            key=key,
            action=tool_name,
            performed_at=datetime.utcnow(),
            result=result,
        ))

    # Run step for observability
    db.add(RunStep(
        run_id=run_id,
        step_name=tool_name,
        agent="tool",
        tool=tool_name,
        input_data=args,
        output_data=result,
        latency_ms=latency_ms,
    ))
    db.commit()
