// Mirrors backend/app/schemas/chat.py. Keep the two in step.

export type SourceUsed = 'private_kb' | 'web_search' | 'direct' | 'blocked' | 'insufficient_evidence'

export interface Citation {
  id: number
  kind: 'internal' | 'web'
  title: string
  url: string | null
  page: number | null
  snippet: string
}

export interface TraceStep {
  node: string
  outcome: string
  detail: string
}

export interface ChatResponse {
  answer: string
  source_used: SourceUsed
  citations: Citation[]
  trace: TraceStep[]
  grounded: 'grounded' | 'not_grounded' | null
  rewrites: number
  latency_ms: number
}

export interface UserMessage {
  id: string
  role: 'user'
  content: string
  createdAt: number
}

export interface AssistantMessage {
  id: string
  role: 'assistant'
  createdAt: number
  response: ChatResponse
}

export type Message = UserMessage | AssistantMessage

export interface Conversation {
  id: string
  title: string
  messages: Message[]
  updatedAt: number
}
