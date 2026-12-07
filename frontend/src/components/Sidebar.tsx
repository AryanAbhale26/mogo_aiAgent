import { useState } from 'react'
import type { Conversation } from '../types/chat'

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

export function Sidebar({ conversations, activeId, onSelect, onNew, onDelete }: Props) {
  const [confirmId, setConfirmId] = useState<string | null>(null)

  return (
    <nav aria-label="Conversations" className="flex h-full flex-col bg-ink text-paper">
      <div className="flex items-center gap-2.5 px-5 pt-5 pb-4">
        <img src="/favicon.svg" alt="" className="size-7" />
        <span className="text-[1.05rem] leading-tight font-extrabold">
          NovaRetail
          <span className="block text-xs font-medium text-paper/60">IT Help</span>
        </span>
      </div>

      <div className="px-3">
        <button
          type="button"
          onClick={onNew}
          className="w-full rounded-md border border-paper/25 px-3 py-2 text-left text-sm font-semibold hover:bg-paper/10"
        >
          New conversation
        </button>
      </div>

      <div className="mt-4 flex-1 overflow-y-auto px-3 pb-3">
        {conversations.length === 0 ? (
          <p className="px-2 text-sm text-paper/55">Your questions will appear here.</p>
        ) : (
          <ul className="space-y-0.5">
            {conversations.map((c) => {
              const active = c.id === activeId
              return (
                <li key={c.id} className="group relative">
                  {confirmId === c.id ? (
                    <div className="rounded-md bg-signal/25 px-3 py-2 text-sm">
                      <p className="font-semibold">Delete this conversation?</p>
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
                          className="rounded px-2.5 py-1 text-xs font-semibold hover:bg-paper/10"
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
                        className={`w-full rounded-md py-2 pr-9 pl-3 text-left ${active ? 'bg-paper/15' : 'hover:bg-paper/8'}`}
                      >
                        <span className="block truncate text-sm font-semibold">{c.title}</span>
                        <span className="block text-xs text-paper/55">{relativeTime(c.updatedAt)}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmId(c.id)}
                        aria-label={`Delete conversation: ${c.title}`}
                        className="absolute top-1/2 right-1.5 -translate-y-1/2 rounded p-1.5 text-paper/50 opacity-0 group-hover:opacity-100 hover:bg-paper/10 hover:text-paper focus-visible:opacity-100"
                      >
                        <svg viewBox="0 0 16 16" className="size-3.5" aria-hidden>
                          <path d="M3 3l10 10M13 3L3 13" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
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

      <p className="border-t border-paper/10 px-5 py-3 text-xs text-paper/50">Saved in this browser only.</p>
    </nav>
  )
}
