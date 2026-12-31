# HireDesk — Milestones

## M1: Core Ticket Management ✅

**Goal:** Employees submit issues via chat and web form. Full ticket lifecycle with audit trail.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Two submission channels (chat + web form) | ✅ | ChatBot component + TicketForm component |
| Category, priority, assigned owner, status, due date | ✅ | `Ticket` model with all fields |
| Complete update history | ✅ | `CaseEvent` table, append-only |
| Assign, reassign, comment | ✅ | `/tickets/{id}/assign`, `/tickets/{id}/comment` |
| Escalate to higher authorities | ✅ | `/tickets/{id}/escalate` — bumps priority |
| Close and reopen | ✅ | `/tickets/{id}/close`, `/tickets/{id}/reopen` |
| Document attachments | ✅ | `Attachment` model with storage_url |
| Status change notifications | ✅ | `Notification` model, dispatched on status change |
| Multi-department single case | ✅ | `parent_case_id` FK for linked sub-tickets |
| SLA targets by priority | ✅ | `SLAConfig` table with target_hours, warning_hours |
| Duplicate detection | ✅ | `is_duplicate_of` FK on tickets |

## M2: Multi-Agent Pipeline ✅

**Goal:** 2 orchestrators + 8 subagents process every ticket through an AI pipeline.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Triage Orchestrator | ✅ | `triage_agent.py` — Haiku, classifies category/priority/sensitivity |
| Case Orchestrator | ✅ | `orchestrator.py` — routes to correct subagent |
| Payroll Agent | ✅ | `payroll_agent.py` — salary, bonuses, compensation |
| Leave Agent | ✅ | `leave_agent.py` — leave balance, requests |
| Policy Agent | ✅ | `policy_agent.py` — policy lookup with citations |
| Access Agent | ✅ | `access_agent.py` — login, VPN, permissions |
| Benefits Agent | ✅ | `benefits_agent.py` — insurance, gym, training |
| Onboarding Agent | ✅ | `onboarding_agent.py` — new hire setup |
| Compliance Agent | ✅ | `compliance_agent.py` — GDPR, audits |
| Grievance Agent | ✅ | `grievance_agent.py` — complaints, always escalates |
| Decision engine | ✅ | resolved / needs_approval / escalated |
| Agent scope limits (AG1) | ✅ | Each agent has strict system prompt |
| Deterministic workflows (AG2) | ✅ | `workflow_execution_agent.py` |
| Approval gatekeeper (AG3) | ✅ | `approval_gatekeeper_agent.py` |
| Autonomous resolution (AG4) | ✅ | `autonomous_resolution_agent.py` |
| Task decomposition (AG5) | ✅ | `task_decomposition_agent.py` |
| Rule-based fallback | ✅ | Keyword classification when API unavailable |

## M3: Portkey AI Integration ✅

**Goal:** All Claude calls route through Portkey with model routing, caching, and cost tracking.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Portkey SDK integration | ✅ | `portkey_client.py` — PortkeyClient class |
| Haiku for triage/FAQ | ✅ | `call_triage()` → Haiku |
| Sonnet for complex reasoning | ✅ | `call_reasoning()` → Sonnet |
| Custom metadata tags | ✅ | ticket_type, agent_name, case_id, run_id headers |
| Token counting per request | ✅ | input_tokens + output_tokens tracked |
| Cost estimation | ✅ | `estimate_cost()` with per-model pricing |
| Four token-saving modes | ✅ | TOKEN_SAVING_MODE env var |
| Budget controls | ✅ | MONTHLY_TOKEN_BUDGET, MAX_TOKENS_PER_REQUEST |
| Rate limiting | ✅ | RATE_LIMIT_RPM via Portkey |
| Graceful fallback | ✅ | Rule-based stubs when API keys absent |

## M4: View Tabs & Filtering ✅

**Goal:** 8 independent view tabs, each with its own filters.

| Tab | Filters | Status |
|-----|---------|--------|
| Employee | Name/ID, department, manager, country | ✅ |
| Project | Project, milestone, owner, status | ✅ |
| Assigned User | HR user, team, unassigned | ✅ |
| Task | Type, status, owner, priority, blocked | ✅ |
| Date | Created/due/updated/closed, custom ranges | ✅ |
| Status & Priority | Category, priority, status, overdue, approval queue | ✅ |
| Agent Activity | Agent/orchestrator, mode, failed/stopped/overridden | ✅ |
| Search | Ticket number, employee name, keyword | ✅ |
| Independent filter state per tab | ✅ | Each tab maintains own state |
| Clear, reset, result count | ✅ | Per-tab controls |
| Save views (advanced) | ✅ | `SavedView` model, `/views/` API |
| Export results (advanced) | ✅ | CSV export endpoint |

## M5: Project Management ✅

**Goal:** Projects, milestones, tasks, and subtasks with ticket linking.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Create/edit projects | ✅ | `Project` model, `/projects/` API |
| Milestones with target dates | ✅ | `Milestone` model |
| Tasks with owners, priorities, due dates | ✅ | `Task` model |
| Link tickets to projects/tasks | ✅ | `parent_ticket_id` FK on Task |
| List and board views | ✅ | Frontend project tab |
| Task dependencies | ✅ | `depends_on` FK on Task |
| Blocking reasons | ✅ | `blocking_reason` field on Task |

## M6: Testing & Reliability ✅

**Goal:** Comprehensive tests, idempotency, and failure handling.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Idempotency for all writes (RO2) | ✅ | `idempotency.py` middleware, `IdempotencyKey` table |
| Detailed run records (RO5) | ✅ | `Run` + `RunStep` tables |
| Graceful degradation (RO3) | ✅ | Rule-based fallback when AI unavailable |
| Test suite: normal scenarios | ✅ | `tests/test_rules.py`, `tests/test_agents.py` |
| Test suite: hostile scenarios | ✅ | `tests/test_security.py` — injection, self-approval |
| Test suite: edge cases | ✅ | `tests/test_edge_cases.py` |
| Pass/fail criteria (TR2) | ✅ | Pytest assertions with clear expectations |
| Pydantic validation (IT2) | ✅ | `app/ai/models.py` — all agent outputs validated |

## M7: Safety & Security ✅

**Goal:** Deterministic enforcement, audit logs, PII protection.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| Input sanitization (SP1) | ✅ | `sanitize_input()` in guardrails |
| Guardrails outside AI (SP2) | ✅ | `guardrails.py` — Python code, not prompts |
| Secrets under least-privilege (SP3) | ✅ | `.env` files, never committed |
| Immutable audit log (SP4) | ✅ | `audit.py` — append-only AuditLog table |
| PII masking (SP5/OB4) | ✅ | `mask_pii()` — SSN, email, card, phone |
| Self-approval prevention (AR1) | ✅ | `prevent_self_approval()` guardrail |
| Conflict-of-interest (AR1) | ✅ | `prevent_conflict_of_interest()` guardrail |
| Approval timeout escalation (AR2) | ✅ | `/approvals/{id}/timeout` endpoint |
| Status transition enforcement (CS1/CS4) | ✅ | `validate_status_transition()` |
| SQL injection prevention | ✅ | SQLAlchemy ORM (parameterized queries) |
| XSS prevention | ✅ | `FORBIDDEN_PATTERNS` in guardrails |

## M8: Telemetry & Observability ✅

**Goal:** End-to-end tracing, per-agent metrics, cost analytics.

| Requirement | Status | Implementation |
|------------|--------|---------------|
| End-to-end run tracing (OB1) | ✅ | `Run` table with agent steps |
| Per-step trace (OB1) | ✅ | `RunStep` table: agent, tool, tokens, latency |
| Tokens, cost, latency per agent (OB2) | ✅ | Tracked in PortkeyClient and RunStep |
| Terminal reasons (OB3) | ✅ | `stop_reason` on Run: completed, handover, rejected, failed, limit_exhausted, manual_override, timeout |
| Privacy in logs (OB4) | ✅ | `mask_pii()` applied to log output |
| Agent pipeline trace UI | ✅ | `AgentTrace` component with timeline |
| Dashboard run viewer | ✅ | `/dashboard/runs` API + Admin dashboard |
| Portkey metadata for analytics | ✅ | Custom headers on every AI call |

## Evaluation Coverage

| Area | Max Marks | Covered By |
|------|-----------|------------|
| Problem and solution design | 8 | ARCHITECTURE.md, ADRs, trade-off documentation |
| Agents and orchestration | 14 | M2 — 2 orchestrators + 8 subagents, live pipeline |
| Human approval and control | 7 | M7 — guardrails, approval flow, override, takeover |
| Tools, instructions and knowledge | 8 | MCP tools, validated outputs, cited policy answers |
| Quality checking and evaluation | 14 | M6 — test suite, Pydantic validation, baseline |
| Telemetry and observability | 12 | M8 — traces, metrics, run viewer |
| Cost and token optimisation | 11 | M3 — Portkey routing, caching, budgets |
| Reliability | 7 | M6 — idempotency, recovery, degradation |
| Safety, security and privacy | 9 | M7 — guardrails, audit, PII masking |
| Ticket, view and project features | 7 | M1, M4, M5 — full lifecycle, 8 tabs, projects |
| Code ownership and handover | 3 | ARCHITECTURE.md, MILESTONES.md, documented APIs |
