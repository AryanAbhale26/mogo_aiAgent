import type { AssistantMessage, SourceUsed } from '../../types/chat'
import { AnswerBody } from './AnswerBody'
import { SOURCE_LABEL } from './route'
import { RouteLine } from './RouteLine'
import { SourceList } from './SourceList'

const SOURCE_STYLE: Record<SourceUsed, string> = {
  private_kb: 'bg-pine-soft text-pine',
  web_search: 'bg-cobalt-soft text-cobalt',
  direct: 'bg-rule/60 text-graphite',
  blocked: 'bg-signal-soft text-signal',
  insufficient_evidence: 'bg-signal-soft text-signal',
}

export function Question({ text }: { text: string }) {
  return <h2 className="max-w-[68ch] text-xl leading-snug font-bold text-ink whitespace-pre-wrap">{text}</h2>
}

export function Answer({ message, animate }: { message: AssistantMessage; animate: boolean }) {
  const r = message.response
  return (
    <article className="mt-4">
      <div className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${SOURCE_STYLE[r.source_used]}`}>
          {SOURCE_LABEL[r.source_used]}
        </span>
        <span className="text-xs text-graphite">{(r.latency_ms / 1000).toFixed(1)} s</span>
      </div>
      <RouteLine trace={r.trace} animate={animate} />
      <div className="mt-5">
        <AnswerBody answer={r.answer} citations={r.citations} messageId={message.id} />
      </div>
      <SourceList citations={r.citations} messageId={message.id} />
    </article>
  )
}
