import { useEffect, useRef, useState } from 'react'
import { Logo } from '../../components/Logo'
import { Sidebar } from '../../components/Sidebar'
import { newId, useConversations } from '../../hooks/useConversations'
import { ApiError, askQuestion } from '../../services/api'
import { Composer } from './Composer'
import { EmptyState } from './EmptyState'
import { Answer, Question } from './Exchange'
import { PendingRoute } from './RouteLine'

interface Pending {
  conversationId: string | null // null = a brand-new conversation
  question: string
  startedAt: number
}

interface Failure {
  conversationId: string | null
  question: string
  message: string
}

export function ChatPage() {
  const { conversations, activeId, activeRef, messages, loading, error, open, startNew, append, setActive, reload, remove } =
    useConversations()
  const [pending, setPending] = useState<Pending | null>(null)
  const [failure, setFailure] = useState<Failure | null>(null)
  const [now, setNow] = useState(() => Date.now())
  const [menuOpen, setMenuOpen] = useState(false)
  const [freshId, setFreshId] = useState<string | null>(null) // only the newest answer animates
  const abortRef = useRef<AbortController | null>(null)
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!pending) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [pending])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages.length, pending, failure])

  async function run(conversationId: string | null, question: string) {
    const controller = new AbortController()
    abortRef.current = controller
    setFailure(null)
    setPending({ conversationId, question, startedAt: Date.now() })
    try {
      const res = await askQuestion(question, conversationId, controller.signal)
      // Only show the answer if the user is still looking at the conversation it belongs to.
      if (activeRef.current === conversationId) {
        if (conversationId === null) setActive(res.session_id)
        setFreshId(res.assistant_message_id)
        append({ id: res.assistant_message_id, role: 'assistant', createdAt: Date.now(), response: res })
      }
      void reload()
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      const message = err instanceof ApiError ? err.message : 'Something went wrong. Try again.'
      setFailure({ conversationId, question, message })
    } finally {
      setPending(null)
      abortRef.current = null
    }
  }

  function ask(question: string) {
    if (pending) return
    append({ id: newId(), role: 'user', content: question, createdAt: Date.now() })
    void run(activeId, question)
  }

  function cancel() {
    abortRef.current?.abort()
  }

  function select(id: string) {
    if (pending) return
    void open(id)
    setFailure(null)
    setMenuOpen(false)
  }

  const showPending = pending && pending.conversationId === activeId
  const seconds = pending ? Math.max(0, Math.round((now - pending.startedAt) / 1000)) : 0
  const showFailure = failure && failure.conversationId === activeId

  const sidebar = (
    <Sidebar
      conversations={conversations}
      activeId={activeId}
      onSelect={select}
      onNew={() => {
        if (pending) return
        startNew()
        setFailure(null)
        setMenuOpen(false)
      }}
      onDelete={(id) => void remove(id)}
      busy={!!pending}
    />
  )

  return (
    <div className="flex h-dvh">
      <aside className="hidden w-72 shrink-0 md:block">{sidebar}</aside>

      {menuOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button type="button" aria-label="Close menu" className="absolute inset-0 bg-ink/40" onClick={() => setMenuOpen(false)} />
          <aside className="relative h-full w-72 max-w-[85vw]">{sidebar}</aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-rule px-4 py-3 md:hidden">
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            aria-label="Open conversations"
            className="rounded-md p-2 hover:bg-rule/50"
          >
            <svg viewBox="0 0 20 20" className="size-5" aria-hidden>
              <path d="M3 6h14M3 10h14M3 14h14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
            </svg>
          </button>
          <Logo size={20} />
        </header>

        <main className="flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-3xl px-5 py-8 sm:px-8">
            {messages.length === 0 && !showPending && !loading && !activeId ? (
              <EmptyState onPick={ask} disabled={!!pending} />
            ) : (
              <div className="space-y-10">
                {loading && (
                  <p role="status" className="text-sm text-graphite">
                    Loading conversation…
                  </p>
                )}
                {messages.map((m) =>
                  m.role === 'user' ? (
                    <div key={m.id} className="border-t border-rule pt-8 first:border-t-0 first:pt-0">
                      <Question text={m.content} />
                    </div>
                  ) : (
                    <div key={m.id} className="-mt-6">
                      <Answer message={m} animate={m.id === freshId} />
                    </div>
                  ),
                )}

                {showPending && (
                  <div className="-mt-6 flex items-end justify-between gap-4 pt-4">
                    <PendingRoute seconds={seconds} />
                    <button type="button" onClick={cancel} className="text-sm font-semibold text-graphite underline underline-offset-2 hover:text-ink">
                      Stop
                    </button>
                  </div>
                )}

                {showFailure && (
                  <div role="alert" className="-mt-6 rounded-md border-l-4 border-signal bg-signal-soft px-4 py-3">
                    <p className="text-sm font-semibold text-signal">{failure.message}</p>
                    <button
                      type="button"
                      onClick={() => void run(failure.conversationId, failure.question)}
                      disabled={!!pending}
                      className="mt-2 rounded bg-ink px-3 py-1 text-xs font-bold text-paper hover:bg-pine disabled:opacity-50"
                    >
                      Try again
                    </button>
                  </div>
                )}
              </div>
            )}
            {error && (
              <p role="alert" className="mt-6 text-sm font-medium text-signal">
                {error}
              </p>
            )}
            <div ref={endRef} />
          </div>
        </main>

        <div className="border-t border-rule bg-paper px-5 py-4 sm:px-8">
          <div className="mx-auto max-w-3xl">
            <Composer onSubmit={ask} disabled={!!pending} />
          </div>
        </div>
      </div>
    </div>
  )
}
