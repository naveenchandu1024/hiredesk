"""Tests for Portkey AI client — cost estimation, token saving, fallback."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ai.portkey_client import PortkeyClient, MODEL_HAIKU, MODEL_SONNET


class TestCostEstimation:
    def test_haiku_cost(self):
        cost = PortkeyClient.estimate_cost(1000, 500, MODEL_HAIKU)
        expected = (1000 * 0.80 + 500 * 4.00) / 1_000_000
        assert abs(cost - expected) < 0.000001

    def test_sonnet_cost(self):
        cost = PortkeyClient.estimate_cost(1000, 500, MODEL_SONNET)
        expected = (1000 * 3.00 + 500 * 15.00) / 1_000_000
        assert abs(cost - expected) < 0.000001

    def test_zero_tokens_zero_cost(self):
        cost = PortkeyClient.estimate_cost(0, 0, MODEL_HAIKU)
        assert cost == 0.0

    def test_unknown_model_uses_haiku_pricing(self):
        cost = PortkeyClient.estimate_cost(1000, 500, "unknown-model")
        haiku_cost = PortkeyClient.estimate_cost(1000, 500, MODEL_HAIKU)
        assert cost == haiku_cost


class TestTokenSavingMode:
    def test_default_mode(self):
        mode = PortkeyClient.get_token_saving_mode()
        assert mode in ("exact_cache", "prompt_cache", "model_routing", "compression")


class TestFallback:
    def test_fallback_response(self):
        result = PortkeyClient._fallback("system", "user message", MODEL_HAIKU, {"agent_name": "test"})
        assert "response_text" in result
        assert result["model_used"] == "fallback-rule-based"
        assert result["total_tokens"] == 0
        assert result["estimated_cost"] == 0.0

    def test_fallback_message_mentions_unavailable(self):
        result = PortkeyClient._fallback("sys", "msg", MODEL_HAIKU, {})
        assert "unavailable" in result["response_text"].lower()


class TestClientInit:
    def test_client_without_key_uses_fallback(self):
        old = os.environ.get("PORTKEY_API_KEY")
        os.environ.pop("PORTKEY_API_KEY", None)
        client = PortkeyClient()
        result = client.call_claude("system", "test message")
        assert result["model_used"] == "fallback-rule-based"
        if old:
            os.environ["PORTKEY_API_KEY"] = old
