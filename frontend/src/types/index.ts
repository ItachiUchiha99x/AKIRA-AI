export type AvatarState = 'neutral' | 'listening' | 'thinking' | 'speaking' | 'happy' | 'analytical';

export interface FreeModel {
  id: string;
  name: string;
  context_length: number;
  description: string;
  provider: string;
  free: boolean;
}

export interface MemoryItem {
  id: string;
  category: string;
  content: string;
  tags: string[];
  importance: number;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}
