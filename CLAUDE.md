# Project instructions for Claude Code
HireDesk: HR ticket agents. Read ARCHITECTURE.md and MILESTONES.md before changing code.

## Layout
- frontend/ : React, Vite, TypeScript, MUI
- backend/app/api, rules, agents, mcp_server, db
- backend/tests

## Commands
- Start: `docker compose up --build`
- Seed: `docker compose exec backend python -m app.db.seed`
- Test: `docker compose exec backend pytest`
- Frontend check: `cd frontend && npm run build`

## Rules
1. Permissions, approvals and state changes live in `rules/`, never only in prompts or the UI.
2. Every write checks the user's role, uses an idempotency key and adds an audit event.
3. Every agent run and tool call records case_id and run_id.
4. Validate agent output with Pydantic before use.
5. Invented data only. Never commit keys or read `.env`.
6. Each view tab keeps its own filter state.
7. Forms and tables must work with keyboard and screen reader.

## How to work
- One milestone at a time, smallest working version first.
- Add tests for rules and run them before saying something is done.
- Report failures honestly. Never weaken a test to make it pass.
- Ask before adding a dependency or deleting data.
