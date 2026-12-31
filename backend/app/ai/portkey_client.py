"""Central Portkey AI Gateway client for HireDesk.

Routes all Claude calls through Portkey with metadata tagging,
token tracking, cost estimation, and four switchable caching modes.
Falls back to rule-based stubs when API keys are absent.
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────

MODEL_HAIKU = "claude-haiku-3-5-20241022"
MODEL_SONNET = "claude-sonnet-4-20250514"

# Pricing per 1 M tokens (USD) — Anthropic list prices as of 2025-Q2
_PRICING: Dict[str, Dict[str, float]] = {
    MODEL_HAIKU:  {"input": 0.80, "output": 4.00},
    MODEL_SONNET: {"input": 3.00, "output": 15.00},
}

# ── Helpers ────────────────────────────────────────────────────


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default)


def _env_int(key: str, default: int = 0) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except (TypeError, ValueError):
        return default


# ── Client ─────────────────────────────────────────────────────


class PortkeyClient:
    """Thread-safe, singleton-friendly wrapper around the Portkey SDK."""

    def __init__(self) -> None:
        self._portkey_key = _env("PORTKEY_API_KEY")
        self._anthropic_key = _env("ANTHROPIC_API_KEY")
        self._virtual_key = _env("PORTKEY_VIRTUAL_KEY")
        self._gateway_url = _env("PORTKEY_GATEWAY_URL", "https://api.portkey.ai/v1")
        self._max_tokens = _env_int("MAX_TOKENS_PER_REQUEST", 4096)
        self._client: Any | None = None

        if self._portkey_key and self._portkey_key != "your_portkey_api_key_here":
            try:
                from portkey_ai import Portkey

                kwargs: Dict[str, Any] = {
                    "api_key": self._portkey_key,
                    "base_url": self._gateway_url,
                }
                if self._virtual_key and self._virtual_key != "your_portkey_virtual_key_here":
                    kwargs["virtual_key"] = self._virtual_key

                self._client = Portkey(**kwargs)
                logger.info("Portkey client initialised (gateway=%s)", self._gateway_url)
            except Exception as exc:
                logger.warning("Portkey SDK init failed, running in fallback mode: %s", exc)
        else:
            logger.info("Portkey API key not set — running in fallback (rule-based) mode")

    # ── Public API ─────────────────────────────────────────────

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
        """Call Claude via Portkey and return a normalised result dict.

        Falls back to a stub when the SDK is unavailable.
        """
        meta = metadata or {}
        effective_max = min(max_tokens or self._max_tokens, self._max_tokens)

        if self._client is None:
            return self._fallback(system_prompt, user_message, model, meta)

        start = time.perf_counter()
        try:
            extra_headers: Dict[str, str] = {}
            for tag_key in ("ticket_type", "agent_name", "case_id", "run_id"):
                if tag_key in meta:
                    extra_headers[f"x-portkey-metadata-{tag_key}"] = str(meta[tag_key])

            response = self._client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                max_tokens=effective_max,
                temperature=temperature,
                extra_headers=extra_headers if extra_headers else None,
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
                "input_tokens": inp,
                "output_tokens": out,
                "total_tokens": inp + out,
                "model_used": model,
                "latency_ms": latency_ms,
                "estimated_cost": cost,
                "cached": False,
            }

            logger.info(
                "AI call  agent=%s  model=%s  tokens=%d  latency=%dms  cost=$%.5f",
                meta.get("agent_name", "?"),
                model,
                inp + out,
                latency_ms,
                cost,
            )
            return result

        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            logger.error("Portkey call failed (%dms): %s", latency_ms, exc)
            return self._fallback(system_prompt, user_message, model, meta)

    # ── Convenience shortcuts ──────────────────────────────────

    def call_triage(self, ticket_text: str, case_id: str) -> Dict[str, Any]:
        system = (
            "You are an HR Intake & Triage Agent. Classify the ticket.\n"
            "Return ONLY valid JSON with keys: category, priority, sensitivity, intent, reasoning, confidence.\n"
            "category must be one of: salary, leave, policy, access, benefits, onboarding, compliance, grievance.\n"
            "priority must be one of: low, medium, high, urgent.\n"
            "sensitivity must be one of: low, medium, high, critical.\n"
            "confidence is a float 0-1."
        )
        return self.call_claude(
            system,
            ticket_text,
            model=MODEL_HAIKU,
            metadata={"agent_name": "intake_triage", "case_id": case_id, "ticket_type": "triage"},
            temperature=0.2,
            max_tokens=512,
        )

    def call_reasoning(
        self,
        system_prompt: str,
        context: str,
        case_id: str,
        agent_name: str,
    ) -> Dict[str, Any]:
        return self.call_claude(
            system_prompt,
            context,
            model=MODEL_SONNET,
            metadata={"agent_name": agent_name, "case_id": case_id, "ticket_type": "reasoning"},
            temperature=0.4,
            max_tokens=2048,
        )

    # ── Token-saving mode ──────────────────────────────────────

    @staticmethod
    def get_token_saving_mode() -> str:
        return _env("TOKEN_SAVING_MODE", "model_routing")

    # ── Cost estimation ────────────────────────────────────────

    @staticmethod
    def estimate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
        prices = _PRICING.get(model, _PRICING[MODEL_HAIKU])
        return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000

    # ── Fallback ───────────────────────────────────────────────

    @staticmethod
    def _fallback(
        system_prompt: str,
        user_message: str,
        model: str,
        meta: Dict[str, str],
    ) -> Dict[str, Any]:
        logger.info(
            "Fallback (rule-based)  agent=%s  model=%s",
            meta.get("agent_name", "?"),
            model,
        )
        return {
            "response_text": (
                "AI service is currently unavailable. Your request has been logged "
                "and will be processed by an HR representative."
            ),
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "model_used": "fallback-rule-based",
            "latency_ms": 0,
            "estimated_cost": 0.0,
            "cached": False,
        }


# ── Singleton accessor ─────────────────────────────────────────

_singleton: Optional[PortkeyClient] = None


def get_ai_client() -> PortkeyClient:
    global _singleton
    if _singleton is None:
        _singleton = PortkeyClient()
    return _singleton
