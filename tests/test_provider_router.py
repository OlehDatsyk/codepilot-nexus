"""
Tests for the provider fallback / explicit-selection logic. Uses fake
providers (no real network calls) to deterministically exercise both
"Automatic" mode and explicit single-provider selection.
"""
from __future__ import annotations

from ai_provider import AIProvider, ProviderRateLimitError, ProviderResponse
from config import Settings
from provider_router import ProviderRouter


class FakeProvider(AIProvider):
    """A test double that either succeeds or raises a retryable error."""

    def __init__(self, name: str, should_fail: bool = False):
        super().__init__(api_key="fake-key", model="fake-model")
        self.name = name
        self.should_fail = should_fail
        self.call_count = 0

    def _call(self, system_prompt, user_prompt, *, temperature, max_tokens):
        self.call_count += 1
        if self.should_fail:
            raise ProviderRateLimitError(self.name)
        return ProviderResponse(text='{"result": "ok"}', provider=self.name, model=self.model)


def _make_router(openai_fails=True, anthropic_fails=False, gemini_fails=False, max_retries=2):
    router = ProviderRouter(settings=Settings(max_retries=max_retries))
    router.providers = {
        "openai": FakeProvider("openai", should_fail=openai_fails),
        "anthropic": FakeProvider("anthropic", should_fail=anthropic_fails),
        "gemini": FakeProvider("gemini", should_fail=gemini_fails),
    }
    return router


def _unconfigure(provider):
    provider.api_key = None


# --- Automatic mode --------------------------------------------------------
def test_auto_mode_falls_back_to_next_provider_on_failure():
    router = _make_router(openai_fails=True, anthropic_fails=False)
    result = router.run_json("auto", "system", "user")
    assert result.success is True
    assert result.provider == "anthropic"
    assert result.fallback_used is True
    assert "OpenAI unavailable" in result.status_message
    assert "Claude" in result.status_message


def test_auto_mode_uses_primary_when_it_succeeds():
    router = _make_router(openai_fails=False)
    result = router.run_json("auto", "system", "user")
    assert result.success is True
    assert result.provider == "openai"
    assert result.fallback_used is False
    assert result.status_message == "Using OpenAI."


def test_auto_mode_skips_unconfigured_providers():
    router = _make_router(openai_fails=False, anthropic_fails=False)
    _unconfigure(router.providers["openai"])
    result = router.run_json("auto", "system", "user")
    assert result.success is True
    assert result.provider == "anthropic"
    assert result.fallback_used is True


def test_auto_mode_no_providers_configured():
    router = _make_router()
    for p in router.providers.values():
        _unconfigure(p)
    result = router.run_json("auto", "system", "user")
    assert result.success is False
    assert "No AI provider is configured" in result.error


def test_auto_mode_all_providers_fail():
    router = _make_router(openai_fails=True, anthropic_fails=True, gemini_fails=True)
    result = router.run_json("auto", "system", "user")
    assert result.success is False
    assert "currently unavailable" in result.error


# --- Explicit provider selection -------------------------------------------
def test_explicit_provider_succeeds_without_trying_others():
    router = _make_router(openai_fails=False)
    result = router.run_json("anthropic", "system", "user")
    assert result.success is True
    assert result.provider == "anthropic"
    assert result.fallback_used is False
    # The unrelated openai/gemini providers must never have been called.
    assert router.providers["openai"].call_count == 0
    assert router.providers["gemini"].call_count == 0


def test_explicit_provider_not_configured_gives_clear_message():
    router = _make_router()
    _unconfigure(router.providers["gemini"])
    result = router.run_json("gemini", "system", "user")
    assert result.success is False
    assert "Gemini is not configured" in result.error
    assert "Automatic" in result.error


def test_explicit_provider_failure_does_not_fall_back():
    router = _make_router(openai_fails=True, anthropic_fails=False, max_retries=1)
    result = router.run_json("openai", "system", "user")
    assert result.success is False
    assert "OpenAI request failed" in result.error
    # anthropic must never have been tried - the user asked for OpenAI specifically.
    assert router.providers["anthropic"].call_count == 0


# --- Retry behavior ----------------------------------------------------------
def test_retryable_error_is_retried_before_falling_back():
    router = _make_router(openai_fails=True, anthropic_fails=False, max_retries=3)
    router.run_json("auto", "system", "user")
    assert router.providers["openai"].call_count == 3  # retried up to max_retries
