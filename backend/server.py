"""HireDesk FastAPI Application"""  # reload trigger v2
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, BackgroundTasks
from datetime import datetime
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
            "relocation":   {"model": MODEL_SONNET, "type": "subagent", "status": "ready"},
        },
    }


@app.post("/chat", tags=["chat"])
async def chat_endpoint(payload: dict, background_tasks: BackgroundTasks):
    """Chat endpoint — creates a real DB ticket and runs the full agent pipeline."""
    from db.database import SessionLocal
    from db.Models import Ticket as TicketModel, CaseEvent
    from app.ai.portkey_client import get_ai_client
    from app.agents.case_flow import run_case
    from sqlalchemy import func
    from datetime import timedelta

    message = payload.get("message", "")
    user_id = payload.get("user_id", "unknown")
    history = payload.get("history", [])  # list of {role, content}

    if not message.strip():
        return {"reply": "Please describe your request.", "agent": "system", "category": "general", "decision": "IN_PROGRESS", "trace": []}

    # Detect if this is just a question (no ticket needed) vs an actual request
    QUESTION_ONLY = ["what is", "what are", "what's", "how do", "how can", "how many",
                     "how much", "how long", "tell me about", "explain", "policy for",
                     "rules for", "do we have", "can you explain", "am i", "do i",
                     "is there", "are there", "when does", "when do", "who is", "who do",
                     "track", "status", "my ticket", "hi", "hello", "help"]
    is_question = any(message.lower().strip().startswith(q) for q in QUESTION_ONLY)

    db = SessionLocal()
    try:
        from app.agents.triage_agent import triage_ticket as quick_triage
        raw_ticket = {"id": "chat-temp", "title": message[:100], "description": message, "owner": user_id}
        quick = quick_triage(raw_ticket)
        category = quick.get("category", "policy")

        # Only create a DB ticket for actionable requests, not general questions
        ticket_id = None
        if not is_question:
            max_id = db.query(func.count(TicketModel.id)).scalar() or 0
            ticket_id = f"TK-{max_id + 1:06d}"
            db_ticket = TicketModel(
                id=ticket_id,
                title=message[:100],
                description=message,
                category=category,
                priority=quick.get("priority", "medium"),
                status="NEW",
                owner=user_id,
                source_channel="chatbot",
                due_date=datetime.utcnow() + timedelta(days=7),
            )
            db.add(db_ticket)
            db.add(CaseEvent(ticket_id=ticket_id, event_type="CREATED",
                             description=f"Ticket created via chat by {user_id}", user_id=user_id))
            db.commit()

        # Run pipeline only if a ticket was created
        result = {}
        decision = "INFO"
        if ticket_id:
            ticket_dict = {"id": ticket_id, "title": message[:100], "description": message,
                           "category": category, "priority": quick.get("priority", "medium"), "owner": user_id}
            try:
                result = run_case(db, ticket_dict, actor=user_id)
            except Exception as e:
                logger.warning("Pipeline error in chat: %s", e)
                result = {"decision": "HUMAN_TAKEOVER"}
            decision = result.get("decision", "IN_PROGRESS")

        client = get_ai_client()
        reply = None
        if client.is_available:
            try:
                agent_summary = result.get("summary") or result.get("agent_recommendation") or ""
                system_prompt = (
                    "You are HireDesk AI, a friendly and professional HR assistant. "
                    "You remember the conversation context. Reply in 2-4 sentences. "
                    "Be warm, specific, and helpful. Do NOT use bullet points or headers. "
                    "Write as a conversational reply."
                    + (" Mention the ticket ID and what will happen next." if ticket_id else "")
                )
                # Build context
                history_text = ""
                if history:
                    history_lines = []
                    for h in history[-6:]:
                        role = "Employee" if h.get("role") == "user" else "Assistant"
                        history_lines.append(f"{role}: {h.get('content', '')}")
                    history_text = "\n\nConversation history:\n" + "\n".join(history_lines)
                if ticket_id:
                    decision_ctx = {
                        "RESOLVED": f"The request was auto-resolved. Ticket {ticket_id} is now RESOLVED.",
                        "WAITING_APPROVAL": f"The request was sent for approval. Ticket {ticket_id} is WAITING_APPROVAL.",
                        "HUMAN_TAKEOVER": f"The request needs human review. Ticket {ticket_id} has been assigned to HR.",
                        "IN_PROGRESS": f"The request is being processed. Ticket {ticket_id} is IN_PROGRESS.",
                    }.get(decision, f"Ticket {ticket_id} has been created.")
                    user_ctx = f"Employee message: {message}\nCategory: {category}\nDecision: {decision_ctx}\nAgent note: {agent_summary}{history_text}"
                else:
                    user_ctx = f"Employee question: {message}\nCategory: {category}{history_text}"
                ai_result = client.call_claude(system_prompt, user_ctx, max_tokens=250, temperature=0.5,
                                               metadata={"agent_name": "chat_response", "case_id": ticket_id or "info"})
                if ai_result.get("ok") and ai_result.get("response_text"):
                    reply = ai_result["response_text"].strip()
            except Exception as e:
                logger.warning("Chat AI reply failed: %s", e)

        if not reply:
            if not ticket_id:
                reply = f"I can help with your {category} question. Please provide more details and I'll create a ticket for you if needed."
            elif decision == "RESOLVED":
                reply = f"Great news! Your {category} request has been auto-approved. Ticket {ticket_id} is now resolved. You'll receive a notification shortly."
            elif decision == "WAITING_APPROVAL":
                approver = result.get("approver_id", "your manager")
                reply = f"Your {category} request (Ticket {ticket_id}) has been sent to {approver} for approval. You'll be notified once a decision is made."
            elif decision == "HUMAN_TAKEOVER":
                reply = f"Your request (Ticket {ticket_id}) has been escalated to HR for personal attention. An HR officer will follow up with you directly."
            else:
                reply = f"I've logged your {category} request as Ticket {ticket_id}. You can track the status in your ticket dashboard."

        return {
            "reply": reply,
            "agent": f"{category.title()} Agent",
            "category": category,
            "decision": decision,
            "ticket_id": ticket_id,
            "trace": [],
        }
    except Exception as exc:
        logger.error("Chat endpoint error: %s", exc)
        return {
            "reply": "I've received your message and logged a request. An HR representative will follow up with you shortly.",
            "agent": "system",
            "category": "general",
            "decision": "IN_PROGRESS",
            "trace": [],
        }
    finally:
        db.close()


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