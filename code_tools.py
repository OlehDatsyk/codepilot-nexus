"""
CodePilot Nexus - Code Analysis Tools
==========================================
One function per feature (explain, debug, review, refactor, generate,
tests, security, performance, translate, documentation, compare, chat).
Each function builds the right prompt, calls the provider router, and
validates the AI's JSON response against the matching schema in
schemas.py before returning it - malformed AI output never reaches the
frontend as-is.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import prompts
from config import get_settings
from provider_router import PROVIDER_LABELS, get_router
from schemas import (
    ChatResult,
    CompareResult,
    DebugResult,
    DocumentationResult,
    ExplainResult,
    GenerateResult,
    PerformanceResult,
    RefactorResult,
    ReviewResult,
    SecurityResult,
    TestsResult,
    TranslateResult,
)

logger = logging.getLogger("codepilot.code_tools")


class InputTooLargeError(Exception):
    pass


def _check_length(code: str) -> None:
    settings = get_settings()
    if len(code) > settings.max_code_length:
        raise InputTooLargeError(
            f"Code is too long ({len(code):,} characters). "
            f"The maximum is {settings.max_code_length:,} characters - try analyzing a smaller section."
        )


def _envelope(result_model: Any, ai_result) -> dict[str, Any]:
    return {
        "success": True,
        "result": result_model.model_dump(),
        "meta": {
            "provider": ai_result.provider,
            "provider_label": PROVIDER_LABELS.get(ai_result.provider, ai_result.provider),
            "model": ai_result.model,
            "fallback_used": ai_result.fallback_used,
            "status_message": ai_result.status_message,
            "duration_ms": ai_result.duration_ms,
        },
    }


def _error(message: str) -> dict[str, Any]:
    return {"success": False, "result": None, "meta": None, "error": message}


def _run(provider_choice: str, system: str, user: str, result_cls, *, max_tokens: int = 2000) -> dict[str, Any]:
    router = get_router()
    ai_result = router.run_json(provider_choice, system, user, max_tokens=max_tokens)
    if not ai_result.success:
        return _error(ai_result.error or "The AI request failed.")
    try:
        parsed = result_cls(**ai_result.data)
    except Exception as exc:
        logger.error("Failed to validate AI response against %s: %s", result_cls.__name__, exc)
        return _error("The AI returned a response that could not be understood. Please try again.")
    return _envelope(parsed, ai_result)


# ---------------------------------------------------------------------------
# A. Explain
# ---------------------------------------------------------------------------
def explain_code(code: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.explain_prompt(code, language)
    return _run(provider, system, user, ExplainResult, max_tokens=2200)


# ---------------------------------------------------------------------------
# B. Debug
# ---------------------------------------------------------------------------
def debug_code(code: str, language: str, error_message: str, traceback_text: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.debug_prompt(code, language, error_message, traceback_text)
    return _run(provider, system, user, DebugResult, max_tokens=2500)


# ---------------------------------------------------------------------------
# C. Review
# ---------------------------------------------------------------------------
def review_code(code: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.review_prompt(code, language)
    return _run(provider, system, user, ReviewResult, max_tokens=2200)


# ---------------------------------------------------------------------------
# D. Refactor
# ---------------------------------------------------------------------------
def refactor_code(code: str, language: str, goal: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.refactor_prompt(code, language, goal)
    result = _run(provider, system, user, RefactorResult, max_tokens=2800)
    if result["success"]:
        # Include the original code alongside the AI's "after" version so
        # the frontend can render a clean BEFORE/AFTER comparison without
        # having to remember what the user submitted.
        result["result"]["before_code"] = code
    return result


# ---------------------------------------------------------------------------
# E. Generate
# ---------------------------------------------------------------------------
def generate_code(description: str, language: str, provider: str) -> dict[str, Any]:
    if len(description) > 4000:
        raise InputTooLargeError("Description is too long - please keep it under 4,000 characters.")
    system, user = prompts.generate_prompt(description, language)
    return _run(provider, system, user, GenerateResult, max_tokens=2500)


# ---------------------------------------------------------------------------
# F. Generate Tests
# ---------------------------------------------------------------------------
def generate_tests(code: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.tests_prompt(code, language)
    return _run(provider, system, user, TestsResult, max_tokens=2800)


# ---------------------------------------------------------------------------
# G. Security
# ---------------------------------------------------------------------------
def analyze_security(code: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.security_prompt(code, language)
    return _run(provider, system, user, SecurityResult, max_tokens=2500)


# ---------------------------------------------------------------------------
# H. Performance
# ---------------------------------------------------------------------------
def analyze_performance(code: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.performance_prompt(code, language)
    return _run(provider, system, user, PerformanceResult, max_tokens=2200)


# ---------------------------------------------------------------------------
# I. Translate
# ---------------------------------------------------------------------------
def translate_code(code: str, source_language: str, target_language: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.translate_prompt(code, source_language, target_language)
    return _run(provider, system, user, TranslateResult, max_tokens=2800)


# ---------------------------------------------------------------------------
# J. Documentation
# ---------------------------------------------------------------------------
def generate_documentation(code: str, language: str, doc_type: str, provider: str) -> dict[str, Any]:
    _check_length(code)
    system, user = prompts.documentation_prompt(code, language, doc_type)
    return _run(provider, system, user, DocumentationResult, max_tokens=2800)


# ---------------------------------------------------------------------------
# K. Compare
# ---------------------------------------------------------------------------
def compare_code(code_a: str, code_b: str, language: str, provider: str) -> dict[str, Any]:
    _check_length(code_a)
    _check_length(code_b)
    system, user = prompts.compare_prompt(code_a, code_b, language)
    return _run(provider, system, user, CompareResult, max_tokens=2500)


# ---------------------------------------------------------------------------
# Chat / Ask AI
# ---------------------------------------------------------------------------
def chat(message: str, code: str, language: str, provider: str) -> dict[str, Any]:
    if code:
        _check_length(code)
    if len(message) > 4000:
        raise InputTooLargeError("Message is too long - please keep it under 4,000 characters.")
    system, user = prompts.chat_prompt(message, code, language)
    return _run(provider, system, user, ChatResult, max_tokens=2000)
