"""Modular AI provider abstraction for AKIRA AI.

Primary provider: OpenRouter (dynamic free-model discovery + SSE streaming).
Secondary scaffold: Gemini provider ready for future API key activation.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List

import httpx

from .config import settings


def is_free_openrouter_model(model: Dict[str, Any]) -> bool:
    """Return True strictly when both prompt and completion pricing equal zero."""
    pricing = model.get("pricing") or {}
    try:
        prompt_cost = float(pricing.get("prompt", "1"))
        completion_cost = float(pricing.get("completion", "1"))
        return prompt_cost == 0.0 and completion_cost == 0.0
    except (TypeError, ValueError):
        return False


class BaseAIProvider(ABC):
    name: str

    @abstractmethod
    async def list_free_models(self) -> List[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        raise NotImplementedError


class OpenRouterProvider(BaseAIProvider):
    name = "openrouter"

    def __init__(self) -> None:
        self.base_url = settings.openrouter_base_url.rstrip("/")
        self.api_key = settings.openrouter_api_key

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "HTTP-Referer": "https://akira-ai.local",
            "X-Title": "AKIRA AI",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def list_free_models(self) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(f"{self.base_url}/models", headers=self._headers())
            resp.raise_for_status()
            payload = resp.json()
        raw_models = payload.get("data", [])
        free_models: List[Dict[str, Any]] = []
        for m in raw_models:
            if is_free_openrouter_model(m):
                free_models.append(
                    {
                        "id": m.get("id"),
                        "name": m.get("name") or m.get("id"),
                        "context_length": m.get("context_length", 0),
                        "description": (m.get("description") or "")[:240],
                        "provider": self.name,
                        "free": True,
                    }
                )
        free_models.sort(key=lambda item: item["name"].lower())
        return free_models

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not configured on the server.")
        body = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=body,
            ) as resp:
                if resp.status_code == 429:
                    raise RuntimeError("OpenRouter rate limit reached. Switch to another free model or retry shortly.")
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    chunk = line[6:].strip()
                    if chunk == "[DONE]":
                        break
                    try:
                        obj = json.loads(chunk)
                        delta = obj["choices"][0].get("delta", {}).get("content", "")
                        if delta:
                            yield delta
                    except (KeyError, IndexError, json.JSONDecodeError):
                        continue


class GeminiProvider(BaseAIProvider):
    """Modular placeholder ready for Google Gemini API integration."""
    name = "gemini"

    async def list_free_models(self) -> List[Dict[str, Any]]:
        if not settings.gemini_api_key:
            return []
        return [
            {
                "id": "gemini-2.5-flash",
                "name": "Gemini 2.5 Flash (Adapter Ready)",
                "context_length": 1048576,
                "description": "Configure GEMINI_API_KEY to enable live calls.",
                "provider": self.name,
                "free": True,
            }
        ]

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        raise RuntimeError("Gemini provider adapter requires live endpoint activation with GEMINI_API_KEY.")
        yield ""  # pragma: no cover


PROVIDERS: Dict[str, BaseAIProvider] = {
    "openrouter": OpenRouterProvider(),
    "gemini": GeminiProvider(),
}
