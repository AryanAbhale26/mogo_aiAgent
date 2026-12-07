import { useCallback, useState } from 'react'
import { listAuditLogs } from '../../services/adminApi'
import { Notice, PageHeader, Pagination } from './ui'
import { formatDate, useResource } from './utils'

const ACTIONS = [
  'auth.login_succeeded',
  'auth.login_failed',
  'auth.logout',
  'user.created',
  'user.role_changed',
  'user.deactivated',
  'user.reactivated',
  'user.updated',
  'document.uploaded',
  'document.indexed',
  'document.ingestion_failed',
  'document.retried',
  'document.replaced',
  'document.deleted',
]

function details(meta: Record<string, unknown>): string {
  return Object.entries(meta)
    .map(([k, v]) => `${k.replace(/_/g, ' ')}: ${typeof v === 'object' ? JSON.stringify(v) : String(v)}`)
    .join(' · ')
}

export function AuditLogsPage() {
  const [action, setAction] = useState('')
  const [page, setPage] = useState(1)
  const load = useCallback(() => listAuditLogs({ page, action }), [page, action])
  const { data, error, loading, reload } = useResource(load)

  return (
    <>
      <PageHeader
        title="Audit logs"
        description="Who did what, and when. Passwords and tokens are never recorded."
        actions={
          <button type="button" className="btn-ghost" onClick={reload}>
            Refresh
          </button>
        }
      />
      <div className="mb-4">
        <select
          className="input"
          aria-label="Filter by action"
          value={action}
          onChange={(e) => {
            setAction(e.target.value)
            setPage(1)
          }}
        >
          <option value="">All actions</option>
          {ACTIONS.map((a) => (
            <option key={a} value={a}>
              {a}
            </option>
          ))}
        </select>
      </div>
      {error && <Notice kind="error">{error}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}
      {data && (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-panel">
          <table className="data-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Action</th>
                <th>Who</th>
                <th>Resource</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {data.items.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-graphite">
                    Nothing recorded for this filter.
                  </td>
                </tr>
              )}
              {data.items.map((log) => (
                <tr key={log.id}>
                  <td className="whitespace-nowrap text-graphite">{formatDate(log.timestamp)}</td>
                  <td className="font-mono text-xs whitespace-nowrap">{log.action}</td>
                  <td className="whitespace-nowrap">{log.actor_email ?? 'system'}</td>
                  <td className="text-xs whitespace-nowrap text-graphite">
                    {log.resource_type}
                    {log.resource_id ? ` · ${log.resource_id.slice(-6)}` : ''}
                  </td>
                  <td className="max-w-[24rem] text-xs break-words text-graphite">{details(log.metadata)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={page} pageSize={data.page_size} total={data.total} onPage={setPage} />}
    </>
  )
}
