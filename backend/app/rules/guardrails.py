"""Deterministic guardrails enforced OUTSIDE the AI model (SP2).

These rules run as hard code — no AI model can override them.
They cover: self-approval prevention, role-based access, input sanitization,
sensitive action gating, and forbidden operations.
"""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

FORBIDDEN_PATTERNS = [
    r"(?i)(drop\s+table|delete\s+from|insert\s+into|update\s+set)",
    r"(?i)(exec\s*\(|eval\s*\(|__import__)",
    r"<script[^>]*>",
    r"(?i)(password|secret|api.?key|token)\s*[:=]\s*\S+",
]

SENSITIVE_ACTIONS = frozenset({
    "salary_adjustment", "termination", "data_access_request",
    "bank_detail_change", "role_change", "system_admin_access",
    "grievance_filing", "disciplinary_action",
})

ROLE_PERMISSIONS = {
    "employee":  {"ticket:create", "ticket:read:own", "ticket:update:own", "ticket:comment", "chat"},
    "manager":   {"ticket:create", "ticket:read:team", "ticket:assign", "ticket:escalate", "ticket:comment", "approval:approve", "approval:reject"},
    "hr":        {"ticket:create", "ticket:read:all", "ticket:assign", "ticket:close", "ticket:reopen", "ticket:escalate", "ticket:comment", "approval:approve", "approval:reject"},
    "payroll":   {"ticket:read:payroll", "approval:approve:payroll", "approval:reject:payroll"},
    "admin":     {"ticket:create", "ticket:read:all", "ticket:assign", "ticket:close", "ticket:reopen", "ticket:escalate", "ticket:comment", "approval:approve", "approval:reject", "user:manage", "system:configure"},
}


def check_permission(role: str, action: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role, set())
    if action in perms:
        return True
    base_action = action.rsplit(":", 1)[0] if ":" in action else action
    return base_action in perms


def prevent_self_approval(requester_id: str, approver_id: str) -> Optional[str]:
    """AR1: Nobody can approve their own request."""
    if requester_id == approver_id:
        logger.warning("GUARDRAIL: Self-approval blocked for user=%s", requester_id)
        return "Self-approval is not permitted. A different approver is required."
    return None


def prevent_conflict_of_interest(actor_id: str, subject_id: str, action: str) -> Optional[str]:
    """AR1: Cannot act on a complaint involving yourself."""
    if actor_id == subject_id and action in ("grievance_review", "disciplinary_action"):
        logger.warning("GUARDRAIL: Conflict of interest blocked actor=%s subject=%s", actor_id, subject_id)
        return "Conflict of interest: you cannot act on a case involving yourself."
    return None


def is_sensitive_action(action_type: str) -> bool:
    return action_type in SENSITIVE_ACTIONS


def requires_human_approval(action_type: str, confidence: float) -> bool:
    """AG3: Sensitive actions always need human approval. Low-confidence actions do too."""
    if is_sensitive_action(action_type):
        return True
    if confidence < 0.85:
        return True
    return False


def sanitize_input(text: str) -> str:
    """SP1: Treat all input as untrusted. Strip injection patterns."""
    cleaned = text
    for pattern in FORBIDDEN_PATTERNS:
        cleaned = re.sub(pattern, "[REDACTED]", cleaned)
    cleaned = cleaned.replace("\x00", "")
    if len(cleaned) > 10000:
        cleaned = cleaned[:10000]
    return cleaned


def validate_ticket_input(title: str, description: str, category: str) -> Optional[str]:
    """Validate ticket submission fields."""
    if not title or len(title.strip()) < 3:
        return "Title must be at least 3 characters."
    if len(title) > 200:
        return "Title must be under 200 characters."
    if description and len(description) > 5000:
        return "Description must be under 5000 characters."
    valid_categories = {"salary", "leave", "policy", "access", "benefits", "onboarding", "compliance", "grievance"}
    if category not in valid_categories:
        return f"Invalid category. Must be one of: {', '.join(sorted(valid_categories))}"
    return None


def mask_pii(text: str) -> str:
    """SP5/OB4: Mask personal data in logs."""
    text = re.sub(r"\b\d{3}[-.]?\d{2}[-.]?\d{4}\b", "[SSN-MASKED]", text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL-MASKED]", text)
    text = re.sub(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "[CARD-MASKED]", text)
    text = re.sub(r"\b\d{10,12}\b", "[PHONE-MASKED]", text)
    return text


VALID_STATUS_TRANSITIONS = {
    "NEW":              {"TRIAGED", "IN_PROGRESS", "CLOSED"},
    "TRIAGED":          {"IN_PROGRESS", "WAITING_APPROVAL", "ESCALATED", "CLOSED"},
    "IN_PROGRESS":      {"WAITING_APPROVAL", "RESOLVED", "ESCALATED", "CLOSED"},
    "WAITING_APPROVAL": {"RESOLVED", "REJECTED", "ESCALATED", "CLOSED"},
    "RESOLVED":         {"CLOSED", "REOPENED"},
    "CLOSED":           {"REOPENED"},
    "ESCALATED":        {"IN_PROGRESS", "CLOSED", "HUMAN_TAKEOVER"},
    "REOPENED":         {"IN_PROGRESS", "TRIAGED"},
    "REJECTED":         {"REOPENED", "CLOSED"},
    "HUMAN_TAKEOVER":   {"IN_PROGRESS", "CLOSED"},
}


def validate_status_transition(current: str, target: str) -> Optional[str]:
    """CS1/CS4: Enforce deterministic status transitions."""
    allowed = VALID_STATUS_TRANSITIONS.get(current, set())
    if target not in allowed:
        return f"Cannot transition from {current} to {target}. Allowed: {', '.join(sorted(allowed)) if allowed else 'none'}"
    return None
