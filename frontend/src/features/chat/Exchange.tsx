import { useState } from 'react'
import type { AssistantMessage, SourceUsed } from '../../types/chat'
import { AnswerBody } from './AnswerBody'
import { SOURCE_LABEL } from './route'
import { RouteLine } from './RouteLine'
import { SourceList } from './SourceList'

const SOURCE_STYLE: Record<SourceUsed, string> = {
  private_kb: 'text-pine',
  web_search: 'text-cobalt',
  direct: 'text-graphite',
  blocked: 'text-signal',
  off_topic: 'text-graphite',
  insufficient_evidence: 'text-signal',
}

export function Avatar() {
  return (
    <span
      aria-hidden
      className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-full bg-white font-display text-sm text-black"
    >
      m
    </span>
  )
}

export function Question({ text }: { text: string }) {
  return (
    <div className="flex justify-end">
      <p className="max-w-[80%] rounded-3xl rounded-br-lg bg-[#1f1f21] px-4 py-2.5 text-[0.97rem] leading-relaxed whitespace-pre-wrap text-ink">
        {text}
      </p>
    </div>
  )
}

export function Answer({ message }: { message: AssistantMessage }) {
  const r = message.response
  const [showSteps, setShowSteps] = useState(false)

  return (
    <article className="flex gap-3">
      <Avatar />
      <div className="min-w-0 flex-1">
        <AnswerBody answer={r.answer} citations={r.citations} messageId={message.id} />
        <SourceList citations={r.citations} messageId={message.id} />

        <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-graphite">
          <span className={`font-medium ${SOURCE_STYLE[r.source_used]}`}>{SOURCE_LABEL[r.source_used]}</span>
          {r.judge?.passed && (
            <span className="text-pine" title={r.judge.reason || undefined}>
              ✓ Judge: grounded {r.judge.groundedness}/5 · relevant {r.judge.relevance}/5
            </span>
          )}
          {r.latency_ms > 0 && <span>{(r.latency_ms / 1000).toFixed(1)} s</span>}
          {r.trace.length > 0 && (
            <button
              type="button"
              aria-expanded={showSteps}
              onClick={() => setShowSteps((v) => !v)}
              className="underline-offset-2 hover:text-ink hover:underline"
            >
              {showSteps ? 'Hide steps' : 'How Mogo found this'}
            </button>
          )}
        </div>
        {showSteps && (
          <div className="mt-3 max-w-xl rounded-2xl border border-rule bg-panel px-4 py-3.5">
            <RouteLine trace={r.trace} />
          </div>
        )}
      </div>
    </article>
  )
}

/** Shown while Mogo is working on an answer. */
export function Thinking({ seconds, onStop }: { seconds: number; onStop: () => void }) {
  return (
    <div className="flex gap-3" role="status" aria-live="polite">
      <Avatar />
      <div className="flex items-center gap-3 pt-1.5">
        <span className="flex gap-1" aria-hidden>
          {[0, 1, 2].map((i) => (
            <span key={i} className="thinking-dot size-1.5 rounded-full bg-graphite" style={{ animationDelay: `${i * 0.15}s` }} />
          ))}
        </span>
        <span className="text-sm text-graphite">
          Searching your company docs{seconds > 2 ? `… ${seconds} s` : '…'}
        </span>
        <button type="button" onClick={onStop} className="text-xs text-graphite underline underline-offset-2 hover:text-ink">
          Stop
        </button>
      </div>
    </div>
  )
}
