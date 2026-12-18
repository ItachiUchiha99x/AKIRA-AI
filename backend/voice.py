"""ElevenLabs voice integration with graceful fallback when API keys are absent."""
from __future__ import annotations

from typing import Any, Dict, List

import httpx

from .config import settings


class ElevenLabsService:
    BASE_URL = "https://api.elevenlabs.io/v1"

    def __init__(self) -> None:
        self.api_key = settings.elevenlabs_api_key

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    async def list_voices(self) -> List[Dict[str, Any]]:
        if not self.configured:
            return [
                {"voice_id": "browser-default", "name": "Browser Speech Fallback", "category": "local"},
            ]
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/voices",
                headers={"xi-api-key": self.api_key},
            )
            resp.raise_for_status()
            data = resp.json()
        return [
            {
                "voice_id": v.get("voice_id"),
                "name": v.get("name"),
                "category": v.get("category", "elevenlabs"),
            }
            for v in data.get("voices", [])
        ]

    async def synthesize_speech(self, text: str, voice_id: str | None = None, speed: float = 1.0) -> bytes:
        if not self.configured:
            raise RuntimeError("ELEVENLABS_API_KEY is not configured. Use browser Web Speech API fallback.")
        vid = voice_id or settings.elevenlabs_default_voice
        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.45,
                "similarity_boost": 0.78,
                "speed": max(0.7, min(1.3, speed)),
            },
        }
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                f"{self.BASE_URL}/text-to-speech/{vid}",
                headers={
                    "xi-api-key": self.api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                },
                json=payload,
            )
            resp.raise_for_status()
            return resp.content


voice_service = ElevenLabsService()
