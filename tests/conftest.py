"""
Pytest fixtures shared across the CodePilot Nexus test suite. Ensures
tests run with a predictable, key-free environment regardless of what a
developer's local .env contains.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Make sure tests never accidentally pick up real keys from a local .env
# file and make real network calls. Environment variables take priority
# over a .env file in pydantic-settings, so setting these to an empty
# string here reliably blanks out any real key a developer has configured
# locally, regardless of what's in .env.
for _key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
    os.environ[_key] = ""

import pytest


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from app import app

    with TestClient(app) as c:
        yield c
