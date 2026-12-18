
# AKIRA AI — Advanced 3D Autonomous AI Assistant

**Creator:** MD Riyad Ahammed  
**Project:** AKIRA AI  
**Type:** Personal AI Assistant  
**Stack:** React, TypeScript, Vite, Three.js, React Three Fiber, FastAPI, Python

---

## Overview

AKIRA AI is a futuristic, web-based personal AI assistant designed with an interactive 3D interface, intelligent conversation capabilities, voice interaction, and modular AI tools.

The system uses OpenRouter as its AI provider and ElevenLabs for voice generation.

## Core Features

- Interactive 3D AI avatar.
- Modern responsive user interface.
- AI-powered conversations.
- OpenRouter AI integration.
- ElevenLabs voice integration.
- Browser speech support.
- Conversation history and memory.
- Modular backend architecture.
- Safe mathematical evaluation.
- Rate limiting and security controls.
- Mobile-friendly interface.

## Project Architecture

### Frontend

Located in `frontend/`.

- React
- TypeScript
- Vite
- Three.js
- React Three Fiber
- Modern responsive UI

### Backend

Located in `backend/`.

- Python
- FastAPI
- Modular AI provider system
- OpenRouter integration
- ElevenLabs voice proxy
- SQLite persistence
- Security and rate limiting
- Modular tool system
- Automated API tests

## Requirements

- Python 3.10+
- Node.js 22+
- npm
- OpenRouter API key
- ElevenLabs API key (optional)

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/ItachiUchiha99x/AKIRA-AI.git
cd AKIRA-AI
```

### 2. Backend Setup

```bash
cp backend/.env.example backend/.env
pip install -r backend/requirements.txt
```

Configure your API keys inside `backend/.env`.

Start the backend:

```bash
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Configure the frontend API URL:

```env
VITE_API_BASE_URL=http://localhost:8000
```

## Environment Variables

Backend configuration:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
ELEVENLABS_API_KEY=your_elevenlabs_api_key
```

Frontend configuration:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Never expose private API keys in frontend code or public repositories.

## Deployment

### Backend — Render

- Deploy the backend using the included `render.yaml`.
- Configure environment variables in Render.
- Set the correct frontend URL in CORS settings.
- Check the backend health endpoint after deployment.

### Frontend — Netlify

- Connect the GitHub repository.
- Base directory: `frontend`
- Build command: `npm run build`
- Publish directory: `dist`
- Node version: `22`

Set the frontend environment variable:

```env
VITE_API_BASE_URL=https://your-backend-url.onrender.com
```

Replace the example URL with your actual Render backend URL.

## Security

- Keep API keys on the backend.
- Never commit `.env` files.
- Use environment variables for secrets.
- Restrict access to authorized systems.
- Apply rate limiting.
- Validate user input.
- Avoid unsafe code execution.
- Configure CORS for trusted frontend origins.

## Testing

Run backend tests:

```bash
pytest backend/tests
```

Build frontend:

```bash
cd frontend
npm install
npm run build
```

## Project Creator

**MD RIYAD AHAMMED**

Creator and Developer of AKIRA AI.

*Think Bigger. Build Beyond Limits.*

---

© 2026 MD Riyad Ahammed. All Rights Reserved.

