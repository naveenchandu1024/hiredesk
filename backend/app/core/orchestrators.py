"""2 orchestrators: HR Operations and Payroll & Finance."""
import json, uuid, logging
from datetime import datetime
from app.core import subagents as s, tools
from db import Models as m

FINANCE = {"salary", "benefits"}

class Case:
    def __init__(self, db, ticket, run):
        self.db, self.t, self.run, self.lead = db, ticket, run, "hr_ops_orchestrator"
    def step(self, agent, out, tokens=0):
        self.db.add(m.RunStep(run_id=self.run.id, step_name=agent, agent=agent, output_data=out, tokens=tokens))
        self.db.commit()
    def llm(self, result):
        parsed, tokens, cost = result
        self.run.total_tokens = (self.run.total_tokens or 0) + tokens
        self.run.estimated_cost = (self.run.estimated_cost or 0) + cost
        return parsed
    def finish(self, status, summary, run_status="COMPLETED", reason="completed", checkpoint=None):
        self.t.status, self.t.updated_at = status, datetime.utcnow()
        if status == "RESOLVED":
            self.t.resolution = summary
        self.run.status, self.run.stop_reason = run_status, reason
        self.run.final_result = json.dumps(checkpoint) if checkpoint else summary
        self.run.completed_at = datetime.utcnow()
        self.db.add(m.CaseEvent(ticket_id=self.t.id, event_type=status, description=summary, user_id=self.lead))
        self.db.add(m.Notification(user_id=self.t.owner, title=f"{self.t.id}: {status}", message=summary,
                                   type="info", related_ticket_id=self.t.id))
        self.db.commit()
        return {"decision": status, "summary": summary, "next_action": status, "run_id": self.run.id,
                "ticket_id": self.t.id, "orchestrator": self.lead}

def run_case(db, ticket, actor, existing_run_id=None):
    t = db.get(m.Ticket, ticket["id"])
    run = db.get(m.Run, existing_run_id) if existing_run_id else None
    if not run:
        run = m.Run(id=str(uuid.uuid4()), ticket_id=t.id, status="RUNNING")
        db.add(run); db.commit()
    c = Case(db, t, run)
    try:
        if t.automation_halted or t.status == "HUMAN_TAKEOVER":
            return s.audit_override(c, "a person has taken over")
        if existing_run_id:                                  # resume after approval
            cp = json.loads(run.final_result)
            c.lead = cp["lead"]
            return c.finish("RESOLVED", s.workflow_execution(c, cp["action"], cp["triage"]))
        tri = s.intake_triage(c)
        if tri.get("injected"):
            return s.audit_override(c, "possible prompt injection")
        if tri.get("degraded"):
            return s.resilience_state(c, "AI service unavailable (check Portkey key and model names)")
        if tri.get("_ai_degraded"):
            logging.warning("intake_triage: Claude unavailable, using keyword fallback for ticket %s", t.id)
        category, action = str(tri.get("category", "policy")), str(tri.get("action", "human"))
        t.category, t.priority, t.status = category, tri.get("priority", "medium"), "TRIAGED"
        c.lead = "payroll_finance_orchestrator" if category in FINANCE else "hr_ops_orchestrator"
        c.step("intake_triage", tri, run.total_tokens or 0)
        c.step(c.lead, {"routed_action": action})
        if float(tri.get("confidence", 0)) < 0.55:
            return s.resilience_state(c, "low confidence")
        if action == "answer":
            a = s.policy_compliance(c)
            return c.finish("RESOLVED", a) if a else s.resilience_state(c, "not found in approved policy")
        if action in ("letter", "password_reset"):
            return c.finish("RESOLVED", s.autonomous_resolution(c, action))
        if action == "decompose":
            depts = ["HR Operations", "Payroll", "IT"]
            c.step("payroll_finance_orchestrator", {"coordinating_with": "hr_ops_orchestrator"})
            return c.finish("IN_PROGRESS", s.task_decomposition(c, depts))
        if action == "onboarding":
            return c.finish("IN_PROGRESS", s.workflow_execution(c, action, tri))
        if action == "leave_request" and int(tri.get("leave_days") or 1) <= 3 \
                and tools.leave_balance(db, t.owner) >= int(tri.get("leave_days") or 1):
            db.add(m.Approval(ticket_id=t.id, requester_id=t.owner, approver_id="policy:auto", status="APPROVED",
                              reason="3 days or fewer with balance", resolved_at=datetime.utcnow()))
            db.commit()
            return c.finish("RESOLVED", s.workflow_execution(c, action, tri))
        role = {"leave_request": "manager", "salary_change": "payroll", "offboarding": "hr"}.get(action)
        if role:
            msg = s.approval_gatekeeper(c, action, role, tri)
            if msg:
                return c.finish("WAITING_APPROVAL", msg, "PAUSED", "paused",
                                {"next": "execute", "action": action, "triage": tri, "lead": c.lead})
        return s.resilience_state(c, "needs a person")
    except Exception as exc:
        logging.exception("case failed")
        db.rollback()
        return s.resilience_state(c, f"error: {exc}")

def resume_case_after_approval(db, ticket_id, approver_id):
    run = db.query(m.Run).filter(m.Run.ticket_id == ticket_id, m.Run.status == "PAUSED")\
            .order_by(m.Run.started_at.desc()).first()
    if not run:
        return {"error": "No paused run for this ticket"}
    return run_case(db, {"id": ticket_id}, approver_id, existing_run_id=run.id)
