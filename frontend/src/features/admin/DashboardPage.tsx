import { useCallback } from 'react'
import { Link } from 'react-router'
import { getDashboard } from '../../services/adminApi'
import { Notice, PageHeader, StatusBadge } from './ui'
import { formatDate, useResource, usePolling } from './utils'

function Tile({ label, value, note }: { label: string; value: number; note?: string }) {
  return (
    <div className="rounded-2xl border border-rule bg-panel px-5 py-4">
      <p className="text-xs font-medium text-graphite">{label}</p>
      <p className="mt-1.5 text-3xl font-medium tracking-[-0.025em] text-ink tabular-nums">{value.toLocaleString()}</p>
      {note && <p className="mt-1 text-xs text-graphite">{note}</p>}
    </div>
  )
}

function describe(action: string): string {
  return action.replace(/[._]/g, ' ')
}

export function DashboardPage() {
  const load = useCallback(() => getDashboard(), [])
  const { data, error, loading, reload } = useResource(load)
  usePolling(reload, !!data && data.documents.processing > 0) // follow live progress

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Live numbers from the database. Nothing here is made up."
        actions={
          <Link to="/admin/upload" className="btn-primary">
            Upload documents
          </Link>
        }
      />
      {error && <Notice kind="error">{error}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}
      {data && (
        <>
          <section aria-label="Documents" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Tile label="Total documents" value={data.documents.total} />
            <Tile label="Indexed" value={data.documents.indexed} note="Searchable by the assistant" />
            <Tile label="Processing" value={data.documents.processing} />
            <Tile label="Failed" value={data.documents.failed} note={data.documents.failed ? 'Retry from Documents' : undefined} />
          </section>
          <section aria-label="People and ingestion" className="mt-3 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Tile label="Employees" value={data.total_employees} />
            <Tile label="Admins" value={data.total_admins} />
            <Tile label="Ingestion jobs succeeded" value={data.ingestion.succeeded} />
            <Tile label="Ingestion jobs failed" value={data.ingestion.failed} />
          </section>

          <div className="mt-8 grid gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-rule bg-panel p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold">Recent uploads</h2>
                <Link to="/admin/documents" className="text-xs text-graphite hover:text-ink">
                  All documents →
                </Link>
              </div>
              {data.recent_documents.length === 0 ? (
                <p className="text-sm text-graphite">No documents yet. Upload your first one to teach the assistant.</p>
              ) : (
                <ul className="divide-y divide-rule">
                  {data.recent_documents.map((d) => (
                    <li key={d.id} className="flex items-center justify-between gap-3 py-2.5">
                      <Link to={`/admin/documents/${d.id}`} className="min-w-0 truncate text-sm hover:underline">
                        {d.original_filename}
                      </Link>
                      <StatusBadge status={d.status} />
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="rounded-2xl border border-rule bg-panel p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold">Recent activity</h2>
                <Link to="/admin/audit" className="text-xs text-graphite hover:text-ink">
                  Audit logs →
                </Link>
              </div>
              {data.recent_activity.length === 0 ? (
                <p className="text-sm text-graphite">No activity recorded yet.</p>
              ) : (
                <ul className="divide-y divide-rule">
                  {data.recent_activity.map((a) => (
                    <li key={a.id} className="flex items-baseline justify-between gap-3 py-2.5 text-sm">
                      <span className="min-w-0">
                        <span className="font-medium capitalize">{describe(a.action)}</span>
                        <span className="text-graphite"> · {a.actor_email ?? 'system'}</span>
                      </span>
                      <span className="shrink-0 text-xs text-graphite">{formatDate(a.timestamp)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </>
  )
}
