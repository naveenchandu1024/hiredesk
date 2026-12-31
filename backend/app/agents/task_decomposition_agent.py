"""Task Decomposition Agent — splits complex multi-department requests into
smaller parallel subtasks and merges the results back into a single case.

Scope: Decompose requests that span multiple HR areas (e.g. international
       relocation → IT setup + payroll transfer + visa support + housing).
       MUST NOT execute subtasks — only plan and merge. (AG5)
"""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List

from app.ai.models import AgentResult, SubtaskResult

logger = logging.getLogger(__name__)

# ── Decomposition templates ──────────────────────────────────

TEMPLATES: Dict[str, List[Dict[str, str]]] = {
    "relocation": [
        {"title": "IT system access transfer", "department": "IT"},
        {"title": "Payroll and tax jurisdiction change", "department": "Payroll"},
        {"title": "Visa and work-permit coordination", "department": "Legal"},
        {"title": "Housing and relocation allowance", "department": "Benefits"},
        {"title": "Team and reporting-line update", "department": "HR"},
    ],
    "termination": [
        {"title": "Final payroll processing", "department": "Payroll"},
        {"title": "System access revocation", "department": "IT"},
        {"title": "Benefits and insurance off-boarding", "department": "Benefits"},
        {"title": "Exit interview scheduling", "department": "HR"},
        {"title": "Asset return tracking", "department": "Facilities"},
    ],
    "promotion": [
        {"title": "Salary band update", "department": "Payroll"},
        {"title": "Title and reporting-line change", "department": "HR"},
        {"title": "New system-access permissions", "department": "IT"},
        {"title": "Updated benefits tier", "department": "Benefits"},
    ],
    "new_hire": [
        {"title": "Create employee record", "department": "HR"},
        {"title": "IT provisioning", "department": "IT"},
        {"title": "Payroll setup", "department": "Payroll"},
        {"title": "Benefits enrollment", "department": "Benefits"},
        {"title": "Orientation scheduling", "department": "HR"},
    ],
}

COMPLEXITY_KEYWORDS: Dict[str, List[str]] = {
    "relocation": ["relocation", "relocate", "moving", "transfer", "international"],
    "termination": ["termination", "terminate", "offboard", "last day", "resign", "layoff"],
    "promotion":   ["promotion", "promote", "title change", "role change"],
    "new_hire":    ["new hire", "new joiner", "onboarding", "new employee", "starting"],
}


def _detect_template(text: str) -> str | None:
    t = text.lower()
    for tpl, keywords in COMPLEXITY_KEYWORDS.items():
        if any(kw in t for kw in keywords):
            return tpl
    return None


# ── Main entry points ────────────────────────────────────────

def decompose_task(ticket: dict, case_id: str, run_id: str) -> dict:
    """Decompose a complex ticket into parallel subtasks."""
    start = datetime.utcnow()
    combined = f"{ticket.get('title', '')} {ticket.get('description', '')}"
    template_key = _detect_template(combined)

    subtasks: List[dict] = []
    if template_key and template_key in TEMPLATES:
        for item in TEMPLATES[template_key]:
            st = SubtaskResult(
                subtask_id=f"ST-{uuid.uuid4().hex[:8].upper()}",
                title=item["title"],
                department=item["department"],
                status="pending",
            )
            subtasks.append(st.model_dump())

    # Try AI decomposition for non-template cases
    if not subtasks:
        try:
            from app.ai.portkey_client import get_ai_client
            client = get_ai_client()
            system = (
                "You are the Task Decomposition Agent. Break this complex HR request into "
                "smaller subtasks. Return JSON: {\"subtasks\": [{\"title\": \"...\", \"department\": \"...\"}]}. "
                "Only plan — do not execute."
            )
            raw = client.call_reasoning(system, combined, case_id, "task_decomposition")
            if raw:
                parsed = json.loads(raw) if isinstance(raw, str) else raw
                for item in parsed.get("subtasks", []):
                    st = SubtaskResult(
                        subtask_id=f"ST-{uuid.uuid4().hex[:8].upper()}",
                        title=item.get("title", "Subtask"),
                        department=item.get("department", "HR"),
                    )
                    subtasks.append(st.model_dump())
        except Exception as exc:
            logger.warning("AI decomposition failed: %s", exc)

    if not subtasks:
        subtasks = [SubtaskResult(
            subtask_id=f"ST-{uuid.uuid4().hex[:8].upper()}",
            title=ticket.get("title", "Main task"),
            department="HR",
        ).model_dump()]

    elapsed = int((datetime.utcnow() - start).total_seconds() * 1000)
    return AgentResult(
        status="success",
        response=f"Decomposed into {len(subtasks)} subtasks ({template_key or 'custom'} template).",
        recommendation="Execute subtasks in parallel, merge on completion",
        confidence=0.9 if template_key else 0.75,
        tools_used=["task_decomposition"],
        model_used="template" if template_key else "claude-sonnet",
    ).model_dump() | {
        "case_id": case_id, "run_id": run_id, "agent": "task_decomposition",
        "subtasks": subtasks, "template": template_key, "duration_ms": elapsed,
        "ticket_id": ticket.get("id"),
    }


decompose_ticket = decompose_task  # alias used by case_flow


def merge_subtask_results(case_id: str, run_id: str, subtask_results: List[dict]) -> dict:
    """Merge completed subtask results back into a single case outcome."""
    all_done = all(s.get("status") == "completed" for s in subtask_results)
    any_failed = any(s.get("status") == "failed" for s in subtask_results)
    summary = "; ".join(f"{s.get('title','?')}: {s.get('status','?')}" for s in subtask_results)

    return {
        "status": "success" if all_done else ("error" if any_failed else "in_progress"),
        "case_id": case_id,
        "run_id": run_id,
        "all_complete": all_done,
        "any_failed": any_failed,
        "summary": summary,
        "subtask_count": len(subtask_results),
    }
