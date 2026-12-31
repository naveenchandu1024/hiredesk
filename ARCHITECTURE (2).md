# Architecture
Principle: **agents suggest, code enforces, people decide sensitive matters.**

```
React UI
   | REST
FastAPI: auth, roles, case state machine, approvals, audit
   |                          |
PostgreSQL          Agent layer (Claude Agent SDK)
                       Triage
                       Case orchestrator <-> Project orchestrator
                       Subagents: policy, leave, payroll, access
                              | pre-tool and post-tool hooks
                       MCP server (sign-in, access checks)
                              |
                       Simulated HR, payroll, leave, policy data
```

## Agents
| Agent | Duty | Model | Can write? |
|---|---|---|---|
| Triage | category, priority, sensitivity | Haiku | no |
| Case orchestrator | plan, delegate, combine | Sonnet | case notes |
| Project orchestrator | suggest tasks and milestones | Sonnet | suggestions only |
| Policy | cited answers from current policy | Sonnet | no |
| Leave | balance and request | Haiku | via workflow |
| Payroll | diagnose, prepare a change | Sonnet | no, approval needed |
| Access | joiner and leaver tasks | Haiku | tasks only |

The case orchestrator owns the case. The project orchestrator owns linked project work and replies with structured messages:
`{case_id, run_id, task, status, result, errors}`

If agents disagree, fail or return partial results, the case goes to a person with what is known.

## Ways of working
| Way | Example |
|---|---|
| Fixed workflow (code) | leave request |
| Human approval | bank or salary change |
| Autonomous, max 8 turns | policy question |
| Task breakdown | missing salary, joiner |
| Human only | harassment, grievance |

## Case states
`NEW -> TRIAGED -> IN_PROGRESS -> WAITING_APPROVAL -> RESOLVED -> CLOSED`
Also `WAITING_EMPLOYEE`, `ESCALATED`, `HUMAN_TAKEOVER`, `REOPENED`. Only code changes state, from an allowed-transitions table.

## Database
users, cases, case_events (history), comments, attachments, approvals, projects, milestones, tasks, task_dependencies, notifications, runs, run_steps (tokens, cost, latency, errors, stop reason), idempotency_keys, policies (versioned), saved_views.

## API
`/auth/login` · `/tickets` · `/tickets/{id}` (comment, assign, escalate, close, reopen) · `/chat` · `/approvals/{id}` · `/runs/{id}` · `/runs/{id}/stop` · `/projects` · `/tasks` · `/views/{tab}` · `/dashboard`

## Safety rules (in code)
- An agent gets the acting user's permissions or fewer, including subagents.
- Nobody approves their own request or handles a complaint about themselves.
- No pay or employment change without a recorded approval.
- Waiting approvals move to a named backup after the timeout.
- Writes use an idempotency key, so retries never repeat an action.
- Messages, attachments and tool results are untrusted.
- Logs mask bank details, salary and IDs.
- Run stop reasons: completed, handed_over, rejected, failed, limit_reached.

## Cost
Four switchable options: model routing, prompt caching, on-demand tool loading, history summarising. Compare each on the same test cases. Non-urgent summaries use the Message Batches API.

## Choices
| Option | Verdict |
|---|---|
| Fixed workflow only | cheap and safe, weak on unclear requests |
| One model with tools | simple, but tool access is too broad |
| Skills | good for reusable HR procedures |
| Multiple agents | chosen for limited access and clear duties; costs more tokens |

## Open items
Data residency needs a cloud-hosted Claude deployment in an approved region. Hosting comparison and retention periods are still to be written.
