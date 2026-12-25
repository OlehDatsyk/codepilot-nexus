# CodePilot Nexus

[![CI](https://github.com/OlehDatsyk/codepilot-nexus/actions/workflows/ci.yml/badge.svg)](https://github.com/OlehDatsyk/codepilot-nexus/actions/workflows/ci.yml)

> **Live demo:** [codepilot-nexus.onrender.com](https://codepilot-nexus.onrender.com) · **Repository:** [OlehDatsyk/codepilot-nexus](https://github.com/OlehDatsyk/codepilot-nexus)
>
> Hosted on Render's free plan, so the first visit after a quiet spell can take up to a minute while the service wakes up.

CodePilot Nexus is an **AI coding agent** - a real developer tool, not a
mockup - that explains, debugs, reviews, refactors, generates, translates,
tests, and documents code using OpenAI, Anthropic Claude, or Google Gemini.

> **Portfolio project 4.** Built by Oleh Datsyk. FastAPI backend, vanilla
> JS frontend, zero database (fully stateless request/response analyzer),
> and an explicit provider-fallback system that never hides a failure.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [AI Providers](#ai-providers)
4. [Technology Stack](#technology-stack)
5. [Architecture](#architecture)
6. [Installation](#installation)
7. [Environment Variables](#environment-variables)
8. [Running Locally](#running-locally)
9. [Windows Instructions](#windows-instructions)
10. [macOS Instructions](#macos-instructions)
11. [Render Deployment](#render-deployment)
12. [API Endpoints](#api-endpoints)
13. [Security](#security)
14. [Project Structure](#project-structure)
15. [Troubleshooting](#troubleshooting)
16. [Limitations](#limitations)
17. [Future Improvements](#future-improvements)
18. [License](#license)

## Overview

Paste code, upload a source file, or describe what you want to build, and
CodePilot Nexus routes your request to a real AI provider and returns a
structured, validated response - not free-floating prose. Every feature
(explain, debug, review, refactor, generate, test, security scan,
performance scan, translate, document, compare) is backed by its own
prompt and its own Pydantic schema, so the frontend always knows exactly
what shape of answer to expect and never has to guess at parsing raw text.

CodePilot Nexus is an **analyzer, not an executor**: it reads code as
text and asks an AI model about it. It never runs, imports, or shells out
to any code a user pastes or uploads.

## Features

- **Ask AI** - free-form questions about programming, optionally with code attached.
- **Explain Code** - beginner-friendly and technical explanations, key functions/variables/classes, control flow, dependencies, potential problems.
- **Debug Code** - paste code plus an optional error message/traceback; get the likely cause, an explanation, and a corrected version.
- **Code Review** - structured feedback on correctness, readability, maintainability, architecture, code smells, duplication, complexity, error handling, security, and performance, with a 1-10 rating.
- **Refactor Code** - pick a goal (cleaner, simpler, better architecture, better naming, performance, maintainability) and get a BEFORE/AFTER comparison with an explanation.
- **Generate Code** - describe what you want in plain English and get usable, working code.
- **Generate Tests** - a test suite in the right framework for the language (pytest, Jest, Vitest, xUnit, JUnit, RSpec, PHPUnit, Google Test, and more).
- **Security Scan** - static analysis for hard-coded secrets, injection risks, unsafe deserialization, weak crypto, and more. Code is never executed.
- **Performance Analysis** - inefficient algorithms, unnecessary loops, excessive API/DB calls, memory inefficiencies.
- **Translate Code** - convert code between programming languages.
- **Documentation Generator** - docstrings/comments, a README section, or API documentation.
- **Compare Code** - differences, advantages/disadvantages, and performance/readability/maintainability/security comparison between two snippets.
- **File Upload** - upload a supported source file; it's read as text and loaded into the editor, never executed.

## AI Providers

CodePilot Nexus supports three providers behind one abstraction, and is
built so a fourth can be added later without touching the rest of the app:

| Provider | Env var | Default model |
|---|---|---|
| OpenAI | `OPENAI_API_KEY` | `gpt-4o-mini` |
| Anthropic Claude | `ANTHROPIC_API_KEY` | `claude-3-5-sonnet-20241022` |
| Google Gemini | `GEMINI_API_KEY` | `gemini-1.5-flash` |

You choose a provider per-request from the header dropdown:

- **Automatic** - tries `PRIMARY_AI_PROVIDER`, then `FALLBACK_AI_PROVIDER`,
  then `SECONDARY_FALLBACK_AI_PROVIDER` (skipping any without a key
  configured), and continues until one succeeds. The UI always shows
  which provider actually answered (e.g. *"OpenAI unavailable - switched
  to Claude."*).
- **OpenAI / Claude / Gemini** - uses only that provider. If it's not
  configured or fails, you get a clear, specific error message rather
  than a silent switch to a different model than the one you asked for.

The app works with just **one** configured provider - more providers only
add resilience.

## Technology Stack

- **Backend:** Python, FastAPI, Uvicorn, Pydantic v2 / pydantic-settings
- **AI SDKs:** `openai`, `anthropic`, `google-generativeai`
- **Frontend:** vanilla HTML/CSS/JavaScript (no framework, no build step), highlight.js from CDN for code display
- **Testing:** pytest
- **No database** - CodePilot Nexus is a stateless request/response tool; nothing is persisted server-side

## Architecture

```
Browser (vanilla HTML/CSS/JS)
        │  fetch() -> JSON
        ▼
FastAPI app (app.py)
  ├── Frontend route ("/") -> templates/index.html
  ├── REST API -> one endpoint per feature
  ├── code_tools.py -> builds each feature's prompt, validates the AI's JSON reply
  ├── provider_router.py -> resolves "auto"/"openai"/"anthropic"/"gemini" into a
  │                           provider chain, runs it, reports status honestly
  ├── ai_provider.py / openai_provider.py / anthropic_provider.py / gemini_provider.py -> typed provider abstraction + typed errors
  │ 
  ├── prompts.py -> every prompt template, centralized
  ├── schemas.py -> Pydantic request/response models for every feature
  └── file_utils.py -> safe upload handling (extension allow-list, size limit, binary detection) - uploaded code is never executed
                              
```

Every AI-facing endpoint follows the same path: build a `(system, user)`
prompt pair from `prompts.py` -> `ProviderRouter.run_json()` resolves and
tries providers -> the raw JSON is validated against a `schemas.py` model
-> a uniform envelope (`{success, result, meta}` or `{success, error}`) is
returned to the frontend. Malformed AI output is caught and turned into a
clean error, never passed through as-is.

## Installation

See the detailed, beginner-friendly [INSTRUCTION.md](INSTRUCTION.md) for a
full step-by-step walkthrough. Quick version:

```bash
git clone https://github.com/<your-username>/codepilot-nexus.git
cd codepilot-nexus
python -m venv venv
source venv/bin/activate # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env # then add at least one AI provider key
uvicorn app:app --reload
```

Or just double-click **`Start App.bat`** (Windows) or
**`Start App (Mac).command`** (macOS) - see below.

## Environment Variables

Copy `.env.example` to `.env` and add at least one key:

```env
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GEMINI_API_KEY=...

PRIMARY_AI_PROVIDER=openai
FALLBACK_AI_PROVIDER=anthropic
SECONDARY_FALLBACK_AI_PROVIDER=gemini
```

See `.env.example` for the full list (models, request limits, host/port)
with explanations. **Never commit your real `.env` file.**

## Running Locally

**Windows:** double-click `Start App.bat`. It creates/repairs the virtual
environment, installs dependencies, creates `.env` from `.env.example` if
missing, starts the server, waits for `/api/health`, and opens Chrome (or
your default browser).

**macOS:** run `chmod +x "Start App (Mac).command"` once, then double-click
it (or run it from Terminal). Same behavior as the Windows launcher.

**Manual:**
```bash
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```
Then open <http://localhost:8000>.

**Tests:** `pytest -v` runs the offline suite (API keys are blanked in
`tests/conftest.py`, so no provider is ever called). GitHub Actions runs
the same suite on every push and pull request to `main`.

## Windows Instructions

1. Install Python 3.11+ (check "Add Python to PATH" during install).
2. Extract the project folder anywhere convenient.
3. Double-click `Start App.bat`.
4. On first run, edit the newly-created `.env` file and add at least one API key, then run `Start App.bat` again.
5. Chrome opens automatically to `http://localhost:8000`.

## macOS Instructions

1. Install Python 3.11+ (`brew install python` or from python.org).
2. Extract the project folder anywhere convenient.
3. In Terminal: `chmod +x "Start App (Mac).command"` (first time only).
4. Double-click the file in Finder, or run it from Terminal.
5. Edit `.env` with your API key(s) if this is the first run, then run it again.

## Render Deployment

CodePilot Nexus deploys as a **Web Service** (not a static site) - the
FastAPI app serves both the API and the frontend from one process.

1. Push this repository to GitHub.
2. In Render, choose **New -> Blueprint** and point it at the repo - it
   reads `render.yaml` automatically (start command
   `uvicorn app:app --host 0.0.0.0 --port $PORT`, health check
   `/api/health`; port is never hardcoded).
3. In the Render dashboard's **Environment** tab, add your real
   `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` - these are
   marked `sync: false` in the blueprint so they're never committed.
4. Deploy.

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Liveness check - no API key required |
| GET | `/api/providers` | Per-provider configured/not-configured status |
| POST | `/api/chat` | Ask AI (free-form question, optional code) |
| POST | `/api/explain` | Explain code |
| POST | `/api/debug` | Debug code (with optional error/traceback) |
| POST | `/api/review` | Structured code review |
| POST | `/api/refactor` | Refactor with a chosen goal |
| POST | `/api/generate` | Generate code from a description |
| POST | `/api/tests` | Generate a test suite |
| POST | `/api/security` | Static security analysis |
| POST | `/api/performance` | Performance analysis |
| POST | `/api/translate` | Translate code between languages |
| POST | `/api/documentation` | Generate docstrings / README / API docs |
| POST | `/api/compare` | Compare two code snippets |
| POST | `/api/upload` | Upload and safely read a source file (never executed) |

## Security

- API keys are read only from environment variables - never hardcoded,
  never logged, never sent to the frontend.
- `.env` is git-ignored; `.env.example` contains placeholders only.
- `GET /api/health` and `GET /api/providers` report configuration status
  (`configured: true/false` + model name) and **never** key values.
- Uploaded files are validated against an extension allow-list and a size
  limit (`MAX_FILE_SIZE_MB`) before being decoded as text - binary content
  is rejected, not silently mangled.
- **Uploaded and pasted code is never executed, imported, or passed to a
  shell.** CodePilot Nexus reads code as text and sends it to an AI
  provider for analysis - it is an analyzer, not a remote code execution
  environment.
- A global exception handler returns a generic 500 message and never
  leaks internal stack traces or provider error bodies to the client.
- Structured request logging records method/path/status/duration only -
  never request bodies, code content, or secrets.

## Project Structure

```
codepilot-nexus/
├── app.py # FastAPI app & routes
├── config.py # Environment-driven settings
├── ai_provider.py # Provider abstraction + typed errors
├── openai_provider.py
├── anthropic_provider.py
├── gemini_provider.py
├── provider_router.py # Fallback / explicit-selection logic
├── prompts.py # Every prompt template
├── schemas.py # Pydantic request/response models
├── code_tools.py # One function per feature
├── file_utils.py # Safe upload handling
├── templates/index.html
├── static/css/styles.css
├── static/js/{api,helpers,features,app}.js
├── tests/ # pytest suite
├── requirements.txt
├── .env.example
├── render.yaml
├── Start App.bat
├── Start App (Mac).command
├── README.md / INSTRUCTION.md / PROJECT_REVIEW.md / LICENSE
```

## Troubleshooting

| Problem | Likely fix |
|---|---|
| `Start App.bat` says `app.py was not found` | Fully extract the ZIP first, then run the script from inside the extracted folder. |
| Python not found | Install Python 3.11+ and check "Add Python to PATH" (Windows). |
| "No AI provider is configured" | Add at least one of `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `GEMINI_API_KEY` to `.env` and restart. |
| "OpenAI is not configured. Add its API key... or select Automatic." | You explicitly selected a provider that has no key. Either add its key or switch the header dropdown to Automatic. |
| Port 8000 already in use | Change `PORT` in `.env`, or stop whatever else is using port 8000. |
| File upload rejected | Only a specific set of source-code extensions is allowed, and files over `MAX_FILE_SIZE_MB` are rejected - see `.env.example`. |
| Render deploy fails health check | Confirm the start command uses `$PORT`, not a hardcoded port. |

## Limitations

- No database - nothing is saved between requests; each analysis is
  independent (by design, per the project spec - see PROJECT_REVIEW.md).
- AI responses can occasionally be wrong or incomplete, especially for
  very large files - always review AI-suggested fixes before applying them.
- The security and performance scans are AI-based static analysis, not a
  substitute for a dedicated SAST tool or profiler.

## Future Improvements

- Optional session-based history so a user can revisit past analyses.
- Additional providers (Mistral, Groq, DeepSeek, OpenRouter) via the
  existing `AIProvider` abstraction.
- A real Monaco-based editor with inline diagnostics, if project size
  budget allows.
- Streaming responses for long AI replies.

## License

MIT - see [LICENSE](LICENSE).
