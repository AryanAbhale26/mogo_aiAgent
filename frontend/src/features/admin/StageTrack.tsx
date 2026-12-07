import type { DocumentStatus } from '../../types/admin'
import { STATUS_LABEL } from './utils'

const STAGES: DocumentStatus[] = [
  'UPLOADED',
  'VALIDATING',
  'PROCESSING',
  'EXTRACTING_TEXT',
  'CHUNKING',
  'GENERATING_EMBEDDINGS',
  'INDEXING',
  'INDEXED',
]

/**
 * The pipeline as a row of steps: done steps get a tick, the current one a dot.
 * For a failed job we don't claim any step as done; the error message says what went wrong.
 */
export function StageTrack({ status }: { status: DocumentStatus }) {
  const current = status === 'RETRYING' ? 0 : STAGES.indexOf(status)
  const failed = status === 'FAILED'
  return (
    <ol className="flex flex-wrap items-center gap-x-1 gap-y-2" aria-label={`Stage: ${STATUS_LABEL[status]}`}>
      {STAGES.map((stage, i) => {
        const done = !failed && current >= 0 && (i < current || status === 'INDEXED')
        const now = !failed && i === current && status !== 'INDEXED'
        return (
          <li key={stage} className="flex items-center gap-1">
            <span
              className={`rounded-full px-2 py-0.5 text-[11px] font-medium whitespace-nowrap ${
                done ? 'bg-pine-soft text-pine' : now ? 'bg-cobalt-soft text-cobalt' : 'bg-white/5 text-graphite'
              }`}
            >
              {done ? '✓ ' : now ? '● ' : ''}
              {STATUS_LABEL[stage]}
            </span>
            {i < STAGES.length - 1 && <span aria-hidden className="h-px w-2 bg-rule" />}
          </li>
        )
      })}
      {failed && (
        <li>
          <span className="rounded-full bg-signal-soft px-2 py-0.5 text-[11px] font-semibold text-signal">! Failed</span>
        </li>
      )}
    </ol>
  )
}
