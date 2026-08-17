"""
CodePilot Nexus - Pydantic Schemas
======================================
Request bodies for the REST API, and structured-output models the AI's
JSON responses are validated against before being returned to the
frontend. Keeping every AI-facing shape defined here (rather than passing
raw dicts around) means a malformed model response is caught immediately
instead of surfacing as a confusing frontend bug.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

ProviderChoice = Literal["auto", "openai", "anthropic", "gemini"]

SUPPORTED_LANGUAGES = [
    "python", "javascript", "typescript", "java", "csharp", "cpp", "c",
    "go", "rust", "php", "ruby", "sql", "html", "css", "json", "yaml",
    "markdown", "bash", "other",
]

# Maps an uploaded file's extension to the language sent to the AI.
EXTENSION_LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".go": "go",
    ".rs": "rust",
    ".php": "php",
    ".rb": "ruby",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".sql": "sql",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".md": "markdown",
    ".sh": "bash",
}

ALLOWED_UPLOAD_EXTENSIONS = set(EXTENSION_LANGUAGE_MAP.keys())


# ===========================================================================
# Shared response envelope
# ===========================================================================
class AIMeta(BaseModel):
    """Attached to every AI-backed API response so the frontend can show
    which provider actually answered, without ever exposing key material."""
    provider: Optional[str] = None
    provider_label: Optional[str] = None
    model: Optional[str] = None
    fallback_used: bool = False
    status_message: str = ""
    duration_ms: int = 0


# ===========================================================================
# Request bodies
# ===========================================================================
class BaseCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, description="Source code to analyze")
    language: str = "python"
    provider: ProviderChoice = "auto"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    code: str = ""
    language: str = "python"
    provider: ProviderChoice = "auto"


class ExplainRequest(BaseCodeRequest):
    pass


class DebugRequest(BaseCodeRequest):
    error_message: str = ""
    traceback: str = ""


class ReviewRequest(BaseCodeRequest):
    pass


class RefactorRequest(BaseCodeRequest):
    goal: str = "cleaner and more maintainable code"


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    language: str = "python"
    provider: ProviderChoice = "auto"


class TestsRequest(BaseCodeRequest):
    pass


class SecurityRequest(BaseCodeRequest):
    pass


class PerformanceRequest(BaseCodeRequest):
    pass


class TranslateRequest(BaseModel):
    code: str = Field(..., min_length=1)
    source_language: str = "python"
    target_language: str = "javascript"
    provider: ProviderChoice = "auto"


class DocumentationRequest(BaseCodeRequest):
    doc_type: Literal["docstrings", "readme", "api"] = "docstrings"


class CompareRequest(BaseModel):
    code_a: str = Field(..., min_length=1)
    code_b: str = Field(..., min_length=1)
    language: str = "python"
    provider: ProviderChoice = "auto"


# ===========================================================================
# Structured AI outputs
# ===========================================================================
class ExplainResult(BaseModel):
    summary: str = ""
    beginner_explanation: str = ""
    technical_explanation: str = ""
    key_functions: list[str] = Field(default_factory=list)
    key_variables: list[str] = Field(default_factory=list)
    classes: list[str] = Field(default_factory=list)
    control_flow: str = ""
    dependencies: list[str] = Field(default_factory=list)
    potential_problems: list[str] = Field(default_factory=list)


class DebugResult(BaseModel):
    likely_cause: str = ""
    explanation: str = ""
    corrected_code: str = ""
    fix_explanation: str = ""
    additional_notes: str = ""


class ReviewResult(BaseModel):
    overall_summary: str = ""
    rating: int = Field(default=5, ge=1, le=10)
    correctness: str = ""
    readability: str = ""
    maintainability: str = ""
    architecture: str = ""
    code_smells: list[str] = Field(default_factory=list)
    duplicated_code: list[str] = Field(default_factory=list)
    unnecessary_complexity: list[str] = Field(default_factory=list)
    error_handling: str = ""
    security_notes: str = ""
    performance_notes: str = ""


class RefactorResult(BaseModel):
    after_code: str = ""
    explanation: str = ""
    improvements: list[str] = Field(default_factory=list)


class GenerateResult(BaseModel):
    code: str = ""
    explanation: str = ""


class TestsResult(BaseModel):
    framework: str = ""
    test_code: str = ""
    explanation: str = ""


class SecurityIssue(BaseModel):
    title: str = ""
    severity: Literal["critical", "high", "medium", "low", "info"] = "medium"
    description: str = ""
    location: str = ""
    recommendation: str = ""


class SecurityResult(BaseModel):
    overall_risk: Literal["critical", "high", "medium", "low", "none"] = "low"
    summary: str = ""
    issues: list[SecurityIssue] = Field(default_factory=list)


class PerformanceIssue(BaseModel):
    title: str = ""
    impact: Literal["high", "medium", "low"] = "medium"
    description: str = ""
    location: str = ""
    suggestion: str = ""


class PerformanceResult(BaseModel):
    summary: str = ""
    issues: list[PerformanceIssue] = Field(default_factory=list)


class TranslateResult(BaseModel):
    translated_code: str = ""
    notes: str = ""


class DocumentationResult(BaseModel):
    documented_code: str = ""
    readme_section: str = ""
    summary: str = ""


class CompareResult(BaseModel):
    differences: list[str] = Field(default_factory=list)
    advantages_a: list[str] = Field(default_factory=list)
    advantages_b: list[str] = Field(default_factory=list)
    performance_comparison: str = ""
    readability_comparison: str = ""
    maintainability_comparison: str = ""
    security_comparison: str = ""
    recommendation: str = ""


class ChatResult(BaseModel):
    reply: str = ""
