# HireDesk
AI agents for HR ticket management (capstone prototype). All data is invented.

**Status:** planned. Update this file as parts start working.

## Stack
React (Vite, TypeScript, MUI) · FastAPI · PostgreSQL · Claude Agent SDK · MCP · Docker Compose · pytest

## Main demo journey
"I changed my bank account and my salary is missing."
1. Employee raises it in chat or the web form.
2. Triage marks it sensitive (pay) and creates one case.
3. Subagents check payroll and policy, then prepare a fix.
4. A payroll officer approves, rejects or sends it back.
5. The change runs once, the employee is notified, and the trace shows every step.

## Run (target setup)
```bash
cp .env.example .env        # add ANTHROPIC_API_KEY
docker compose up --build
docker compose exec backend python -m app.db.seed
docker compose exec backend pytest
```
UI: http://localhost:5173 · API docs: http://localhost:8000/docs

## Environment
| Variable | Example |
|---|---|
| ANTHROPIC_API_KEY | (never commit) |
| DATABASE_URL | postgresql+psycopg://hiredesk:hiredesk@db:5432/hiredesk |
| TRIAGE_MODEL | claude-haiku-5-5 |
| ANSWER_MODEL | claude-sonnet-5-6 |
| APPROVAL_TIMEOUT_MINUTES | 60 |

## Demo users
employee, manager, hr, payroll, admin. Login is simulated.

## Real, simulated, designed only
- Real: API, database, rules, agents, MCP server.
- Simulated: HR, payroll, leave and policy systems, login, notifications, email.
- Designed only: company cloud hosting and data residency.

## AI use
Code is generated with Claude. Named reviewer and owner: _your name_.
