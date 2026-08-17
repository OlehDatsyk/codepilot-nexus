# CodePilot Nexus - Complete Setup Guide (Beginner Friendly)

This guide assumes no prior experience. Follow it top to bottom the first time.

## 1. What This Project Is

CodePilot Nexus is an AI coding agent: a website you run on your own
computer (or deploy to Render) where you paste or upload code and get
real AI-powered help - explanations, debugging, code review, refactoring,
generated code, generated tests, security/performance analysis,
translation between languages, documentation, and code comparison. It
talks to OpenAI, Anthropic Claude, or Google Gemini and automatically
falls back to another provider if one is unavailable. It never runs your
code - it only reads it and asks an AI model about it.

## 2. Requirements

- A computer running Windows 10/11 or macOS.
- An internet connection.
- At least one API key from OpenAI, Anthropic, or Google (you can get a free one to start - see steps 7-9).
- About 15 minutes for first-time setup.

## 3. Installing Python

CodePilot Nexus requires **Python 3.11 or newer**.

- **Windows**: Go to https://www.python.org/downloads/ and download the latest Python 3 installer. Run it, and on the very first screen **check the box "Add python.exe to PATH"** before clicking Install. This step is easy to miss and causes most setup problems.
- **macOS**: macOS often ships an old Python 2. Install Python 3 via https://www.python.org/downloads/ (download the macOS installer) or, if you use Homebrew, run `brew install python3` in Terminal.

To verify, open a terminal (Command Prompt/PowerShell on Windows, Terminal on Mac) and run:
```
python --version
```
or on Mac:
```
python3 --version
```
You should see something like `Python 3.11.5`.

## 4. Opening the Project in Visual Studio Code

1. Download and install VS Code from https://code.visualstudio.com/ if you don't have it.
2. Extract/clone the `codepilot-nexus` project folder somewhere convenient (e.g. `Documents/codepilot-nexus`).
3. Open VS Code.
4. Go to **File -> Open Folder...** and select the `codepilot-nexus` folder.

## 5. Opening the Terminal

Inside VS Code: **Terminal -> New Terminal**. All commands below are run in this terminal, from the project's root folder.

## 6. Creating `.env`

Copy the example environment file:
```
# Windows
copy .env.example .env

# macOS/Linux
cp .env.example .env
```
Open the new `.env` file in VS Code. This is where all configuration and API keys live. **This file is never committed to Git** (it's excluded by `.gitignore`).

## 7. Getting API Keys

You only need **one** provider configured to use the app - more providers just add fallback resilience. Pick whichever you prefer.

## 8. Configuring OpenAI

1. Go to https://platform.openai.com/api-keys and sign in (or create an account).
2. Click **Create new secret key**, copy it (it starts with `sk-`).
3. In `.env`, set:
   ```
   OPENAI_API_KEY=sk-your-real-key-here
   ```

## 9. Configuring Anthropic

1. Go to https://console.anthropic.com/settings/keys and sign in.
2. Create a new API key (starts with `sk-ant-`).
3. In `.env`, set:
   ```
   ANTHROPIC_API_KEY=sk-ant-your-real-key-here
   ```

## 10. Configuring Gemini

1. Go to https://aistudio.google.com/app/apikey and sign in with a Google account.
2. Click **Create API key**.
3. In `.env`, set:
   ```
   GEMINI_API_KEY=your-real-key-here
   ```

## 11. Installing Dependencies

A virtual environment keeps this project's Python packages separate from everything else on your computer.

```
python -m venv venv
```
On macOS, use `python3` instead of `python` if needed. Then activate it:

**Windows (Command Prompt or PowerShell):**
```
venv\Scripts\activate
```
**macOS/Linux:**
```
source venv/bin/activate
```
You'll know it worked when your terminal prompt shows `(venv)`. Then install:
```
pip install -r requirements.txt
```
This installs FastAPI, the OpenAI/Anthropic/Gemini SDKs, and everything else the project needs. The first run can take 1-3 minutes.

## 12. Running Manually

With the virtual environment active and `.env` configured:
```
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```
Then open **http://127.0.0.1:8000** in your browser.

## 13. Running with `Start App.bat`

On Windows, just double-click `Start App.bat` from inside the fully-extracted project folder instead of doing steps 11-12 manually every time. It will:
1. Verify `app.py` exists (catches the common mistake of running from inside a still-zipped folder).
2. Verify Python is installed and on PATH.
3. Create a fresh virtual environment if one doesn't exist, or if an existing one looks broken/copied from another computer.
4. Activate the environment and install `requirements.txt`.
5. Create `.env` from `.env.example` if missing, and remind you to add an API key.
6. Launch the server in its own window, wait for `/api/health` to respond, and open Chrome (or your default browser) to `http://localhost:8000`.

## 14. Running with `Start App (Mac).command`

On macOS, the first time only, make it executable:
```
chmod +x "Start App (Mac).command"
```
Then double-click it in Finder (or run it from Terminal). It performs the same steps as the Windows launcher, in bash, and keeps the Terminal window open so you can see server logs and stop it with `CTRL+C`. If macOS shows a security warning the first time, right-click the file, choose **Open**, and confirm.

## 15. Opening the Website

Go to **http://127.0.0.1:8000**. You'll see the CodePilot Nexus interface: a header with a provider selector and status indicator, a sidebar of features on the left, a code input panel in the middle, and a results panel on the right.

## 16. Testing Each Feature

1. Leave **Ask AI** selected, type a question like "What does a decorator do in Python?", and click **Ask AI**.
2. Click **🔍 Explain**, paste some code, and click **Run Explain**.
3. Click **🐛 Debug**, paste code plus an error message, and run it.
4. Click **📊 Code Review** for a structured review with a 1-10 rating.
5. Click **🔧 Refactor**, choose a goal from the dropdown, and compare the BEFORE/AFTER code.
6. Click **✨ Generate Code**, describe what you want (e.g. "a FastAPI endpoint for user login"), and run it.
7. Click **🧪 Generate Tests** to get a test suite in the right framework for your language.
8. Click **🔐 Security Scan** and **⚡ Performance** to get static analysis - nothing is ever executed.
9. Click **🔄 Translate**, pick a source and target language, and convert some code.
10. Click **📝 Documentation** and choose docstrings, README, or API documentation.
11. Click **🔀 Compare Code** and paste two different implementations to compare.
12. Try the **file upload** field at the top of the input panel to load a `.py`/`.js`/`.java`/etc. file directly into the editor.

## 17. Understanding Provider Fallback

With the header **Provider** dropdown set to **Automatic**, CodePilot Nexus tries your configured providers in order (`PRIMARY_AI_PROVIDER` -> `FALLBACK_AI_PROVIDER` -> `SECONDARY_FALLBACK_AI_PROVIDER`) and uses the first one that works. The results panel always shows which provider actually answered, e.g. *"Using OpenAI."* or *"OpenAI unavailable - switched to Claude."* - nothing is ever hidden. If you pick a specific provider (OpenAI/Claude/Gemini) instead of Automatic, only that provider is tried, and you'll get a clear error if it's not configured or fails, rather than a silent switch to a different model.

To see fallback in action without waiting for a real outage: temporarily set an intentionally invalid key for your primary provider (e.g. `OPENAI_API_KEY=sk-invalid`) while leaving a second provider correctly configured, restart the server, and run any feature with Automatic selected.

## 18. Troubleshooting

**"python is not recognized as an internal or external command" (Windows)**
Python wasn't added to PATH during installation. Reinstall Python and check "Add python.exe to PATH".

**"Permission denied" running `Start App (Mac).command`**
Run `chmod +x "Start App (Mac).command"` once in Terminal, then double-click it again.

**Port 8000 already in use**
Change `PORT` in `.env`, or run `uvicorn app:app --host 127.0.0.1 --port 8001`.

**"No AI provider is configured" errors**
Check that `.env` (not `.env.example`) has a real key set for at least one provider, and that you restarted the server after editing it.

**File upload rejected**
Only specific source-code extensions are allowed (`.py`, `.js`, `.ts`, `.java`, `.cpp`, `.c`, `.cs`, `.html`, `.css`, `.sql`, `.json`, `.yaml`, `.yml`, `.md`, and a few more), and files must be under `MAX_FILE_SIZE_MB` (2 MB by default).

**Dependency installation fails**
Make sure your virtual environment is activated (you should see `(venv)` in your prompt) and that you have a working internet connection.

**Tests fail with import errors**
Make sure you're running `pytest` from the project root (not from inside `tests/`).

## 19. Deploying to GitHub

```
git init
git add .
git commit -m "Initial commit: CodePilot Nexus"
git branch -M main
git remote add origin https://github.com/<your-username>/codepilot-nexus.git
git push -u origin main
```
Double-check `git status` before your first commit - `.env` and `venv/` should **not** appear in the list of files to be committed (they're excluded by `.gitignore`).

## 20. Deploying to Render

1. Push your repo to GitHub (see above).
2. Sign in to https://render.com and choose **New -> Blueprint**, pointing at your GitHub repo. Render will detect `render.yaml` automatically and create a **Web Service** (not a static site).
   - Alternatively, choose **New -> Web Service**, connect the repo, and set Build Command to `pip install -r requirements.txt` and Start Command to `uvicorn app:app --host 0.0.0.0 --port $PORT`.
3. Proceed to step 21 to add environment variables, then click **Deploy**.

## 21. Render Environment Variables

In the Render dashboard, under your service's **Environment** tab, add:
```
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
GEMINI_API_KEY=...
```
(`render.yaml` already defines the non-secret configuration like `PRIMARY_AI_PROVIDER`, `MAX_CODE_LENGTH`, etc. - you only need to add the actual secret keys here.) Render's health check is configured to hit `/api/health`, which never requires a key.

## 22. Production Configuration

The app automatically listens on `0.0.0.0` and Render's `$PORT` in production (never a hardcoded port) because the start command in `render.yaml` is `uvicorn app:app --host 0.0.0.0 --port $PORT`. `APP_ENV=production` is set by `render.yaml`, which also tightens CORS to same-origin only. No other configuration changes are needed for a working deployment.

## 23. Security Warnings

- Never commit your real `.env` file or paste real API keys into any file that gets committed to Git.
- Never share your `.env` file with anyone.
- CodePilot Nexus never executes code you paste or upload - but you should still never paste code containing real secrets/credentials into any AI tool, including this one, since the code content is sent to the AI provider you select.
- If you ever accidentally commit a real key, rotate (regenerate) that key immediately from the provider's dashboard - just deleting the commit is not enough since it may remain in Git history.

## 24. How to Stop the Application

- If you used a `Start App` script: close the separate server window it opened (or press `CTRL+C` inside it).
- If you ran `uvicorn` manually: press `CTRL+C` in the terminal running it.

## 25. How to Update Dependencies

```
# with the virtual environment activated
pip install --upgrade -r requirements.txt
```
To update a single package's pinned version, edit `requirements.txt` directly and re-run the command above. After updating, run `pytest` to confirm nothing broke.
