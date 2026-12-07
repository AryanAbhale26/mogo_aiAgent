import { useState } from 'react'
import type { Conversation } from '../types/chat'
import { Logo } from './Logo'

function relativeTime(ts: number): string {
  const minutes = Math.round((Date.now() - ts) / 60000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  return new Date(ts).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })
}

interface Props {
  conversations: Conversation[]
  activeId: string | null
  onSelect: (id: string) => void
  onNew: () => void
  onDelete: (id: string) => void
}

/** Conversations sit on a vertical route line: each chat is a station, the open one is filled. */
export function Sidebar({ conversations, activeId, onSelect, onNew, onDelete }: Props) {
  const [confirmId, setConfirmId] = useState<string | null>(null)

  return (
    <nav aria-label="Conversations" className="flex h-full flex-col border-r border-rule bg-panel">
      <div className="px-6 pt-6 pb-5">
        <Logo size={26} />
      </div>

      <div className="px-4">
        <button
          type="button"
          onClick={onNew}
          className="flex w-full items-center gap-2 rounded-md bg-ink px-3 py-2.5 text-sm font-bold text-paper hover:bg-pine"
        >
          <svg viewBox="0 0 16 16" className="size-3.5" aria-hidden>
            <path d="M8 3v10M3 8h10" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
          New question
        </button>
      </div>

      <div className="mt-6 flex-1 overflow-y-auto px-4 pb-4">
        {conversations.length === 0 ? (
          <p className="px-2 text-sm leading-relaxed text-graphite">Past questions show up here.</p>
        ) : (
          <ul className="relative">
            {/* the vertical line behind the stations */}
            <span aria-hidden className="absolute top-3 bottom-3 left-[13px] w-[2px] bg-rule" />
            {conversations.map((c) => {
              const active = c.id === activeId
              return (
                <li key={c.id} className="group relative">
                  {confirmId === c.id ? (
                    <div className="relative ml-7 rounded-md border border-signal/40 bg-signal-soft px-3 py-2.5 text-sm">
                      <p className="font-semibold text-signal">Delete this conversation?</p>
                      <div className="mt-2 flex gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            onDelete(c.id)
                            setConfirmId(null)
                          }}
                          className="rounded bg-signal px-2.5 py-1 text-xs font-bold text-white"
                        >
                          Delete
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmId(null)}
                          className="rounded px-2.5 py-1 text-xs font-semibold text-ink hover:bg-rule/60"
                        >
                          Keep
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => onSelect(c.id)}
                        aria-current={active ? 'page' : undefined}
                        className={`flex w-full items-start gap-3 rounded-md py-2 pr-8 pl-1.5 text-left ${active ? 'bg-pine-soft' : 'hover:bg-rule/40'}`}
                      >
                        <span
                          aria-hidden
                          className="relative z-10 mt-1 size-3 shrink-0 rounded-full border-[2.5px] border-pine"
                          style={{ background: active ? 'var(--color-pine)' : 'var(--color-panel)' }}
                        />
                        <span className="min-w-0">
                          <span className={`block truncate text-sm ${active ? 'font-bold text-ink' : 'font-semibold text-ink/85'}`}>
                            {c.title}
                          </span>
                          <span className="block text-xs text-graphite">{relativeTime(c.updatedAt)}</span>
                        </span>
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmId(c.id)}
                        aria-label={`Delete conversation: ${c.title}`}
                        className="absolute top-2 right-1 rounded p-1.5 text-graphite opacity-0 group-hover:opacity-100 hover:bg-rule/60 hover:text-signal focus-visible:opacity-100"
                      >
                        <svg viewBox="0 0 16 16" className="size-3.5" aria-hidden>
                          <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
                        </svg>
                      </button>
                    </>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </div>

      <p className="border-t border-rule px-6 py-3 text-xs text-graphite">Saved in this browser only.</p>
    </nav>
  )
}
