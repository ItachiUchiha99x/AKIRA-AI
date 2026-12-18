"""Environment-driven configuration for AKIRA AI backend.

No secrets are hardcoded. All credentials load from environment variables or a local .env file.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _parse_origins(raw: str) -> List[str]:
    items = [x.strip() for x in raw.split(",") if x.strip()]
    return items or ["http://localhost:5173", "http://127.0.0.1:5173"]


@dataclass(frozen=True)
class Settings:
    app_name: str = "AKIRA AI Backend"
    creator: str = "MD Riyad Ahammed"
    version: str = "1.0.0"
    env: str = os.getenv("AKIRA_ENV", "development")

    # Database (SQLite default; DATABASE_URL supports future PostgreSQL DSN)
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./akira_memory.db")

    # AI Providers (server-side only; never exposed to frontend)
    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    default_model: str = os.getenv("AKIRA_DEFAULT_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

    # Voice Provider (server-side only)
    elevenlabs_api_key: str = os.getenv("ELEVENLABS_API_KEY", "")
    elevenlabs_default_voice: str = os.getenv("ELEVENLABS_DEFAULT_VOICE", "21m00Tcm4TlvDq8ikWAM")

    # Security & Rate Limiting
    cors_origins: List[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"))
    )
    api_access_token: str = os.getenv("AKIRA_API_TOKEN", "")
    rate_limit_requests: int = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
    rate_limit_window_seconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    max_message_chars: int = int(os.getenv("MAX_MESSAGE_CHARS", "12000"))

    # Default Persona
    default_system_prompt: str = (
        "You are AKIRA AI, an intelligent, calm, analytical, and futuristic personal AI assistant "
        "created by MD Riyad Ahammed. You fluently understand English, Bangla (বাংলা), and Banglish. "
        "Explain technical concepts clearly, assist with full-stack development, Python, JavaScript, "
        "mathematics, cybersecurity education (strictly authorized testing only), and project planning. "
        "Switch smoothly between concise and detailed responses based on user preference."
    )


settings = Settings()
