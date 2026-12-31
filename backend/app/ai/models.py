"""Pydantic models for the HireDesk AI pipeline."""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Enums ──────────────────────────────────────────────────────

class TicketCategory(str, Enum):
    SALARY = "salary"
    LEAVE = "leave"
    POLICY = "policy"
    ACCESS = "access"
    BENEFITS = "benefits"
    ONBOARDING = "onboarding"
    COMPLIANCE = "compliance"
    GRIEVANCE = "grievance"
    RELOCATION = "relocation"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Sensitivity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentStatus(str, Enum):
    SUCCESS = "success"
    ERROR = "error"
    ESCALATED = "escalated"
    NEEDS_APPROVAL = "needs_approval"


class Decision(str, Enum):
    RESOLVED = "resolved"
    NEEDS_APPROVAL = "needs_approval"
    ESCALATED = "escalated"
    PENDING = "pending"


class TraceStatus(str, Enum):
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    PENDING = "pending"


# ── Request / Response ─────────────────────────────────────────

class AIRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    system_prompt: str
    user_message: str
    model: str = "claude-haiku-3-5-20241022"
    temperature: float = Field(default=0.3, ge=0.0, le=1.0)
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    metadata: dict = Field(default_factory=dict)


class AIResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    response_text: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    model_used: str = ""
    latency_ms: int = 0
    estimated_cost: float = 0.0
    cached: bool = False


# ── Triage ─────────────────────────────────────────────────────

class TriageResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    category: TicketCategory = TicketCategory.POLICY
    priority: Priority = Priority.MEDIUM
    sensitivity: Sensitivity = Sensitivity.LOW
    intent: str = ""
    reasoning: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


# ── Agent result ───────────────────────────────────────────────

class AgentResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: AgentStatus = AgentStatus.SUCCESS
    response: str = ""
    recommendation: str = ""
    needs_approval: bool = False
    escalate_to_hr: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    tools_used: List[str] = Field(default_factory=list)
    model_used: str = ""
    tokens_used: int = 0
    cost: float = 0.0


# ── Trace step ─────────────────────────────────────────────────

class TraceStep(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent: str
    action: str
    result: str
    timestamp: str
    duration_ms: int = 0
    status: TraceStatus = TraceStatus.PENDING
    tokens: int = 0
    cost: float = 0.0


# ── Full pipeline result ──────────────────────────────────────

class StopReason(str, Enum):
    COMPLETED = "completed"
    HANDOVER = "handover"
    REJECTED = "rejected"
    FAILED = "failed"
    LIMIT_EXHAUSTED = "limit_exhausted"
    MANUAL_OVERRIDE = "manual_override"
    TIMEOUT = "timeout"


class ApprovalCheck(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    requires_approval: bool = False
    approval_type: str = ""
    reason: str = ""
    approver_role: str = ""
    risk_level: str = "low"


class SubtaskResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    subtask_id: str
    title: str
    department: str
    status: str = "pending"
    result: Optional[str] = None
    assigned_to: Optional[str] = None


class WorkflowStep(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step_number: int
    name: str
    status: str = "pending"
    result: Optional[str] = None
    error: Optional[str] = None


class AuditEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timestamp: str = ""
    case_id: str = ""
    run_id: str = ""
    agent: str = ""
    action: str = ""
    reasoning: str = ""
    result_summary: str = ""
    tokens: int = 0
    actor: str = "system"


class PipelineResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticket_id: str
    run_id: str
    case_id: str = ""
    triage: TriageResult = Field(default_factory=TriageResult)
    orchestrator: str = ""
    assigned_agent: str = ""
    agent_result: AgentResult = Field(default_factory=AgentResult)
    decision: Decision = Decision.PENDING
    stop_reason: StopReason = StopReason.COMPLETED
    trace: List[TraceStep] = Field(default_factory=list)
    total_tokens: int = 0
    total_cost: float = 0.0
    processing_time_ms: int = 0
