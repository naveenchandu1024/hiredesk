"""HireDesk production database models.

All tables needed for the HR ticket management system: users, tickets,
approvals, projects, tasks, attachments, SLA, agent registry, audit log,
notifications, runs, idempotency, and saved views.
"""
from sqlalchemy import (
    Column, Integer, String, DateTime, Text, Boolean, Float,
    ForeignKey, JSON, Index,
)
from sqlalchemy.orm import relationship
from db.database import Base
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc)


# ───────────────────────── Users ─────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(128), unique=True, index=True, nullable=False)
    email = Column(String(254), unique=True, nullable=False)
    full_name = Column(String(256))
    role = Column(String(50), default="employee")
    department = Column(String(100))
    country = Column(String(50))
    is_active = Column(Boolean, default=True)
    password_hash = Column(String(256), nullable=True)
    manager_id = Column(String(128), nullable=True)
    team = Column(String(100), nullable=True)
    language = Column(String(10), default="en")
    backup_approver_id = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=_now)


# ───────────────────────── Tickets ───────────────────────

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(String(32), primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False)
    priority = Column(String(20), default="medium")
    status = Column(String(30), default="NEW")
    owner = Column(String(128), nullable=False)
    assigned_to = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    due_date = Column(DateTime, nullable=True)
    sla_target_hours = Column(Integer, nullable=True)
    source_channel = Column(String(20), default="webform")
    language = Column(String(10), default="en")
    parent_case_id = Column(String(32), ForeignKey("tickets.id"), nullable=True)
    is_duplicate_of = Column(String(32), ForeignKey("tickets.id"), nullable=True)
    automation_halted = Column(Boolean, default=False)
    resolution = Column(Text, nullable=True)

    events = relationship(
        "CaseEvent", back_populates="ticket", cascade="all, delete-orphan",
        foreign_keys="CaseEvent.ticket_id",
    )
    approvals = relationship(
        "Approval", back_populates="ticket", cascade="all, delete-orphan",
    )
    runs = relationship(
        "Run", back_populates="ticket", cascade="all, delete-orphan",
    )
    notifications = relationship(
        "Notification", back_populates="ticket", cascade="all, delete-orphan",
        foreign_keys="Notification.related_ticket_id",
    )
    attachments = relationship(
        "Attachment", back_populates="ticket", cascade="all, delete-orphan",
    )
    child_cases = relationship(
        "Ticket", backref="parent_case", remote_side=[id],
        foreign_keys=[parent_case_id],
    )

    __table_args__ = (
        Index("ix_tickets_owner", "owner"),
        Index("ix_tickets_status", "status"),
        Index("ix_tickets_category", "category"),
        Index("ix_tickets_priority", "priority"),
        Index("ix_tickets_assigned_to", "assigned_to"),
        Index("ix_tickets_due_date", "due_date"),
    )


# ───────────────────────── Case Events ───────────────────

class CaseEvent(Base):
    __tablename__ = "case_events"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=False)
    event_type = Column(String(50), nullable=False)
    description = Column(Text, nullable=False)
    occurred_at = Column(DateTime, default=_now)
    user_id = Column(String(128), nullable=False)

    ticket = relationship("Ticket", back_populates="events", foreign_keys=[ticket_id])


# ───────────────────────── Approvals ─────────────────────

class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=False)
    requester_id = Column(String(128), nullable=False)
    approver_id = Column(String(128), nullable=True)
    status = Column(String(30), default="PENDING")
    reason = Column(Text, nullable=True)
    agent_recommendation = Column(Text, nullable=True)  # AI recommendation + reasoning
    agent_decision = Column(String(20), nullable=True)  # auto_approve / escalate / deny
    created_at = Column(DateTime, default=_now)
    resolved_at = Column(DateTime, nullable=True)

    ticket = relationship("Ticket", back_populates="approvals")


# ───────────────────────── Attachments ───────────────────

class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=False)
    filename = Column(String(256), nullable=False)
    mime_type = Column(String(128), nullable=True)
    size_bytes = Column(Integer, default=0)
    storage_url = Column(String(512), nullable=False)
    uploaded_by = Column(String(128), nullable=False)
    uploaded_at = Column(DateTime, default=_now)

    ticket = relationship("Ticket", back_populates="attachments")


# ───────────────────────── Projects ──────────────────────

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(String(128), nullable=False)
    status = Column(String(30), default="ACTIVE")
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    milestones = relationship("Milestone", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project", cascade="all, delete-orphan")


# ───────────────────────── Milestones ────────────────────

class Milestone(Base):
    __tablename__ = "milestones"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    target_date = Column(DateTime, nullable=True)
    status = Column(String(30), default="PENDING")
    created_at = Column(DateTime, default=_now)

    project = relationship("Project", back_populates="milestones")


# ───────────────────────── Tasks ─────────────────────────

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    assignee_id = Column(String(128), nullable=True)
    status = Column(String(30), default="TODO")
    priority = Column(String(20), default="medium")
    due_date = Column(DateTime, nullable=True)
    depends_on = Column(Integer, nullable=True)
    parent_ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=True)
    blocking_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)

    project = relationship("Project", back_populates="tasks")


# ───────────────────────── Policies ──────────────────────

class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(20), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    country = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    effective_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now)


# ───────────────────────── Saved Views ───────────────────

class SavedView(Base):
    __tablename__ = "saved_views"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(128), nullable=False)
    tab_name = Column(String(50), nullable=False)
    view_name = Column(String(200), nullable=False)
    filters_json = Column(JSON, nullable=True)
    policy_id = Column(Integer, ForeignKey("policies.id"), nullable=True)
    created_at = Column(DateTime, default=_now)


# ───────────────────────── Notifications ─────────────────

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(128), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="info")
    is_read = Column(Boolean, default=False)
    is_dismissed = Column(Boolean, default=False)
    action_url = Column(String(512), nullable=True)
    related_ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=True)
    related_approval_id = Column(Integer, ForeignKey("approvals.id"), nullable=True)
    created_at = Column(DateTime, default=_now)

    ticket = relationship("Ticket", back_populates="notifications", foreign_keys=[related_ticket_id])


# ───────────────────────── SLA Config ────────────────────

class SLAConfig(Base):
    __tablename__ = "sla_configs"

    id = Column(Integer, primary_key=True, index=True)
    priority = Column(String(20), unique=True, nullable=False)
    target_hours = Column(Integer, nullable=False)
    warning_hours = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)


# ───────────────────────── Agent Registry ────────────────

class AgentRegistry(Base):
    __tablename__ = "agent_registry"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), unique=True, nullable=False)
    agent_type = Column(String(30), nullable=False)
    owner = Column(String(128), nullable=False)
    purpose = Column(Text, nullable=True)
    tools = Column(JSON, nullable=True)
    model = Column(String(100), nullable=True)
    version = Column(String(20), default="1.0.0")
    status = Column(String(20), default="active")
    retirement_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


# ───────────────────────── Audit Log (IMMUTABLE) ─────────

class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=_now, nullable=False)
    actor = Column(String(128), nullable=False)
    action = Column(String(50), nullable=False)
    target_type = Column(String(50), nullable=False)
    target_id = Column(String(128), nullable=False)
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    metadata_ = Column("metadata", JSON, nullable=True)

    __table_args__ = (
        Index("ix_audit_log_actor", "actor"),
        Index("ix_audit_log_target", "target_type", "target_id"),
        Index("ix_audit_log_timestamp", "timestamp"),
    )


# ───────────────────────── Runs ──────────────────────────

class Run(Base):
    __tablename__ = "runs"

    id = Column(String(64), primary_key=True, index=True)
    ticket_id = Column(String(32), ForeignKey("tickets.id"), nullable=True)
    started_at = Column(DateTime, default=_now)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String(30), default="RUNNING")
    final_result = Column(Text, nullable=True)
    total_tokens = Column(Integer, default=0)
    estimated_cost = Column(Float, default=0.0)
    stop_reason = Column(String(50), nullable=True)

    ticket = relationship("Ticket", back_populates="runs")
    steps = relationship("RunStep", back_populates="run", cascade="all, delete-orphan")


# ───────────────────────── Run Steps ─────────────────────

class RunStep(Base):
    __tablename__ = "run_steps"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), ForeignKey("runs.id"), nullable=False)
    step_name = Column(String(100), nullable=False)
    agent = Column(String(100), nullable=True)
    tool = Column(String(100), nullable=True)
    input_data = Column(JSON, nullable=True)
    output_data = Column(JSON, nullable=True)
    tokens = Column(Integer, default=0)
    latency_ms = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    occurred_at = Column(DateTime, default=_now)

    run = relationship("Run", back_populates="steps")


# ───────────────────────── Idempotency Keys ──────────────

class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(128), unique=True, nullable=False)
    action = Column(String(100), nullable=False)
    performed_by = Column(String(128), nullable=True)
    performed_at = Column(DateTime, nullable=True)
    result = Column(JSON, nullable=True)
