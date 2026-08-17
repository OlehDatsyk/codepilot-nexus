"""
CodePilot Nexus - Provider Router
=====================================
Central place that:
  1. Instantiates the three built-in providers (OpenAI, Anthropic, Gemini).
  2. Resolves the user's provider choice ("auto", "openai", "anthropic",
     "gemini") into an ordered list of providers to try.
  3. In "auto" mode, transparently falls back to the next configured
     provider if the preferred one is missing or fails with a retryable
     error. In an explicit single-provider mode, only that provider is
     tried - the app never silently answers with a different provider
     than the one the user asked for.
  4. Never hides failures - every attempt is recorded and a plain-language
     status message ("Using OpenAI" / "OpenAI unavailable - switched to
     Claude") is always returned to the caller.

Adding a new provider later (Mistral, Groq, DeepSeek, OpenRouter, ...) only
requires implementing AIProvider and registering it in `_build_providers`.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from ai_provider import AIProvider, ProviderError
from anthropic_provider import AnthropicProvider
from config import Settings, get_settings
from gemini_provider import GeminiProvider
from openai_provider import OpenAIProvider

logger = logging.getLogger("codepilot.provider_router")

PROVIDER_LABELS = {"openai": "OpenAI", "anthropic": "Claude", "gemini": "Gemini"}

VALID_CHOICES = ("auto", "openai", "anthropic", "gemini")


@dataclass
class AttemptLog:
    provider: str
    outcome: str  # "success" | "skipped_not_configured" | "failed"
    detail: str = ""


@dataclass
class AIResult:
    success: bool
    provider: Optional[str] = None
    model: Optional[str] = None
    data: Optional[dict] = None
    raw_text: str = ""
    fallback_used: bool = False
    error: Optional[str] = None
    status_message: str = ""
    attempts: list[AttemptLog] = field(default_factory=list)
    duration_ms: int = 0


class ProviderRouter:
    """Owns provider instances and executes calls with fallback + logging."""

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.providers: dict[str, AIProvider] = self._build_providers()

    def _build_providers(self) -> dict[str, AIProvider]:
        s = self.settings
        return {
            "openai": OpenAIProvider(s.openai_api_key, s.openai_model),
            "anthropic": AnthropicProvider(s.anthropic_api_key, s.anthropic_model),
            "gemini": GeminiProvider(s.gemini_api_key, s.gemini_model),
        }

    # ------------------------------------------------------------------
    def configured_providers(self) -> list[str]:
        return [name for name, p in self.providers.items() if p.is_configured()]

    def status(self) -> dict[str, dict[str, Any]]:
        """Per-provider status for the UI: available / not_configured."""
        result = {}
        for name, provider in self.providers.items():
            result[name] = {
                "label": PROVIDER_LABELS[name],
                "configured": provider.is_configured(),
                "model": provider.model,
            }
        return result

    def _default_chain(self) -> list[str]:
        chain = [
            self.settings.primary_ai_provider,
            self.settings.fallback_ai_provider,
            self.settings.secondary_fallback_ai_provider,
        ]
        seen: set[str] = set()
        ordered = []
        for name in chain:
            if name in self.providers and name not in seen:
                ordered.append(name)
                seen.add(name)
        # Include any remaining known providers not mentioned in the chain,
        # so "auto" mode can still use them if configured.
        for name in self.providers:
            if name not in seen:
                ordered.append(name)
                seen.add(name)
        return ordered

    def resolve_chain(self, requested: str) -> list[str]:
        """Build the ordered list of providers to try for a given choice."""
        requested = (requested or "auto").lower()
        if requested == "auto":
            return self._default_chain()
        if requested in self.providers:
            return [requested]
        # Unknown provider name - fall back to automatic behavior rather
        # than silently failing on a typo.
        return self._default_chain()

    # ------------------------------------------------------------------
    def run_json(
        self,
        requested_provider: str,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 2000,
    ) -> AIResult:
        """
        Try each provider in the resolved chain until one succeeds. In
        "auto" mode this walks the full fallback chain; for an explicit
        provider choice, only that provider is tried and a failure is
        reported clearly rather than silently substituting another model.
        """
        auto_mode = (requested_provider or "auto").lower() == "auto"
        chain = self.resolve_chain(requested_provider)
        attempts: list[AttemptLog] = []
        start = time.monotonic()

        if not chain:
            return AIResult(
                success=False,
                error="No AI provider is configured. Add an API key in .env.",
                status_message="No AI provider configured.",
                attempts=attempts,
            )

        max_attempts_per_provider = max(1, self.settings.max_retries)

        for index, provider_name in enumerate(chain):
            provider = self.providers[provider_name]
            label = PROVIDER_LABELS[provider_name]

            if not provider.is_configured():
                attempts.append(AttemptLog(provider_name, "skipped_not_configured", f"{label} has no API key configured"))
                continue

            last_exc: Optional[ProviderError] = None
            for attempt in range(max_attempts_per_provider):
                try:
                    data, response = provider.complete_json(
                        system_prompt, user_prompt, temperature=temperature, max_tokens=max_tokens
                    )
                    # Any prior attempt recorded before this success - whether
                    # skipped (no key) or failed (an actual error) - means the
                    # user's preferred/first-in-chain provider was unavailable
                    # and we switched. Both count as a fallback from the
                    # user's point of view.
                    fallback_used = len(attempts) > 0
                    attempts.append(AttemptLog(provider_name, "success"))
                    duration_ms = int((time.monotonic() - start) * 1000)
                    if fallback_used:
                        first_unavailable = attempts[0].provider
                        status_message = f"{PROVIDER_LABELS.get(first_unavailable, first_unavailable)} unavailable - switched to {label}."
                    else:
                        status_message = f"Using {label}."
                    return AIResult(
                        success=True,
                        provider=provider_name,
                        model=response.model,
                        data=data,
                        raw_text=response.text,
                        fallback_used=fallback_used,
                        status_message=status_message,
                        attempts=attempts,
                        duration_ms=duration_ms,
                    )
                except ProviderError as exc:
                    last_exc = exc
                    if not exc.retryable or attempt == max_attempts_per_provider - 1:
                        break
                    logger.warning("Provider '%s' failed (%s), retrying (%d/%d)...", provider_name, exc.error_type, attempt + 1, max_attempts_per_provider)
                    continue

            if last_exc is not None:
                attempts.append(AttemptLog(provider_name, "failed", str(last_exc)))
                logger.warning(
                    "Provider '%s' failed (%s). %s",
                    provider_name, last_exc.error_type,
                    "Trying next provider." if index < len(chain) - 1 else "No providers left.",
                )

        duration_ms = int((time.monotonic() - start) * 1000)
        if not auto_mode:
            requested_label = PROVIDER_LABELS.get(requested_provider, requested_provider)
            failure = next((a for a in attempts if a.provider == requested_provider), None)
            if failure and failure.outcome == "skipped_not_configured":
                error = f"{requested_label} is not configured. Add its API key in .env, or select Automatic."
            else:
                error = f"{requested_label} request failed: {failure.detail if failure else 'unknown error'}. Try Automatic or another provider."
            return AIResult(success=False, error=error, status_message=error, attempts=attempts, duration_ms=duration_ms)

        all_skipped = all(a.outcome == "skipped_not_configured" for a in attempts)
        if all_skipped:
            error = "No AI provider is configured. Add at least one API key (OpenAI, Anthropic, or Gemini) in .env."
        else:
            error = "All configured AI providers are currently unavailable. Please try again shortly."
        return AIResult(success=False, error=error, status_message=error, attempts=attempts, fallback_used=len(attempts) > 0, duration_ms=duration_ms)


_router_singleton: Optional[ProviderRouter] = None


def get_router() -> ProviderRouter:
    global _router_singleton
    if _router_singleton is None:
        _router_singleton = ProviderRouter()
    return _router_singleton


def reset_router() -> None:
    """Used by tests to force re-reading settings/providers."""
    global _router_singleton
    _router_singleton = None
