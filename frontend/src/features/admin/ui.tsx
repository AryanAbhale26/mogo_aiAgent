import type { ReactNode } from 'react'
import type { DocumentStatus } from '../../types/admin'
import { ACTIVE_STATUSES, STATUS_LABEL } from './utils'

/** Status always shows an icon and a word, never colour alone. */
export function StatusBadge({ status }: { status: DocumentStatus }) {
  const active = ACTIVE_STATUSES.includes(status)
  const style =
    status === 'INDEXED'
      ? 'bg-pine-soft text-pine'
      : status === 'FAILED'
        ? 'bg-signal-soft text-signal'
        : active
          ? 'bg-cobalt-soft text-cobalt'
          : 'bg-rule/60 text-graphite'
  const icon = status === 'INDEXED' ? '✓' : status === 'FAILED' ? '!' : active ? '' : '–'
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${style}`}>
      {active ? <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-current" /> : <span aria-hidden>{icon}</span>}
      {STATUS_LABEL[status] ?? status}
    </span>
  )
}

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="font-display text-3xl leading-tight tracking-[-0.03em] text-ink">{title}</h1>
        {description && <p className="mt-1.5 max-w-[60ch] text-sm text-graphite">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  )
}

export function Pagination({ page, pageSize, total, onPage }: { page: number; pageSize: number; total: number; onPage: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize))
  if (total <= pageSize) return null
  return (
    <nav aria-label="Pages" className="mt-4 flex items-center justify-end gap-2 text-sm">
      <button type="button" className="btn-ghost" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </button>
      <span className="text-graphite">
        Page {page} of {pages}
      </span>
      <button type="button" className="btn-ghost" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next
      </button>
    </nav>
  )
}

export function Notice({ kind, children }: { kind: 'error' | 'success'; children: ReactNode }) {
  return (
    <p
      role={kind === 'error' ? 'alert' : 'status'}
      className={`rounded-lg px-4 py-2.5 text-sm font-medium ${kind === 'error' ? 'bg-signal-soft text-signal' : 'bg-pine-soft text-pine'}`}
    >
      {children}
    </p>
  )
}

