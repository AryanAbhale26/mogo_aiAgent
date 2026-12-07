import { useCallback, useEffect, useState } from 'react'
import type { Conversation, Message } from '../types/chat'

// Interim storage until conversations move to the backend (MongoDB, see instructions.md).
const STORAGE_KEY = 'novaretail.conversations.v1'
const MAX_CONVERSATIONS = 50

function load(): Conversation[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function newId(): string {
  return crypto.randomUUID()
}

function titleFrom(text: string): string {
  const clean = text.trim().replace(/\s+/g, ' ')
  return clean.length > 60 ? `${clean.slice(0, 57)}…` : clean
}

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>(load)
  const [activeId, setActiveId] = useState<string | null>(() => load()[0]?.id ?? null)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations.slice(0, MAX_CONVERSATIONS)))
    } catch {
      /* storage full or blocked: keep working in memory */
    }
  }, [conversations])

  const active = conversations.find((c) => c.id === activeId) ?? null

  const startNew = useCallback(() => setActiveId(null), [])

  /** Adds a message, creating the conversation on the first question. Returns the conversation id. */
  const addMessage = useCallback((conversationId: string | null, message: Message): string => {
    const id = conversationId ?? newId()
    setConversations((prev) => {
      const existing = prev.find((c) => c.id === id)
      const updated: Conversation = existing
        ? { ...existing, messages: [...existing.messages, message], updatedAt: Date.now() }
        : {
            id,
            title: message.role === 'user' ? titleFrom(message.content) : 'New conversation',
            messages: [message],
            updatedAt: Date.now(),
          }
      return [updated, ...prev.filter((c) => c.id !== id)]
    })
    setActiveId(id)
    return id
  }, [])

  const remove = useCallback((id: string) => {
    setConversations((prev) => prev.filter((c) => c.id !== id))
    setActiveId((current) => (current === id ? null : current))
  }, [])

  return { conversations, active, activeId, setActiveId, startNew, addMessage, remove }
}
