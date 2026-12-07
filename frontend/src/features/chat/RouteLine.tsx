import type { TraceStep } from '../../types/chat'
import { type Line, toStations } from './route'

const LINE_COLOR: Record<Line, string> = {
  check: 'var(--color-pine)', // passed checks are green, like the rest of a successful route
  company: 'var(--color-pine)',
  web: 'var(--color-cobalt)',
  direct: 'var(--color-graphite)',
  stop: 'var(--color-signal)',
}

/** The steps the assistant took, as a short vertical timeline that always fits its box. */
export function RouteLine({ trace }: { trace: TraceStep[] }) {
  const stations = toStations(trace)
  if (stations.length === 0) return null

  return (
    <ol aria-label="Steps the assistant took" className="space-y-0">
      {stations.map((station, i) => {
        const color = LINE_COLOR[station.line]
        const last = i === stations.length - 1
        return (
          <li key={station.key} className="relative flex gap-3 pb-3 last:pb-0">
            {!last && (
              <span aria-hidden className="absolute top-4 bottom-0 left-[6px] w-px" style={{ background: 'var(--color-rule)' }} />
            )}
            <span
              aria-hidden
              className="relative z-10 mt-1 block size-[13px] shrink-0 rounded-full border-2"
              style={{ borderColor: color, background: station.failed ? 'var(--color-panel)' : color }}
            />
            <div className="min-w-0 text-sm leading-snug">
              <span className={station.failed ? 'font-medium text-signal' : 'font-medium text-ink'}>{station.label}</span>
              {station.note && <span className="text-graphite"> · {station.note}</span>}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
