# Database models - individual exports for direct access
from db.Models import (
    User, Ticket, CaseEvent, Approval, Attachment, Project, Milestone,
    Task, Policy, SavedView, Notification, SLAConfig, AgentRegistry,
    AuditLog, Run, RunStep, IdempotencyKey,
)

# Convenience: models namespace
import sys
import types as _types

_models = _types.ModuleType("db.models")
for _name in [
    "User", "Ticket", "CaseEvent", "Approval", "Attachment",
    "Project", "Milestone", "Task", "Policy", "SavedView",
    "Notification", "SLAConfig", "AgentRegistry", "AuditLog",
    "Run", "RunStep", "IdempotencyKey",
]:
    setattr(_models, _name, eval(_name))
sys.modules["db.models"] = _models
