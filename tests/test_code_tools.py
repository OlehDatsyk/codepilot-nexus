"""
Tests for code_tools.py - the layer that turns a provider's raw JSON into
a validated, structured result. Uses a fake router (no real network calls)
so these tests run instantly and deterministically.
"""
from __future__ import annotations

import pytest

import code_tools
from provider_router import AIResult, AttemptLog


class FakeRouter:
    """Stands in for provider_router.get_router() during tests."""

    def __init__(self, ai_result: AIResult):
        self._ai_result = ai_result
        self.calls = []

    def run_json(self, provider, system, user, **kwargs):
        self.calls.append((provider, system, user))
        return self._ai_result


def _success(data: dict, provider="openai") -> AIResult:
    return AIResult(
        success=True, provider=provider, model="fake-model", data=data,
        status_message=f"Using {provider}.", attempts=[AttemptLog(provider, "success")],
    )


def _failure(error="All configured AI providers are currently unavailable. Please try again shortly.") -> AIResult:
    return AIResult(success=False, error=error, status_message=error, attempts=[])


def test_explain_code_returns_validated_result(monkeypatch):
    fake = FakeRouter(_success({
        "summary": "A simple adder function.",
        "beginner_explanation": "It adds two numbers.",
        "technical_explanation": "Pure function, O(1).",
        "key_functions": ["add"],
        "key_variables": ["a", "b"],
        "classes": [],
        "control_flow": "Linear, no branching.",
        "dependencies": [],
        "potential_problems": [],
    }))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    result = code_tools.explain_code("def add(a, b): return a + b", "python", "auto")
    assert result["success"] is True
    assert result["result"]["summary"] == "A simple adder function."
    assert result["meta"]["provider"] == "openai"
    assert result["meta"]["provider_label"] == "OpenAI"


def test_debug_code_returns_error_envelope_on_provider_failure(monkeypatch):
    fake = FakeRouter(_failure("No AI provider is configured. Add an API key in .env."))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    result = code_tools.debug_code("x = 1 / 0", "python", "ZeroDivisionError", "", "auto")
    assert result["success"] is False
    assert "No AI provider" in result["error"]


def test_refactor_code_includes_original_before_code(monkeypatch):
    fake = FakeRouter(_success({
        "after_code": "def add(a: int, b: int) -> int:\n    return a + b\n",
        "explanation": "Added type hints.",
        "improvements": ["Added type hints for clarity."],
    }))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    original = "def add(a, b): return a + b"
    result = code_tools.refactor_code(original, "python", "cleaner code", "auto")
    assert result["success"] is True
    assert result["result"]["before_code"] == original
    assert "int" in result["result"]["after_code"]
    assert "type hints" in result["result"]["explanation"]


def test_security_analysis_validates_issue_list(monkeypatch):
    fake = FakeRouter(_success({
        "overall_risk": "high",
        "summary": "Hard-coded credentials found.",
        "issues": [{
            "title": "Hard-coded API key",
            "severity": "high",
            "description": "An API key is embedded directly in the source.",
            "location": "line 3",
            "recommendation": "Move it to an environment variable.",
        }],
    }))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    result = code_tools.analyze_security("API_KEY = 'sk-12345'", "python", "auto")
    assert result["success"] is True
    assert result["result"]["overall_risk"] == "high"
    assert len(result["result"]["issues"]) == 1
    assert result["result"]["issues"][0]["severity"] == "high"


def test_malformed_ai_response_returns_friendly_error(monkeypatch):
    # "rating" out of the allowed 1-10 range should fail schema validation
    # and come back as a clean error, not an unhandled exception.
    fake = FakeRouter(_success({"rating": 99}))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    result = code_tools.review_code("def f(): pass", "python", "auto")
    assert result["success"] is False
    assert "could not be understood" in result["error"]


def test_code_length_validation_raises_before_calling_ai(monkeypatch):
    fake = FakeRouter(_success({}))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    huge_code = "x = 1\n" * 20000
    with pytest.raises(code_tools.InputTooLargeError):
        code_tools.explain_code(huge_code, "python", "auto")
    assert fake.calls == []  # never reached the AI call


def test_compare_code_validates_both_snippets_length(monkeypatch):
    fake = FakeRouter(_success({}))
    monkeypatch.setattr(code_tools, "get_router", lambda: fake)

    huge_code = "x = 1\n" * 20000
    with pytest.raises(code_tools.InputTooLargeError):
        code_tools.compare_code("short", huge_code, "python", "auto")
