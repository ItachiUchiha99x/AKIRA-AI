# AKIRA AI — Advanced 3D Autonomous AI Assistant

**Creator:** MD Riyad Ahammed  
**Stack:** React + TypeScript + Vite + Three.js / React Three Fiber · Python FastAPI · SQLite (PostgreSQL-ready) · OpenRouter API · ElevenLabs Voice API

## Architecture

- **`backend/`** — FastAPI server with:
  - Modular AI provider abstraction (`providers.py`): OpenRouter primary provider with strict free-model filtering (`pricing.prompt == 0 && pricing.completion == 0`), SSE streaming, and Gemini adapter scaffold.
  - ElevenLabs voice proxy (`voice.py`) with browser Web Speech API fallback.
  - SQLite persistence repository (`database.py`); note that hosted SQLite data can be ephemeral unless a persistent disk is configured.
  - Safe modular tools (`tools.py`): AST-based math evaluator (no `eval()`), static code security reviewer, English/Bangla document analyzer, and in-memory password entropy auditor.
  - Security layer (`security.py`): sliding-window rate limiter, security headers, strict CORS, input sanitization, and optional Bearer token auth.
  - Automated tests (`tests/test_api.py`).
- **`frontend/`** — React + TypeScript + Vite + React Three Fiber client scaffold (`AkiraAvatar.tsx`, typed SSE client `lib/api.ts`).

## Local Quick Start

### 1. Backend
```bash
cp backend/.env.example backend/.env
# Add OPENROUTER_API_KEY and optionally ELEVENLABS_API_KEY to backend/.env
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
cp .env.example .env
# Set VITE_API_BASE_URL=http://localhost:8000 in frontend/.env
npm install
npm run dev
```

## Security Notice
- Never place provider API keys or backend bearer tokens in frontend environment variables (`VITE_*`); these values are exposed in browser JavaScript.
- Restrict all security auditing tools strictly to systems and code you own or have explicit permission to test.

## Deployment
- **Backend (Render):** Use the included `render.yaml` blueprint and configure `OPENROUTER_API_KEY`, `CORS_ORIGINS`, and any optional voice credentials in Render Environment Variables.
- **Frontend (Netlify):** Connect the repository (recommended) and let Netlify read `netlify.toml`. The base directory is `frontend`, build command is `npm run build`, and publish directory is `dist`. Set `VITE_API_BASE_URL` to the deployed backend origin (for example `https://your-service.onrender.com`, with no trailing slash).
- The frontend does not send a static bearer token. Leave `AKIRA_API_TOKEN` unset for this public demo; enabling it requires a real user-authentication flow, not a token embedded in the frontend.
- Drag-and-drop deploys do not execute the build command. Build locally with `cd frontend && npm ci && npm run build`, then deploy the generated `frontend/dist` directory.
- If Netlify still fails, inspect the first actual compiler/dependency error in the deploy log; the summary exit code alone is not diagnostic.
