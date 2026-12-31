# HireDesk — Architecture Document

## 1. System Overview

HireDesk is an AI-powered HR ticket management system built on a **2-orchestrator + 8-subagent** multi-agent architecture. All AI calls route through the **Portkey AI Gateway** to Claude models, enabling model routing, caching, cost tracking, and budget enforcement.

```
┌─────────────┐     ┌──────────────────────────────────────────────────────┐
│  React SPA   │────▶│  FastAPI Backend                                     │
│  (Vite/MUI)  │◀────│                                                      │
└─────────────┘     │  ┌────────────┐  ┌─────────────────────────────────┐ │
                    │  │ Auth/RBAC  │  │  Agent Pipeline                  │ │
                    │  └────────────┘  │                                  │ │
                    │  ┌────────────┐  │  Orchestrator 1: Triage          │ │
                    │  │ Rules &    │  │        ↓                         │ │
                    │  │ Guardrails │  │  Orchestrator 2: Case Router     │ │
                    │  └────────────┘  │        ↓                         │ │
                    │  ┌────────────┐  │  8 Specialist Subagents          │ │
                    │  │ MCP Server │  │        ↓                         │ │
                    │  │ (4 tools)  │  │  Decision Engine                 │ │
                    │  └────────────┘  └─────────────────────────────────┘ │
                    │  ┌────────────┐  ┌────────────┐  ┌───────────────┐  │
                    │  │ Audit Log  │  │ Portkey AI  │  │  PostgreSQL   │  │
                    │  │ (immutable)│  │ Gateway     │  │  (16 tables)  │  │
                    │  └────────────┘  └────────────┘  └───────────────┘  │
                    └──────────────────────────────────────────────────────┘
```

## 2. Component Architecture

### 2.1 Frontend (`frontend/`)

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Framework | React 19 + TypeScript | Single-page application |
| UI Library | MUI 9 (Material UI) | Accessible components (AR5) |
| Build Tool | Vite 8 | Dev server and production build |
| State | React hooks + API service | Server-driven state via REST |
| Chat | ChatBot component | Natural-language ticket channel (TM1) |

**Dashboards by role:** Employee, Manager, HR Officer, Payroll Officer, Administrator — each with role-appropriate views and permissions.

**8 View Tabs** (each with independent filters):
1. Employee — filter by name/ID, department, manager, country
2. Project — filter by project, milestone, owner, status
3. Assigned User — filter by HR user, team, unassigned
4. Task — filter by type, status, owner, priority
5. Date — filter by created/due/updated/closed with range picker
6. Status & Priority — filter by category, priority, status, overdue, approval queue
7. Agent Activity — filter by agent, mode, failures/overrides
8. Search — search by ticket number, name, keyword

### 2.2 Backend (`backend/`)

| Layer | Location | Purpose |
|-------|----------|---------|
| API | `app/api/` | REST endpoints (auth, tickets, approvals, projects, dashboard, views, tasks, notifications) |
| Agents | `app/agents/` | 2 orchestrators + 8 subagents + 6 specialist agents |
| AI Client | `app/ai/portkey_client.py` | Portkey SDK wrapper with fallback |
| Rules | `app/rules/guardrails.py` | Deterministic guardrails outside AI (SP2) |
| Middleware | `app/middleware/` | Idempotency (RO2), audit logging (SP4) |
| MCP Server | `mcp_server/` | 4 MCP tools with access checks (IT4, IT5, CS6) |
| Database | `db/` | SQLAlchemy ORM, 16 tables |

### 2.3 Database (`db/`)

| Table | Purpose |
|-------|---------|
| `users` | Employee records with role, department, country, language |
| `tickets` | HR tickets with category, priority, status, SLA, source channel |
| `case_events` | Immutable event log per ticket |
| `approvals` | Approval requests with requester/approver tracking |
| `attachments` | Document uploads linked to tickets |
| `projects` | Project management containers |
| `milestones` | Project milestones with target dates |
| `tasks` | Tasks linked to projects and tickets, with dependencies |
| `policies` | Versioned company policy documents |
| `saved_views` | Per-user saved filter configurations |
| `notifications` | User notifications for status changes and approvals |
| `sla_configs` | Priority-based SLA target and warning hours |
| `agent_registry` | Agent metadata: name, type, owner, tools, version, status (AR8) |
| `audit_log` | Immutable audit trail — who, what, when, approved by (SP4) |
| `runs` | End-to-end pipeline run records with tokens, cost, stop reason |
| `run_steps` | Per-step trace within a run: agent, tool, tokens, latency |
| `idempotency_keys` | Deduplication keys to prevent repeated actions (RO2) |

## 3. Data Flow

### 3.1 Ticket Processing Pipeline

```
Employee submits ticket (web form or chat)
        │
        ▼
  ┌─────────────────────┐
  │  Input Sanitization  │  ← SP1: treat all input as untrusted
  │  (guardrails.py)     │  ← Forbidden patterns stripped
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐
  │  Orchestrator 1:     │  ← Claude Haiku via Portkey (fast, cheap)
  │  Triage Agent        │  ← Classifies: category, priority, sensitivity
  │                      │  ← Falls back to keyword rules when API unavailable
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐
  │  Orchestrator 2:     │  ← Routes to correct subagent
  │  Case Router         │  ← Checks permissions via MCP tools
  │                      │  ← Creates execution plan
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐
  │  Subagent Execution  │  ← One of 8 specialist agents
  │  (Pydantic-validated)│  ← Claude Sonnet for complex, Haiku for simple
  │                      │  ← Uses MCP tools for data lookup
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐
  │  Decision Engine     │  ← Determines: resolved / needs_approval / escalated
  │                      │  ← Sensitive cases auto-escalate (AG3)
  │                      │  ← Low confidence → human approval
  └──────────┬──────────┘
             ▼
  ┌─────────────────────┐
  │  Audit & Storage     │  ← Immutable audit log entry
  │                      │  ← Run + RunSteps persisted
  │                      │  ← Ticket status updated
  │                      │  ← Notifications dispatched
  └─────────────────────┘
```

### 3.2 Approval Flow

```
Agent decides "needs_approval"
        │
        ▼
  Approval record created → Notification to approver
        │
        ▼
  Approver reviews (Manager/HR/Payroll)
        │
        ├── APPROVE → Ticket status → RESOLVED
        ├── REJECT  → Ticket status → REOPENED
        └── TIMEOUT → Escalate to backup approver (AR2)

  Guardrail: Self-approval blocked (AR1)
  Guardrail: Conflict-of-interest blocked (AR1)
```

## 4. Agent Architecture

### 4.1 Orchestrators

| Agent | Model | Temperature | Purpose |
|-------|-------|-------------|---------|
| **Triage Orchestrator** | Claude Haiku 3.5 | 0.2 | Classify category, priority, sensitivity. Fast and cheap for every incoming ticket. |
| **Case Orchestrator** | Claude Sonnet 4 | 0.4 | Route to correct subagent, check permissions, create execution plan. |

### 4.2 Subagents

| Agent | Model | Category | Purpose |
|-------|-------|----------|---------|
| **Payroll Agent** | Claude Sonnet 4 | salary | Salary inquiries, payment issues, bonus requests, compensation |
| **Leave Agent** | Claude Haiku 3.5 | leave | Leave balance, requests, policy enforcement |
| **Policy Agent** | Claude Sonnet 4 | policy | Policy questions with cited sources (IT3) |
| **Access Agent** | Claude Haiku 3.5 | access | Login issues, password resets, VPN, system permissions |
| **Benefits Agent** | Claude Haiku 3.5 | benefits | Health insurance, dental, gym, training budget |
| **Onboarding Agent** | Claude Haiku 3.5 | onboarding | New employee setup, orientation, checklists |
| **Compliance Agent** | Claude Sonnet 4 | compliance | GDPR, data privacy, background checks, audits |
| **Grievance Agent** | Claude Sonnet 4 | grievance | Workplace complaints — always escalates to HR |

### 4.3 Specialist Agents (Advanced)

| Agent | Purpose | Reference |
|-------|---------|-----------|
| **Intake & Triage Agent** | Reads incoming tickets, classifies category/priority/intent | AG1 |
| **Policy & Compliance Agent** | Checks handbooks and labor laws, drafts compliant answers | AG1 |
| **Workflow Execution Agent** | Runs deterministic fixed-order steps (account provisioning, leave balances) | AG2 |
| **Task Decomposition Agent** | Splits multi-department requests into parallel subtasks | AG5 |
| **Autonomous Resolution Agent** | Handles low-risk routine requests within strict limits | AG4 |
| **Approval Gatekeeper Agent** | Pauses sensitive actions for human approval | AG3 |

## 5. Portkey AI Gateway Integration

### 5.1 Model Routing (CS8)

```
Ticket Complexity    → Model Selection
─────────────────    ─────────────────
Triage / FAQ         → Claude Haiku 3.5  (fast, $0.80/$4.00 per 1M tokens)
Policy reasoning     → Claude Sonnet 4   (complex, $3.00/$15.00 per 1M tokens)
Multi-step cases     → Claude Sonnet 4   (orchestration)
```

### 5.2 Four Token-Saving Modes

| Mode | Description | Env Var |
|------|-------------|---------|
| `exact_cache` | Portkey exact caching for repeated queries | `TOKEN_SAVING_MODE=exact_cache` |
| `prompt_cache` | Anthropic ephemeral prompt caching for long system prompts | `TOKEN_SAVING_MODE=prompt_cache` |
| `model_routing` | Downgrade low-complexity tickets to Haiku | `TOKEN_SAVING_MODE=model_routing` |
| `compression` | Trim tool outputs, summarize older messages | `TOKEN_SAVING_MODE=compression` |

### 5.3 Budget Controls

- `MONTHLY_TOKEN_BUDGET`: Hard token limit enforced via Portkey Budget Controls
- `MAX_TOKENS_PER_REQUEST`: Per-request cap (default 4096)
- `RATE_LIMIT_RPM`: Requests per minute (default 60)

### 5.4 Metadata Tagging

Every Portkey request includes custom headers:
- `x-portkey-metadata-ticket_type`: triage, reasoning, etc.
- `x-portkey-metadata-agent_name`: which agent made the call
- `x-portkey-metadata-case_id`: links to the ticket
- `x-portkey-metadata-run_id`: links to the pipeline run

## 6. Security Architecture

### 6.1 Deterministic Guardrails (SP2) — `app/rules/guardrails.py`

These rules execute as hard code outside the AI model:

| Guardrail | Reference | Description |
|-----------|-----------|-------------|
| Self-approval prevention | AR1 | `requester_id == approver_id` blocked |
| Conflict-of-interest | AR1 | Cannot act on case involving yourself |
| Role-based permissions | RBAC | 5 roles × action matrix |
| Input sanitization | SP1 | SQL injection, XSS, secrets stripped |
| PII masking | SP5/OB4 | SSN, email, card, phone masked in logs |
| Status transitions | CS1/CS4 | Only valid state transitions allowed |
| Sensitive action gating | AG3 | salary_adjustment, termination, etc. require human |
| Confidence threshold | AG3 | confidence < 0.85 → human approval |

### 6.2 Role-Based Access Control

| Role | Ticket Access | Approval | System |
|------|--------------|----------|--------|
| Employee | Own tickets only | View own | — |
| Manager | Team tickets | Approve/reject | — |
| HR Officer | All tickets | Approve/reject/close/reopen | — |
| Payroll | Salary tickets only | Approve payroll | — |
| Admin | All tickets | All approvals | Configure/monitor |

### 6.3 Immutable Audit Log (SP4)

Every state change records: who requested, what changed, who approved, when. The `audit_log` table is append-only — no UPDATE or DELETE operations.

## 7. API Endpoints

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/login` | Authenticate and get token + permissions |
| GET | `/auth/roles` | List available roles and test users |
| POST | `/auth/verify` | Verify current session |
| POST | `/auth/logout` | Logout |

### Tickets
| Method | Path | Description |
|--------|------|-------------|
| GET | `/tickets/` | List tickets (role-filtered) |
| POST | `/tickets/` | Create ticket |
| GET | `/tickets/{id}` | Get ticket detail with history |
| PATCH | `/tickets/{id}` | Update ticket |
| POST | `/tickets/{id}/assign` | Assign to user |
| POST | `/tickets/{id}/close` | Close ticket |
| POST | `/tickets/{id}/reopen` | Reopen ticket |
| POST | `/tickets/{id}/escalate` | Escalate priority |
| POST | `/tickets/{id}/comment` | Add comment |
| POST | `/tickets/{id}/process` | Process with AI agents |
| GET | `/tickets/{id}/events` | Get event history |
| GET | `/tickets/stats/summary` | Ticket statistics |

### Approvals
| Method | Path | Description |
|--------|------|-------------|
| POST | `/approvals/` | Create approval request |
| POST | `/approvals/{id}/action` | Approve or reject |
| GET | `/approvals/{id}` | Get approval details |
| POST | `/approvals/{id}/timeout` | Escalate to backup approver |

### Projects
| Method | Path | Description |
|--------|------|-------------|
| GET | `/projects/` | List projects |
| POST | `/projects/filter` | Filter projects |
| GET | `/projects/{id}/tasks` | Get project tasks |

### Dashboard & Runs
| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard/runs` | List pipeline runs |
| GET | `/dashboard/runs/{id}` | Run detail with steps |
| POST | `/dashboard/runs/{id}/stop` | Stop a running pipeline |

### Chat
| Method | Path | Description |
|--------|------|-------------|
| POST | `/chat` | Natural-language message via agent pipeline |

### MCP
| Method | Path | Description |
|--------|------|-------------|
| POST | `/mcp/verify-permissions` | Verify user permissions |

### System
| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | API root |
| GET | `/health` | Health check |
| GET | `/agents/status` | Agent registry status |

## 8. Architectural Decision Records

### ADR-1: Two-Orchestrator Pipeline

**Decision:** Separate triage from case routing into two orchestrators.

**Rationale:** Triage uses Haiku (cheap, fast) for every ticket. Case routing uses Sonnet (expensive, smart) only when needed. This cuts costs by 60-70% compared to running everything through Sonnet.

**Trade-off:** Slightly higher latency from two sequential AI calls vs. one, but the cost savings justify it.

### ADR-2: Portkey AI Gateway over Direct Anthropic API

**Decision:** Route all Claude calls through Portkey.

**Rationale:** Portkey provides: (1) exact caching to deduplicate repeated queries, (2) custom metadata for per-ticket cost tracking, (3) budget controls to enforce spending limits, (4) model routing via configs, (5) unified observability across all agents.

**Trade-off:** Added network hop (~10ms), but the operational benefits (cost visibility, caching, budget enforcement) outweigh the latency.

### ADR-3: Rule-Based Fallback for All Agents

**Decision:** Every agent has a keyword-based fallback when AI is unavailable.

**Rationale:** Ensures the system degrades gracefully (RO3). When API keys are absent or the service is down, tickets are still classified, routed, and given basic responses. The system stays operational in reduced mode.

### ADR-4: Deterministic Guardrails Outside AI

**Decision:** Critical business rules (self-approval, status transitions, input sanitization) are enforced in Python code, not in AI prompts.

**Rationale:** AI models can be manipulated via prompt injection. Guardrails in code are deterministic and cannot be bypassed (SP2).

### ADR-5: PostgreSQL with SQLAlchemy ORM

**Decision:** Use PostgreSQL as the single source of truth.

**Rationale:** Relational integrity for tickets, approvals, and audit trails. JSONB columns for flexible metadata. Mature tooling with SQLAlchemy. The 16-table schema covers all requirements without over-engineering.

### ADR-6: MCP Tools with Least-Privilege Access

**Decision:** Each MCP tool checks caller permissions before executing.

**Rationale:** Even when an agent requests data, the tool verifies the acting user's role has the required permission (IT4, AP7). The payroll_record tool, for example, is restricted to payroll/hr/admin roles.
