// Mirrors backend/app/schemas/chat.py. Keep the two in step.

export type SourceUsed = 'private_kb' | 'web_search' | 'direct' | 'blocked' | 'off_topic' | 'insufficient_evidence'

/** The LLM judge's 1-5 scores for an answer built from sources. */
export interface Judge {
  groundedness: number
  relevance: number
  citation_quality: number
  passed: boolean
  reason: string
}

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
  judge?: Judge | null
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

/** One conversation in the sidebar (messages are loaded when it is opened). */
export interface ConversationSummary {
  id: string
  title: string
  updatedAt: number
}

export interface ChatTurnResponse extends ChatResponse {
  session_id: string
  user_message_id: string
  assistant_message_id: string
  questions_left?: number | null
}

export interface SessionOut {
  id: string
  title: string
  created_at: string
  updated_at: string
}

export interface StoredMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  citations: Citation[]
  trace: TraceStep[]
  source_used: SourceUsed | null
  grounded: 'grounded' | 'not_grounded' | null
  judge?: Judge | null
  latency_ms: number | null
  created_at: string
}

export interface SessionDetail extends SessionOut {
  messages: StoredMessage[]
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}
