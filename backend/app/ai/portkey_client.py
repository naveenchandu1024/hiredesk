"""Central Portkey AI Gateway client for HireDesk.

Requires BOTH keys in backend/.env:
  PORTKEY_API_KEY=<company gateway key>
  ANTHROPIC_API_KEY=sk-ant-api03-...   (from console.anthropic.com/settings/keys)

Call path: App → portkeygateway.perficient.com → Anthropic API → Claude

Without a valid ANTHROPIC_API_KEY the client stays offline (is_available=False).
The pipeline will use keyword-based triage fallback but never crashes.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ── Models ────────────────────────────────────────────────────────
MODEL_HAIKU = os.getenv("MODEL_FAST", "claude-haiku-5-5")
MODEL_SONNET = os.getenv("MODEL_SMART", "claude-sonnet-5-6")

# Pricing per 1 M tokens (USD)
_PRICING: Dict[str, Dict[str, float]] = {
    MODEL_HAIKU:  {"input": 0.80, "output": 4.00},
    MODEL_SONNET: {"input": 3.00, "output": 15.00},
}


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default)


def _env_int(key: str, default: int = 0) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except (TypeError, ValueError):
        return default


def _extract_json(text: str) -> Optional[dict]:
    clean = re.sub(r"```(?:json)?", "", text).strip().strip("`")
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", clean, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return None


class PortkeyClient:
    """
    Routes Claude calls: App → company Portkey gateway → Anthropic API → Claude.

    Requires both PORTKEY_API_KEY and ANTHROPIC_API_KEY (sk-ant-...) in .env.
    Without a valid Anthropic key, is_available=False and all calls return ok=False.
    The pipeline will still run via keyword-based triage fallback (no crash).
    """

    def __init__(self) -> None:
        self._portkey_key = _env("PORTKEY_API_KEY")
        self._anthropic_key = _env("ANTHROPIC_API_KEY")
        self._base_url = _env("PORTKEY_BASE_URL", "https://portkeygateway.perficient.com/v1")
        self._max_tokens = _env_int("MAX_TOKENS_PER_REQUEST", 4096)
        self._client: Any | None = None
        self._mode = "none"

        if not self._portkey_key or self._portkey_key in ("your_portkey_api_key_here", ""):
            logger.warning("PORTKEY_API_KEY not set — Claude AI disabled")
            return

        if not self._anthropic_key or not self._anthropic_key.startswith("sk-ant-"):
            if self._anthropic_key:
                logger.error(
                    "ANTHROPIC_API_KEY is wrong (got '%s...', must start with 'sk-ant-'). "
                    "Get your key at https://console.anthropic.com/settings/keys",
                    self._anthropic_key[:8],
                )
            else:
                logger.error(
                    "ANTHROPIC_API_KEY not set in backend/.env. "
                    "The company Portkey gateway requires it. "
                    "Get your key at https://console.anthropic.com/settings/keys"
                )
            return

        try:
            from portkey_ai import Portkey
            self._client = Portkey(
                api_key=self._portkey_key,
                base_url=self._base_url,
                provider="anthropic",
            )
            self._mode = "company_gateway"
            logger.info(
                "AI ready: %s → Anthropic (fast=%s smart=%s)",
                self._base_url, MODEL_HAIKU, MODEL_SONNET,
            )
        except Exception as exc:
            logger.warning("Portkey SDK init failed: %s", exc)

    @property
    def is_available(self) -> bool:
        return self._client is not None

    # ── Core call ─────────────────────────────────────────────

    def call_claude(
        self,
        system_prompt: str,
        user_message: str,
        *,
        model: str = MODEL_HAIKU,
        metadata: Optional[Dict[str, str]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        meta = metadata or {}
        effective_max = min(max_tokens or self._max_tokens, self._max_tokens)

        if self._client is None:
            return self._fallback(system_prompt, user_message, model, meta)

        start = time.perf_counter()
        try:
            extra_headers: Dict[str, str] = {}
            # Portkey observability metadata
            for tag_key in ("ticket_type", "agent_name", "case_id", "run_id"):
                if tag_key in meta:
                    extra_headers[f"x-portkey-metadata-{tag_key}"] = str(meta[tag_key])
            # Only pass Anthropic key when routing via company gateway
            if self._mode == "company_gateway" and self._anthropic_key:
                extra_headers["x-api-key"] = self._anthropic_key

            response = self._client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                max_tokens=effective_max,
                temperature=temperature,
                extra_headers=extra_headers,
            )

            latency_ms = int((time.perf_counter() - start) * 1000)
            usage = getattr(response, "usage", None)
            inp = getattr(usage, "prompt_tokens", 0) if usage else 0
            out = getattr(usage, "completion_tokens", 0) if usage else 0
            text = ""
            if response.choices:
                text = response.choices[0].message.content or ""

            cost = self.estimate_cost(inp, out, model)

            result = {
                "response_text": text,
                "parsed": _extract_json(text),
                "input_tokens": inp,
                "output_tokens": out,
                "total_tokens": inp + out,
                "model_used": model,
                "latency_ms": latency_ms,
                "estimated_cost": cost,
                "cached": False,
                "ok": True,
            }

            logger.info(
                "AI call  agent=%s  model=%s  tokens=%d  latency=%dms  cost=$%.5f",
                meta.get("agent_name", "?"), model, inp + out, latency_ms, cost,
            )
            return result

        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            logger.error("Portkey call failed (%dms): %s", latency_ms, exc)
            return self._fallback(system_prompt, user_message, model, meta)

    # ── Convenience shortcuts ─────────────────────────────────

    def call_triage(self, ticket_text: str, case_id: str) -> Dict[str, Any]:
        system = (
            "You are an HR Intake & Triage Agent. Classify the ticket.\n"
            "Return ONLY valid JSON with keys: category, priority, sensitivity, intent, reasoning, confidence.\n"
            "category must be one of: salary, leave, policy, access, benefits, onboarding, compliance, grievance, relocation.\n"
            "priority must be one of: low, medium, high, urgent.\n"
            "sensitivity must be one of: low, medium, high, critical.\n"
            "confidence is a float 0-1."
        )
        return self.call_claude(
            system, ticket_text,
            model=MODEL_HAIKU,
            metadata={"agent_name": "intake_triage", "case_id": case_id, "ticket_type": "triage"},
            temperature=0.2, max_tokens=512,
        )

    def call_reasoning(self, system_prompt: str, context: str, case_id: str, agent_name: str) -> Dict[str, Any]:
        return self.call_claude(
            system_prompt, context,
            model=MODEL_SONNET,
            metadata={"agent_name": agent_name, "case_id": case_id, "ticket_type": "reasoning"},
            temperature=0.4, max_tokens=2048,
        )

    def call_leave_decision(self, ticket: dict, balance: dict) -> Optional[dict]:
        system = (
            "You are an HR Leave Agent making policy-driven leave decisions.\n"
            "Company Leave Policy:\n"
            "- Full-time employees: 24 days annual leave/year (accrued 2/month), 12 days sick leave/year.\n"
            "- Requests must be submitted at least 5 working days in advance.\n"
            "- Annual leave <= 3 days with sufficient balance -> auto_approve\n"
            "- Annual leave > 3 days and <= 10 days -> manager_approval\n"
            "- Annual leave > 10 consecutive days -> hr_approval (needs HR Operations confirmation)\n"
            "- Annual leave with insufficient balance -> manager_approval\n"
            "- Sick leave <= 3 consecutive days -> auto_approve\n"
            "- Sick leave > 3 consecutive days -> manager_approval (medical certificate required)\n"
            "- Casual leave <= 2 days -> auto_approve\n"
            "- Unpaid leave -> always manager_approval\n"
            "- Parental leave: 26 weeks primary caregiver, 4 weeks secondary -> hr_approval\n"
            "Return ONLY valid JSON with keys: leave_type, requested_days, sufficient_balance, "
            "recommendation (auto_approve|manager_approval|hr_approval|deny), summary, policy_citation"
        )
        user = (
            f"Ticket: {ticket.get('title', '')} — {ticket.get('description', '')}\n"
            f"Employee: {ticket.get('owner', 'unknown')}\n"
            f"Current balances: Annual={balance.get('annual', 0)}d  "
            f"Sick={balance.get('sick', 0)}d  Casual={balance.get('casual', 0)}d"
        )
        result = self.call_claude(system, user, model=MODEL_HAIKU, max_tokens=512,
                                  metadata={"agent_name": "leave_agent", "case_id": ticket.get("id", "")})
        return result.get("parsed") if result.get("ok") else None

    def call_policy_answer(self, question: str, policies: dict) -> Optional[dict]:
        policy_ctx = "\n".join(f"[{k}]: {v}" for k, v in policies.items())
        system = (
            "You are an HR Policy Agent. Answer questions using ONLY the provided company policies.\n"
            "NEVER invent policies. If not covered, say so.\n"
            "Return ONLY valid JSON with keys: answer, policy_section, compliance_status "
            "(compliant|needs_review|non_compliant|not_found), citations (list)"
        )
        user = f"Company Policies:\n{policy_ctx}\n\nEmployee Question: {question}"
        result = self.call_claude(system, user, model=MODEL_SONNET, max_tokens=1024,
                                  metadata={"agent_name": "policy_agent"})
        return result.get("parsed") if result.get("ok") else None

    def call_chat_response(self, user_message: str, category: str, employee_id: str, context: dict) -> Dict[str, Any]:
        """Generate a natural language chat response after ticket processing."""
        system = (
            "You are HireDesk AI, a professional HR assistant. You have just processed an employee's HR request.\n"
            "Give a warm, professional, concise response (2-4 sentences max).\n"
            "If the ticket was auto-approved, confirm it clearly. If it needs approval, say who will review it.\n"
            "Always mention the ticket ID if provided. Be empathetic and helpful.\n"
            "Do NOT use bullet points or headers. Write as natural conversational text."
        )
        balance_info = ""
        if category == "leave" and context.get("balance"):
            b = context["balance"]
            balance_info = f" Current leave balance: Annual={b.get('annual', 0)}d, Sick={b.get('sick', 0)}d."
        user = (
            f"Category: {category}\n"
            f"Employee: {employee_id}\n"
            f"Request: {user_message}\n"
            f"Processing result: {context.get('status', 'ticket created')}\n"
            f"Ticket ID: {context.get('ticket_id', 'N/A')}\n"
            f"Decision: {context.get('decision', 'pending')}\n"
            f"Agent recommendation: {context.get('recommendation', '')}{balance_info}"
        )
        return self.call_claude(system, user, model=MODEL_HAIKU, max_tokens=256,
                                metadata={"agent_name": "chat_response", "ticket_type": category},
                                temperature=0.5)

    def call_hr_recommendation(self, ticket: dict, action: str, policy_note: str) -> Optional[str]:
        system = (
            "You are an HR Compliance Agent generating approval recommendations.\n"
            "Be specific, cite policies, flag risks, suggest required steps.\n"
            "Return ONLY valid JSON with keys: recommendation (APPROVE|REVIEW|ESCALATE), "
            "reasoning (2-3 sentences), required_steps (list), risk_level (low|medium|high|critical), "
            "policy_references (list)"
        )
        user = (
            f"Action type: {action.replace('_', ' ').upper()}\n"
            f"Ticket: {ticket.get('title', '')} — {ticket.get('description', '')[:200]}\n"
            f"Employee: {ticket.get('owner', 'unknown')}\n"
            f"Relevant policy: {policy_note}"
        )
        result = self.call_claude(system, user, model=MODEL_SONNET, max_tokens=768,
                                  metadata={"agent_name": "hr_compliance", "case_id": ticket.get("id", "")})
        if not result.get("ok") or not result.get("parsed"):
            return None
        parsed = result["parsed"]
        steps = parsed.get("required_steps", [])
        steps_text = " -> ".join(steps) if steps else "Standard HR review process"
        return (
            f"AI Analysis [{parsed.get('risk_level', 'medium').upper()} RISK]: "
            f"{parsed.get('reasoning', '')} "
            f"Required steps: {steps_text}. "
            f"Recommendation: {parsed.get('recommendation', 'REVIEW')}."
        )

    # ── Token-saving mode ─────────────────────────────────────

    @staticmethod
    def get_token_saving_mode() -> str:
        return _env("TOKEN_SAVING_MODE", "model_routing")

    # ── Cost estimation ───────────────────────────────────────

    @staticmethod
    def estimate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
        prices = _PRICING.get(model, _PRICING[MODEL_HAIKU])
        return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000

    # ── Fallback ──────────────────────────────────────────────

    @staticmethod
    def _fallback(system_prompt: str, user_message: str, model: str, meta: Dict[str, str]) -> Dict[str, Any]:
        logger.warning(
            "AI call FAILED — agent=%s model=%s. "
            "Check: (1) PORTKEY_API_KEY is correct, (2) model '%s' is allowed in your Portkey portal, "
            "(3) add ANTHROPIC_API_KEY=sk-ant-... for guaranteed access.",
            meta.get("agent_name", "?"), model, model,
        )
        return {
            "response_text": "",
            "parsed": None,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "model_used": "fallback",
            "latency_ms": 0,
            "estimated_cost": 0.0,
            "cached": False,
            "ok": False,
        }


# ── Singleton accessor ────────────────────────────────────────

_singleton: Optional[PortkeyClient] = None


def get_ai_client() -> PortkeyClient:
    global _singleton
    if _singleton is None:
        _singleton = PortkeyClient()
    return _singleton
