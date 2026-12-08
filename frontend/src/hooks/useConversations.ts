import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, deleteSession, getSession, listSessions } from '../services/api'
import type { ConversationSummary, Message, SessionOut, StoredMessage } from '../types/chat'

// Conversations live in MongoDB on the backend; each user only ever sees their own.

function toSummary(s: SessionOut): ConversationSummary {
  return { id: s.id, title: s.title, updatedAt: Date.parse(s.updated_at) }
}

function toMessage(m: StoredMessage): Message {
  const createdAt = Date.parse(m.created_at)
  if (m.role === 'user') return { id: m.id, role: 'user', content: m.content, createdAt }
  return {
    id: m.id,
    role: 'assistant',
    createdAt,
    response: {
      answer: m.content,
      source_used: m.source_used ?? 'direct',
      citations: m.citations,
      trace: m.trace,
      grounded: m.grounded,
      judge: m.judge ?? null,
      rewrites: 0,
      latency_ms: m.latency_ms ?? 0,
    },
  }
}

function messageOf(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback
}

export function newId(): string {
  return crypto.randomUUID()
}

export function useConversations() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [activeId, setActiveIdState] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // The conversation the user is looking at right now (read inside async callbacks).
  const activeRef = useRef<string | null>(null)

  const setActive = useCallback((id: string | null) => {
    activeRef.current = id
    setActiveIdState(id)
  }, [])

  const reload = useCallback(async () => {
    try {
      const page = await listSessions()
      setConversations(page.items.map(toSummary))
    } catch (err) {
      setError(messageOf(err, "Couldn't load your conversations."))
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    listSessions()
      .then((page) => !cancelled && setConversations(page.items.map(toSummary)))
      .catch((err) => !cancelled && setError(messageOf(err, "Couldn't load your conversations.")))
    return () => {
      cancelled = true
    }
  }, [])

  const open = useCallback(
    async (id: string) => {
      setActive(id)
      setMessages([])
      setError(null)
      setLoading(true)
      try {
        const detail = await getSession(id)
        if (activeRef.current === id) setMessages(detail.messages.map(toMessage)) // ignore late replies
      } catch (err) {
        if (activeRef.current === id) setError(messageOf(err, "Couldn't open that conversation."))
      } finally {
        if (activeRef.current === id) setLoading(false)
      }
    },
    [setActive],
  )

  const startNew = useCallback(() => {
    setActive(null)
    setMessages([])
    setError(null)
    setLoading(false)
  }, [setActive])

  const append = useCallback((message: Message) => setMessages((prev) => [...prev, message]), [])

  const remove = useCallback(
    async (id: string) => {
      try {
        await deleteSession(id)
        setConversations((prev) => prev.filter((c) => c.id !== id))
        if (activeRef.current === id) startNew()
      } catch (err) {
        setError(messageOf(err, "Couldn't delete that conversation."))
      }
    },
    [startNew],
  )

  return {
    conversations,
    activeId,
    activeRef,
    messages,
    loading,
    error,
    open,
    startNew,
    append,
    setActive,
    reload,
    remove,
  }
}
