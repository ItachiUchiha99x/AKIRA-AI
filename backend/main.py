"""AKIRA AI FastAPI Backend Entry Point.

Creator: MD Riyad Ahammed
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from .config import settings
from .database import MemoryRepository
from .providers import PROVIDERS
from .security import SecurityMiddleware, sanitize_text, verify_api_token
from .tools import analyze_document, audit_password_entropy, safe_eval_math, static_code_review
from .voice import voice_service

app = FastAPI(title=settings.app_name, version=settings.version)
repo = MemoryRepository()

app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# --- Pydantic Schemas ---
class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1, max_length=settings.max_message_chars)


class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    provider: str = "openrouter"
    model: str = settings.default_model
    conversation_id: Optional[str] = None
    system_prompt: Optional[str] = None
    temperature: float = Field(default=0.7, ge=0.0, le=1.5)


class ConversationCreate(BaseModel):
    title: str = Field(default="New Session", max_length=120)
    model: str = settings.default_model
    system_prompt: Optional[str] = None


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    category: str = Field(default="preference", max_length=40)
    tags: List[str] = Field(default_factory=list)
    importance: int = Field(default=3, ge=1, le=5)


class MemoryUpdate(BaseModel):
    content: Optional[str] = Field(default=None, max_length=2000)
    category: Optional[str] = Field(default=None, max_length=40)
    tags: Optional[List[str]] = None
    importance: Optional[int] = Field(default=None, ge=1, le=5)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    voice_id: Optional[str] = None
    speed: float = Field(default=1.0, ge=0.7, le=1.3)


class MathRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=200)


class CodeReviewRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50000)
    language: str = Field(default="python", max_length=32)


class DocumentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100000)


class PasswordAuditRequest(BaseModel):
    password: str = Field(min_length=1, max_length=256)


# --- Health & Metadata ---
@app.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
        "creator": settings.creator,
        "database": "sqlite" if repo.is_sqlite else "postgresql",
        "openrouter_configured": bool(settings.openrouter_api_key),
        "elevenlabs_configured": voice_service.configured,
    }


# --- Models ---
@app.get("/api/models/free", dependencies=[Depends(verify_api_token)])
async def get_free_models(provider: str = "openrouter") -> Dict[str, Any]:
    prov = PROVIDERS.get(provider)
    if not prov:
        raise HTTPException(status_code=404, detail=f"Unknown provider: {provider}")
    try:
        models = await prov.list_free_models()
        return {"provider": provider, "count": len(models), "models": models}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch free models: {exc}") from exc


# --- Streaming Chat ---
@app.post("/api/chat", dependencies=[Depends(verify_api_token)])
async def stream_chat(req: ChatRequest) -> StreamingResponse:
    prov = PROVIDERS.get(req.provider)
    if not prov:
        raise HTTPException(status_code=404, detail=f"Unknown provider: {req.provider}")

    sys_prompt = sanitize_text(req.system_prompt or settings.default_system_prompt, 4000)
    memories = repo.list_memories()
    if memories:
        mem_block = "\n".join(f"- [{m['category']}] {m['content']}" for m in memories[:10])
        sys_prompt += f"\n\nRelevant user memories:\n{mem_block}"

    payload_msgs: List[Dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    for msg in req.messages:
        payload_msgs.append({"role": msg.role, "content": sanitize_text(msg.content, settings.max_message_chars)})

    convo_id = req.conversation_id
    if convo_id and repo.get_conversation(convo_id) and req.messages:
        last_user = req.messages[-1]
        if last_user.role == "user":
            repo.add_message(convo_id, "user", last_user.content, req.model)

    async def event_stream():
        collected: List[str] = []
        try:
            async for delta in prov.stream_chat(payload_msgs, req.model, req.temperature):
                collected.append(delta)
                yield f"data: {json.dumps({'delta': delta})}\n\n"
            full_text = "".join(collected)
            if convo_id and full_text:
                repo.add_message(convo_id, "assistant", full_text, req.model)
            repo.log_usage("chat", req.model, max(1, len(full_text) // 4))
            yield "data: [DONE]\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# --- Conversations ---
@app.get("/api/conversations", dependencies=[Depends(verify_api_token)])
def list_conversations() -> List[Dict[str, Any]]:
    return repo.list_conversations()


@app.post("/api/conversations", dependencies=[Depends(verify_api_token)])
def create_conversation(req: ConversationCreate) -> Dict[str, Any]:
    return repo.create_conversation(
        title=sanitize_text(req.title, 120),
        model=req.model,
        system_prompt=sanitize_text(req.system_prompt or settings.default_system_prompt, 4000),
    )


@app.get("/api/conversations/{conversation_id}", dependencies=[Depends(verify_api_token)])
def get_conversation(conversation_id: str) -> Dict[str, Any]:
    convo = repo.get_conversation(conversation_id)
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return convo


@app.delete("/api/conversations/{conversation_id}", dependencies=[Depends(verify_api_token)])
def delete_conversation(conversation_id: str) -> Dict[str, bool]:
    if not repo.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


# --- Memory CRUD ---
@app.get("/api/memory", dependencies=[Depends(verify_api_token)])
def list_memories(q: str = "", category: str = "") -> List[Dict[str, Any]]:
    return repo.list_memories(query=q, category=category)


@app.post("/api/memory", dependencies=[Depends(verify_api_token)])
def create_memory(req: MemoryCreate) -> Dict[str, Any]:
    item = repo.create_memory(
        content=sanitize_text(req.content, 2000),
        category=sanitize_text(req.category, 40),
        tags=req.tags,
        importance=req.importance,
    )
    repo.log_usage("memory_create", None, 0)
    return item


@app.patch("/api/memory/{memory_id}", dependencies=[Depends(verify_api_token)])
def update_memory(memory_id: str, req: MemoryUpdate) -> Dict[str, Any]:
    updated = repo.update_memory(
        memory_id,
        content=sanitize_text(req.content, 2000) if req.content is not None else None,
        category=sanitize_text(req.category, 40) if req.category is not None else None,
        tags=req.tags,
        importance=req.importance,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Memory item not found.")
    return updated


@app.delete("/api/memory/{memory_id}", dependencies=[Depends(verify_api_token)])
def delete_memory(memory_id: str) -> Dict[str, bool]:
    if not repo.delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory item not found.")
    return {"deleted": True}


# --- Voice ---
@app.get("/api/voice/voices", dependencies=[Depends(verify_api_token)])
async def get_voices() -> Dict[str, Any]:
    voices = await voice_service.list_voices()
    return {"elevenlabs_configured": voice_service.configured, "voices": voices}


@app.post("/api/voice/tts", dependencies=[Depends(verify_api_token)])
async def synthesize_tts(req: TTSRequest) -> Response:
    try:
        audio_bytes = await voice_service.synthesize_speech(
            text=sanitize_text(req.text, 2500),
            voice_id=req.voice_id,
            speed=req.speed,
        )
        repo.log_usage("tts", "elevenlabs", len(req.text) // 4)
        return Response(content=audio_bytes, media_type="audio/mpeg")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# --- Safe Modular Tools ---
@app.post("/api/tools/math", dependencies=[Depends(verify_api_token)])
def tool_math(req: MathRequest) -> Dict[str, Any]:
    try:
        result = safe_eval_math(req.expression)
        repo.log_usage("tool_math", None, 0)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/tools/code-review", dependencies=[Depends(verify_api_token)])
def tool_code_review(req: CodeReviewRequest) -> Dict[str, Any]:
    repo.log_usage("tool_code_review", req.language, len(req.code) // 10)
    return static_code_review(req.code, req.language)


@app.post("/api/tools/analyze-doc", dependencies=[Depends(verify_api_token)])
def tool_analyze_doc(req: DocumentRequest) -> Dict[str, Any]:
    repo.log_usage("tool_doc_analysis", None, len(req.text) // 10)
    return analyze_document(req.text)


@app.post("/api/tools/password-audit", dependencies=[Depends(verify_api_token)])
def tool_password_audit(req: PasswordAuditRequest) -> Dict[str, Any]:
    repo.log_usage("tool_password_audit", None, 0)
    return audit_password_entropy(req.password)


# --- Usage Stats ---
@app.get("/api/usage", dependencies=[Depends(verify_api_token)])
def usage_summary() -> Dict[str, Any]:
    return repo.get_usage_summary()
