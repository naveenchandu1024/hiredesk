"""Policy Agent — answers HR policy questions with citations.

Decision chain:
  1. Try Gemini (structured JSON with citations)
  2. Try Portkey/Claude (if configured)
  3. Fall back to keyword-matching over approved policies
"""
import json
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Approved company policy knowledge base
COMPANY_POLICIES: Dict[str, str] = {
    "work_hours":        "Standard hours are 9 AM – 5 PM. Flexible arrangements require manager approval.",
    "remote_work":       "Employees may work remotely up to 2 days/week without prior approval. Beyond that requires manager sign-off.",
    "annual_leave":      "All full-time employees accrue 20 days annual leave per year. Unused leave up to 5 days rolls over.",
    "sick_leave":        "Up to 10 days/year. Medical certificate required for absences exceeding 3 consecutive days.",
    "casual_leave":      "Up to 5 days/year for personal matters. Advance notice of at least 1 day required.",
    "bereavement_leave": "3 days paid for immediate family (spouse, parent, child); 1 day for extended family.",
    "expense_policy":    "Expenses above $500 require pre-approval. Submit receipts within 30 days on the HR portal.",
    "reimbursement":     "Travel, accommodation and business meals are reimbursable with receipts and manager approval.",
    "overtime":          "Overtime above 40h/week is compensated at 1.5× rate or time-off-in-lieu, by mutual agreement.",
    "probation":         "New employees serve a 3-month probation. Leave accrues from day 1 but cannot be taken in first 30 days.",
    "code_of_conduct":   "All employees must sign the Code of Conduct annually. Violations are subject to disciplinary action.",
    "data_privacy":      "Employee data is handled per GDPR/local regulations. Requests for personal data must go through HR.",
    "conflicts_of_interest": "Must be disclosed in writing to HR and your manager within 5 business days of becoming aware.",
    "dress_code":        "Business casual Monday–Thursday; smart casual on Fridays. Client-facing roles require business formal.",
    "performance_review": "Annual reviews in January. Mid-year check-ins in July. Ratings scale: 1 (below) to 5 (exceptional).",
    "promotion":         "Promotions require a performance rating ≥ 4 for 2 consecutive years, manager nomination, and HR approval.",
    "training_budget":   "Each employee has a $1 500/year training budget. Must be pre-approved; receipts required.",
    "parental_leave":    "16 weeks paid maternity leave; 2 weeks paid paternity leave. Can be extended unpaid up to 1 year.",
    "salary_review":     "Salary adjustments occur annually in February, based on performance rating and market benchmarks.",
    "termination_notice":"Employees must give 2 weeks notice; company gives 4 weeks (or payment in lieu) for involuntary termination.",
}

_PORTKEY_SYSTEM = (
    "You are an HR Policy Agent. Answer the question using ONLY the provided policies.\n"
    "NEVER invent policies. If not covered, say so.\n"
    "Return ONLY valid JSON with keys: answer, policy_section, compliance_status, citations.\n"
    "compliance_status: compliant | needs_review | non_compliant | not_found"
)


def answer_policy_question(ticket: Dict[str, Any]) -> Dict[str, Any]:
    combined = f"{ticket.get('title','')} {ticket.get('description','')}".lower()
    case_id  = ticket.get("id", "unknown")
    question = f"{ticket.get('title','')} — {ticket.get('description','')}"

    # ── 1. Try Gemini ──────────────────────────────────────────
    try:
        from app.ai.gemini_client import gemini_policy_answer
        parsed = gemini_policy_answer(question, COMPANY_POLICIES)
        if parsed and "answer" in parsed and parsed.get("policy_section") != "not_found":
            logger.info("Gemini policy answer ticket=%s section=%s",
                        case_id, parsed.get("policy_section"))
            return {
                "status": "success", "ticket_id": case_id,
                "answer": parsed["answer"],
                "policy_section": parsed.get("policy_section", "general"),
                "compliance_status": parsed.get("compliance_status", "compliant"),
                "citations": parsed.get("citations", []),
                "model": "gemini-2.0-flash",
            }
    except Exception as e:
        logger.debug("Gemini policy skipped: %s", e)

    # ── 2. Try Portkey/Claude ──────────────────────────────────
    try:
        from app.ai.portkey_client import get_ai_client, MODEL_SONNET
        client     = get_ai_client()
        policy_ctx = "\n".join(f"[{k}]: {v}" for k, v in COMPANY_POLICIES.items())
        ai_result  = client.call_claude(
            _PORTKEY_SYSTEM,
            f"Policies:\n{policy_ctx}\n\nQuestion: {question}",
            model=MODEL_SONNET,
            metadata={"agent_name": "policy", "case_id": case_id},
            max_tokens=1024,
        )
        text = ai_result.get("response_text", "")
        if text and ai_result.get("model_used") != "fallback-rule-based":
            parsed = json.loads(text)
            return {
                "status": "success", "ticket_id": case_id, **parsed,
                "model": ai_result.get("model_used", "claude-sonnet"),
            }
    except Exception as e:
        logger.debug("Portkey policy skipped: %s", e)

    # ── 3. Keyword-matching fallback ───────────────────────────
    return _keyword_answer(combined, case_id, question)


def _keyword_answer(combined: str, case_id: str, question: str) -> dict:
    matched_key   = None
    matched_value = None
    best_overlap  = 0

    for key, value in COMPANY_POLICIES.items():
        words    = set(key.replace("_", " ").split()) | set(value.lower().split())
        q_words  = set(combined.split()) - {"i", "a", "the", "my", "is", "to", "for",
                                             "and", "or", "not", "can", "what", "how"}
        overlap  = len(words & q_words)
        if overlap > best_overlap:
            best_overlap  = overlap
            matched_key   = key
            matched_value = value

    if matched_key:
        return {
            "status": "success", "ticket_id": case_id,
            "answer": f"Per company policy [{matched_key.replace('_', ' ').title()}]: {matched_value}",
            "policy_section": matched_key,
            "compliance_status": "compliant",
            "citations": [matched_key],
            "model": "keyword-matching",
        }

    return {
        "status": "handover", "ticket_id": case_id,
        "answer": "I could not find a specific policy covering this question. An HR representative will follow up.",
        "policy_section": "not_found",
        "compliance_status": "not_found",
        "citations": [],
        "model": "keyword-matching",
    }
