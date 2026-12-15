import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { Logo } from '../../components/Logo'
import { Sidebar } from '../../components/Sidebar'
import { newId, useConversations } from '../../hooks/useConversations'
import { ApiError, askQuestion } from '../../services/api'
import { Composer } from './Composer'
import { DocumentPicker } from './DocumentPicker'
import { EmptyState } from './EmptyState'
import { Answer, Question, Thinking } from './Exchange'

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
  // Demo accounts can ask a fixed number of questions; null means unlimited.
  const { user } = useAuth()
  const limit = user?.question_limit ?? null
  // The server's latest count after a question; until then, what sign-in reported.
  const [leftAfterAsk, setQuestionsLeft] = useState<number | null>(null)
  const questionsLeft = limit === null ? null : (leftAfterAsk ?? user?.questions_left ?? 0)
  const usedUp = questionsLeft !== null && questionsLeft <= 0
  // Documents picked in "Search in:"; empty = all of the company's documents.
  const [chosenDocs, setChosenDocs] = useState<string[]>([])
  const canUpload = user?.role === 'ADMIN' || user?.role === 'SUPERADMIN'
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
      const res = await askQuestion(question, conversationId, controller.signal, chosenDocs)
      if (res.questions_left !== undefined && res.questions_left !== null) setQuestionsLeft(res.questions_left)
      // Only show the answer if the user is still looking at the conversation it belongs to.
      if (activeRef.current === conversationId) {
        if (conversationId === null) setActive(res.session_id)
        append({ id: res.assistant_message_id, role: 'assistant', createdAt: Date.now(), response: res })
      }
      void reload()
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      if (limit !== null && err instanceof ApiError && err.status === 403) {
        setQuestionsLeft(0) // the demo allowance is used up; the banner explains it
        return
      }
      const message = err instanceof ApiError ? err.message : 'Something went wrong. Try again.'
      setFailure({ conversationId, question, message })
    } finally {
      setPending(null)
      abortRef.current = null
    }
  }

  function ask(question: string) {
    if (pending || usedUp) return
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
              <EmptyState onPick={ask} disabled={!!pending || usedUp} />
            ) : (
              <div className="space-y-8">
                {loading && (
                  <p role="status" className="text-sm text-graphite">
                    Loading conversation…
                  </p>
                )}
                {messages.map((m) =>
                  m.role === 'user' ? (
                    <Question key={m.id} text={m.content} />
                  ) : (
                    <Answer key={m.id} message={m} />
                  ),
                )}

                {showPending && <Thinking seconds={seconds} onStop={cancel} />}

                {showFailure && (
                  <div role="alert" className="ml-11 rounded-2xl bg-signal-soft px-4 py-3">
                    <p className="text-sm font-semibold text-signal">{failure.message}</p>
                    <button
                      type="button"
                      onClick={() => void run(failure.conversationId, failure.question)}
                      disabled={!!pending}
                      className="mt-2 rounded-full bg-ink px-3 py-1 text-xs font-semibold text-paper hover:opacity-85 disabled:opacity-50"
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

        <div className="bg-paper px-5 pt-2 pb-4 sm:px-8">
          <div className="mx-auto max-w-3xl">
            {limit !== null && (
              <DemoAllowance left={questionsLeft ?? 0} limit={limit} />
            )}
            <DocumentPicker selected={chosenDocs} onChange={setChosenDocs} canUpload={canUpload} disabled={usedUp} />
            <Composer onSubmit={ask} disabled={!!pending} locked={usedUp} />
            <p className="mt-2 text-center text-[0.7rem] text-graphite">
              Mogo answers from your company documents and can make mistakes. Check the sources.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

function DemoAllowance({ left, limit }: { left: number; limit: number }) {
  if (left <= 0) {
    return (
      <div role="status" className="mb-3 rounded-2xl bg-signal-soft px-4 py-3 text-center">
        <p className="text-sm font-semibold text-signal">You've used all {limit} demo questions.</p>
        <p className="mt-1 text-sm text-graphite">
          Like what you saw?{' '}
          <Link to="/contact" className="font-semibold underline underline-offset-4">
            Contact us
          </Link>{' '}
          to get Mogo for your company.
        </p>
      </div>
    )
  }
  return (
    <p role="status" className="mb-2 text-center text-xs font-semibold text-graphite">
      Demo: {left} of {limit} questions left
    </p>
  )
}
