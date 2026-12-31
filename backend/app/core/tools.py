"""Real tools. Run only through guard.invoke (scope, halt, approval, idempotency)."""
from datetime import datetime, timedelta
from app.tools import guard
from db import Models as m

ANNUAL = 24

def _audit(db, case_id, action, value):
    t = db.get(m.Ticket, case_id)
    db.add(m.AuditLog(actor=t.owner, action=action, target_type="ticket", target_id=case_id, new_value=value))

def leave_balance(db, owner):
    rows = db.query(m.AuditLog).filter(m.AuditLog.actor == owner, m.AuditLog.action == "leave_deducted").all()
    return ANNUAL - sum(r.new_value.get("days", 0) for r in rows)

def get_leave_balance(db, case_id):
    return {"balance": leave_balance(db, db.get(m.Ticket, case_id).owner)}

def update_leave_balance(db, case_id, days: int):
    left = leave_balance(db, db.get(m.Ticket, case_id).owner) - days
    if days < 1 or left < 0:
        raise ValueError(f"cannot deduct {days} day(s); balance would be {left}")
    _audit(db, case_id, "leave_deducted", {"days": days})
    return {"message": f"{days} day(s) of leave deducted, {left} remaining."}

def _tasks(db, case_id, titles, days=5):
    proj = db.query(m.Project).filter(m.Project.name == "HR case work").first()
    if not proj:
        proj = m.Project(name="HR case work", owner_id="system", status="active")
        db.add(proj); db.flush()
    for title in titles:
        db.add(m.Task(project_id=proj.id, title=title[:200], status="todo", priority="medium", parent_ticket_id=case_id,
                      due_date=datetime.utcnow() + timedelta(days=days)))
    return {"message": "Tasks created: " + "; ".join(titles)}

def create_subtask(db, case_id, titles: list):
    return _tasks(db, case_id, titles)

def start_offboarding(db, case_id):
    return _tasks(db, case_id, ["IT: revoke access", "HR: exit interview", "Finance: final pay"])

def provision_account(db, case_id):
    return _tasks(db, case_id, ["IT: create email", "HR: create employee record", "IT: issue laptop"])

def record_payroll_adjustment(db, case_id):
    _audit(db, case_id, "payroll_adjustment", {"note": "approved (simulated payroll system)"})
    return {"message": "Payroll change recorded for the next cycle (simulated)."}

def generate_employment_letter(db, case_id):
    t = db.get(m.Ticket, case_id)
    u = db.query(m.User).filter(m.User.username == t.owner).first()
    name = u.full_name if u else t.owner
    return {"message": f"EMPLOYMENT LETTER\n{datetime.utcnow():%d %b %Y}\nThis confirms that {name} is employed by HireDesk"
                       f" in the {u.department if u and u.department else 'company'} department."}

def send_password_reset(db, case_id):
    _audit(db, case_id, "password_reset_sent", {})
    return {"message": "A one-time password reset link has been sent (simulated email)."}

def create_approval_request(db, case_id, approver_id: str, reason: str):
    t = db.get(m.Ticket, case_id)
    db.add(m.Approval(ticket_id=case_id, requester_id=t.owner, approver_id=approver_id, status="PENDING",
                      reason=reason, agent_recommendation=reason, agent_decision="escalate"))
    db.add(m.Notification(user_id=approver_id, title="Approval needed", message=reason, type="info",
                          related_ticket_id=case_id))
    return {"message": f"Sent to {approver_id} for approval."}

for _f in (get_leave_balance, update_leave_balance, create_subtask, start_offboarding, provision_account,
           record_payroll_adjustment, generate_employment_letter, send_password_reset, create_approval_request):
    guard.register(_f.__name__, _f)
