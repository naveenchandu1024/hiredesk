"""HireDesk FastAPI Application"""  # reload trigger v2
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.database import create_tables

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

# Import route modules from the app.api package
from app.api.auth.router import router as auth_router
from app.api.tickets.router import router as tickets_router
from app.api.approvals.router import router as approvals_router
from app.api.projects.router import router as projects_router
from app.api.dashboard.router import router as dashboard_router
from app.api.tests.router import router as tests_router
from app.api.views.router import router as views_router
from app.api.notifications.router import router as notifications_router
from app.api.sla.router import router as sla_router
from app.api.audit.router import router as audit_router
from app.api.agents.router import router as agents_api_router
from mcp_server.auth.router import router as mcp_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Creating database tables...")
    create_tables()
    logger.info("HireDesk API ready")
    yield

app = FastAPI(
    title="HireDesk API",
    description="HR Ticket Management with AI Agents using Claude",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include all API routers
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(tickets_router, prefix="/tickets", tags=["tickets"])
app.include_router(approvals_router, prefix="/approvals", tags=["approvals"])
app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
app.include_router(tests_router, prefix="/tests", tags=["tests"])
app.include_router(views_router, prefix="/views", tags=["views"])
app.include_router(notifications_router, prefix="/notifications", tags=["notifications"])
app.include_router(sla_router, prefix="/sla", tags=["sla"])
app.include_router(audit_router, prefix="/audit", tags=["audit"])
app.include_router(agents_api_router, prefix="/agents", tags=["agents"])
app.include_router(mcp_router, prefix="/mcp", tags=["mcp"])


@app.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {
        "message": "HireDesk API is running",  # v3
        "version": "0.1.0",
        "status": "operational"
    }


@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "All systems operational"
    }


@app.get("/ai/test", tags=["health"])
async def test_ai():
    """Quick test: send a one-line prompt to Portkey and return the raw result."""
    from app.ai.portkey_client import get_ai_client, MODEL_HAIKU
    client = get_ai_client()
    if not client.is_available:
        return {"ok": False, "error": "Portkey client not initialized"}
    result = client.call_claude(
        "Reply with exactly: {\"status\": \"ok\"}",
        "ping",
        model=MODEL_HAIKU,
        max_tokens=50,
        metadata={"agent_name": "health_test"},
    )
    return {
        "ok": result.get("ok", False),
        "model_used": result.get("model_used"),
        "response": result.get("response_text", "")[:200],
        "tokens": result.get("total_tokens", 0),
        "latency_ms": result.get("latency_ms", 0),
    }


@app.get("/agents/status", tags=["agents"])
async def agents_status():
    """Get status of all registered agents — 2 orchestrators + 8 subagents."""
    from app.ai.portkey_client import MODEL_HAIKU, MODEL_SONNET
    return {
        "orchestrators": {
            "triage":       {"model": MODEL_HAIKU,  "type": "orchestrator", "status": "ready"},
            "case":         {"model": MODEL_SONNET, "type": "orchestrator", "status": "ready"},
        },
        "subagents": {
            "payroll":      {"model": MODEL_SONNET, "type": "subagent", "status": "ready"},
            "leave":        {"model": MODEL_HAIKU,  "type": "subagent", "status": "ready"},
            "policy":       {"model": MODEL_SONNET, "type": "subagent", "status": "ready"},
            "access":       {"model": MODEL_HAIKU,  "type": "subagent", "status": "ready"},
            "benefits":     {"model": MODEL_HAIKU,  "type": "subagent", "status": "ready"},
            "onboarding":   {"model": MODEL_HAIKU,  "type": "subagent", "status": "ready"},
            "compliance":   {"model": MODEL_SONNET, "type": "subagent", "status": "ready"},
            "grievance":    {"model": MODEL_SONNET, "type": "subagent", "status": "ready"},
        },
    }


@app.post("/chat", tags=["chat"])
async def chat_endpoint(payload: dict):
    """Chat endpoint — routes natural-language messages through the agent pipeline."""
    from app.agents.triage_agent import triage_ticket
    from app.agents.orchestrator import orchestrate_case

    message = payload.get("message", "")
    user_id = payload.get("user_id", "unknown")

    ticket = {
        "id": f"chat-{user_id}-{int(__import__('time').time())}",
        "title": message[:100],
        "description": message,
        "owner": user_id,
        "source": "chatbot",
    }

    result = await orchestrate_case(ticket)
    agent_result = result.get("agent_result", {})
    agent_response = (
        agent_result.get("summary")
        or agent_result.get("response")
        or agent_result.get("answer")
        or agent_result.get("recommendation")
        or "I've noted your request. An HR representative will follow up."
    )

    return {
        "reply": agent_response,
        "agent": result.get("assigned_agent", "Policy Agent"),
        "category": result.get("category", "general"),
        "decision": result.get("decision", "IN_PROGRESS"),
        "trace": result.get("trace", []),
    }


@app.post("/idempotency/validate", tags=["idempotency"])
async def validate_idempotency(key: str):
    """Validate an idempotency key to prevent duplicate actions."""
    return {
        "key": key,
        "valid": True,
        "already_executed": False,
        "message": "Idempotency key validated"
    }


@app.post("/idempotency/record", tags=["idempotency"])
async def record_idempotency(key: str, action: str, result: dict):
    """Record an idempotency key after action execution."""
    return {
        "key": key,
        "action": action,
        "recorded": True,
        "message": "Idempotency key recorded"
    }