import type { ChatMessage, FreeModel, MemoryItem } from '../types';

const API_BASE = ((import.meta.env.VITE_API_BASE_URL as string | undefined) || '').replace(/\/$/, '');

export async function checkHealth(): Promise<void> {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) throw new Error(`Backend health check failed (${response.status})`);
}

export async function fetchFreeModels(provider = 'openrouter'): Promise<FreeModel[]> {
  const res = await fetch(`${API_BASE}/api/models/free?provider=${encodeURIComponent(provider)}`);
  if (!res.ok) throw new Error(`Model fetch failed (${res.status})`);
  const data = await res.json();
  return data.models || [];
}

export async function streamChat(
  messages: ChatMessage[],
  model: string,
  options: { conversationId?: string; systemPrompt?: string; onDelta: (text: string) => void; signal?: AbortSignal }
): Promise<void> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal: options.signal,
    body: JSON.stringify({
      messages,
      model,
      provider: 'openrouter',
      conversation_id: options.conversationId,
      system_prompt: options.systemPrompt
    })
  });
  if (!res.ok || !res.body) throw new Error(`Chat failed (${res.status})`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  const consumeLine = (line: string): boolean => {
    if (!line.startsWith('data:')) return false;
    const chunk = line.slice(5).trim();
    if (!chunk) return false;
    if (chunk === '[DONE]') return true;
    let parsed: { error?: string; delta?: string };
    try {
      parsed = JSON.parse(chunk) as { error?: string; delta?: string };
    } catch {
      throw new Error('The backend returned an invalid streaming response.');
    }
    if (parsed.error) throw new Error(parsed.error);
    if (parsed.delta) options.onDelta(parsed.delta);
    return false;
  };
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) if (consumeLine(line.trimEnd())) return;
    }
    buffer += decoder.decode();
    if (buffer.trim() && consumeLine(buffer.trim())) return;
  } finally {
    reader.releaseLock();
  }
}

export async function listMemories(query = ''): Promise<MemoryItem[]> {
  const res = await fetch(`${API_BASE}/api/memory?q=${encodeURIComponent(query)}`);
  if (!res.ok) throw new Error('Failed to load memories');
  return res.json();
}

export async function createMemory(content: string, category = 'preference', importance = 3): Promise<MemoryItem> {
  const res = await fetch(`${API_BASE}/api/memory`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content, category, importance })
  });
  if (!res.ok) throw new Error('Failed to save memory');
  return res.json();
}

export async function synthesizeVoice(text: string, voiceId?: string, speed = 1.0): Promise<Blob> {
  const res = await fetch(`${API_BASE}/api/voice/tts`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, voice_id: voiceId, speed })
  });
  if (!res.ok) throw new Error('ElevenLabs TTS unavailable; use browser speech fallback.');
  return res.blob();
}
