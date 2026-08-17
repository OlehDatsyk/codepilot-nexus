"""
CodePilot Nexus - FastAPI Application
=========================================
Main entry point. Exposes the REST API consumed by the vanilla JS
frontend, serves the frontend itself, and wires together the AI provider
router and the code analysis tools.

CodePilot Nexus is a code ANALYZER, not a code EXECUTOR. Uploaded or
pasted code is read as text and sent to an AI provider for analysis -
it is never executed, imported, or passed to a shell on this server.

Run locally with:
    uvicorn app:app --host 127.0.0.1 --port 8000

In production (Render):
    uvicorn app:app --host 0.0.0.0 --port $PORT
"""
from __future__ import annotations

import logging
import time

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import code_tools
from config import get_settings
from file_utils import BinaryFileError, FileTooLargeError, UnsupportedFileTypeError, process_upload
from provider_router import get_router
from schemas import (
    ChatRequest,
    CompareRequest,
    DebugRequest,
    DocumentationRequest,
    ExplainRequest,
    GenerateRequest,
    PerformanceRequest,
    RefactorRequest,
    ReviewRequest,
    SecurityRequest,
    TestsRequest,
    TranslateRequest,
)

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("codepilot.app")

app = FastAPI(
    title="CodePilot Nexus",
    description="An AI coding agent that explains, debugs, reviews, refactors, and generates code using OpenAI, Anthropic Claude, or Google Gemini.",
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if not settings.is_production else [],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    duration_ms = int((time.monotonic() - start) * 1000)
    logger.info("%s %s -> %s (%dms)", request.method, request.url.path, response.status_code, duration_ms)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Never leak internal error detail (which could include stack traces or
    # provider error text) to the client - log it server-side only.
    logger.error("Unhandled exception on %s %s: %s", request.method, request.url.path, exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})


# ===========================================================================
# System
# ===========================================================================
@app.get("/api/health")
def health():
    """Liveness/readiness check. Never requires an AI API key and never
    returns any secret material - used by Start App scripts and Render."""
    return {"status": "ok", "service": "CodePilot Nexus", "version": settings.app_version}


@app.get("/api/providers")
def list_providers():
    router = get_router()
    return {
        "providers": router.status(),
        "configured": router.configured_providers(),
        "primary": settings.primary_ai_provider,
        "fallback": settings.fallback_ai_provider,
        "secondary_fallback": settings.secondary_fallback_ai_provider,
    }


# ===========================================================================
# AI Coding Features
# ===========================================================================
def _handle(fn, *args) -> dict:
    try:
        result = fn(*args)
    except code_tools.InputTooLargeError as exc:
        raise HTTPException(400, str(exc))
    if not result["success"]:
        raise HTTPException(502, result["error"])
    return result


@app.post("/api/chat")
def api_chat(payload: ChatRequest):
    return _handle(code_tools.chat, payload.message, payload.code, payload.language, payload.provider)


@app.post("/api/explain")
def api_explain(payload: ExplainRequest):
    return _handle(code_tools.explain_code, payload.code, payload.language, payload.provider)


@app.post("/api/debug")
def api_debug(payload: DebugRequest):
    return _handle(code_tools.debug_code, payload.code, payload.language, payload.error_message, payload.traceback, payload.provider)


@app.post("/api/review")
def api_review(payload: ReviewRequest):
    return _handle(code_tools.review_code, payload.code, payload.language, payload.provider)


@app.post("/api/refactor")
def api_refactor(payload: RefactorRequest):
    return _handle(code_tools.refactor_code, payload.code, payload.language, payload.goal, payload.provider)


@app.post("/api/generate")
def api_generate(payload: GenerateRequest):
    return _handle(code_tools.generate_code, payload.prompt, payload.language, payload.provider)


@app.post("/api/tests")
def api_tests(payload: TestsRequest):
    return _handle(code_tools.generate_tests, payload.code, payload.language, payload.provider)


@app.post("/api/security")
def api_security(payload: SecurityRequest):
    return _handle(code_tools.analyze_security, payload.code, payload.language, payload.provider)


@app.post("/api/performance")
def api_performance(payload: PerformanceRequest):
    return _handle(code_tools.analyze_performance, payload.code, payload.language, payload.provider)


@app.post("/api/translate")
def api_translate(payload: TranslateRequest):
    return _handle(code_tools.translate_code, payload.code, payload.source_language, payload.target_language, payload.provider)


@app.post("/api/documentation")
def api_documentation(payload: DocumentationRequest):
    return _handle(code_tools.generate_documentation, payload.code, payload.language, payload.doc_type, payload.provider)


@app.post("/api/compare")
def api_compare(payload: CompareRequest):
    return _handle(code_tools.compare_code, payload.code_a, payload.code_b, payload.language, payload.provider)


# ===========================================================================
# File Upload (analyzer only - never executed)
# ===========================================================================
@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        uploaded = process_upload(file.filename or "upload.txt", raw, max_size_bytes=settings.max_file_size_bytes)
    except (UnsupportedFileTypeError, FileTooLargeError, BinaryFileError) as exc:
        raise HTTPException(400, str(exc))
    return {
        "filename": uploaded.filename,
        "language": uploaded.language,
        "content": uploaded.content,
        "size_bytes": uploaded.size_bytes,
    }


# ===========================================================================
# Frontend
# ===========================================================================
@app.get("/")
def page_index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})
