import type { TraceStep } from '../../types/chat'
import { type Line, toStations } from './route'

const LINE_COLOR: Record<Line, string> = {
  check: 'var(--color-graphite)',
  company: 'var(--color-pine)',
  web: 'var(--color-cobalt)',
  direct: 'var(--color-graphite)',
  stop: 'var(--color-signal)',
}

/** The path the agent took, drawn like a transit line. Each station is one step of the trace. */
export function RouteLine({ trace, animate = true }: { trace: TraceStep[]; animate?: boolean }) {
  const stations = toStations(trace)
  if (stations.length === 0) return null

  return (
    <div className="-mx-1 overflow-x-auto pb-1">
      <ol
        aria-label="Steps the assistant took"
        className={`flex min-w-max items-start px-1 ${animate ? 'route-draw' : ''}`}
      >
        {stations.map((station, i) => {
          const color = LINE_COLOR[station.line]
          const next = stations[i + 1]
          return (
            <li key={station.key} className="relative flex w-28 shrink-0 flex-col">
              <div className="flex h-4 items-center">
                <span
                  aria-hidden
                  className="relative z-10 block size-3.5 shrink-0 rounded-full border-[3px]"
                  style={{ borderColor: color, background: station.failed ? 'var(--color-paper)' : color }}
                />
                {next && (
                  <span
                    aria-hidden
                    className="h-[3px] flex-1"
                    style={{ background: LINE_COLOR[next.line] }}
                  />
                )}
              </div>
              <span className="mt-1.5 pr-3 text-[0.8rem] leading-tight font-semibold" style={{ color: station.failed ? 'var(--color-signal)' : 'var(--color-ink)' }}>
                {station.label}
              </span>
              {station.note && (
                <span className="mt-0.5 line-clamp-2 pr-3 text-[0.72rem] leading-snug text-graphite" title={station.note}>
                  {station.note}
                </span>
              )}
            </li>
          )
        })}
      </ol>
    </div>
  )
}

/** Shown while waiting: a single marker travels along an empty line. */
export function PendingRoute({ seconds }: { seconds: number }) {
  return (
    <div role="status" aria-live="polite" className="max-w-sm">
      <div className="relative h-4">
        <span className="absolute top-1/2 h-[3px] w-full -translate-y-1/2 bg-rule" />
        <span className="route-travel absolute top-0.5 size-3 rounded-full bg-pine" />
      </div>
      <p className="mt-2 text-sm text-graphite">
        Checking company docs, then the web if needed. {seconds > 0 && <span>{seconds} s</span>}
      </p>
    </div>
  )
}
