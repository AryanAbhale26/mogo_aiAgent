import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { listJobs } from '../../services/adminApi'
import { Notice, PageHeader, Pagination } from './ui'
import { ACTIVE_STATUSES, ALL_STATUSES, formatDate, STATUS_LABEL, usePolling, useResource } from './utils'
import { StageTrack } from './StageTrack'

function duration(start: string | null, end: string | null): string {
  if (!start) return '—'
  const seconds = Math.round(((end ? Date.parse(end) : Date.now()) - Date.parse(start)) / 1000)
  return seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${seconds % 60}s`
}

export function IngestionPage() {
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const load = useCallback(() => listJobs({ page, status }), [page, status])
  const { data, error, loading, reload } = useResource(load)
  const running = !!data?.items.some((j) => ACTIVE_STATUSES.includes(j.status))
  usePolling(reload, running, 2000)

  return (
    <>
      <PageHeader
        title="Ingestion monitor"
        description="Each upload, replacement or retry is a job that moves through these stages. A document is only marked indexed after Pinecone has stored every chunk."
        actions={
          <button type="button" className="btn-ghost" onClick={reload}>
            Refresh
          </button>
        }
      />
      <div className="mb-4 flex items-center gap-3">
        <select
          className="input"
          aria-label="Filter by status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value)
            setPage(1)
          }}
        >
          <option value="">All jobs</option>
          {ALL_STATUSES.filter((s) => s !== 'DELETING').map((s) => (
            <option key={s} value={s}>
              {STATUS_LABEL[s]}
            </option>
          ))}
        </select>
        {running && <span className="text-xs text-graphite">Live: updating every 2 seconds</span>}
      </div>

      {error && <Notice kind="error">{error}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}
      {data && data.items.length === 0 && (
        <p className="rounded-2xl border border-dashed border-rule px-5 py-10 text-center text-sm text-graphite">
          No ingestion jobs yet.
        </p>
      )}
      <ul className="space-y-3">
        {data?.items.map((job) => (
          <li key={job.id} className="rounded-2xl border border-rule bg-panel p-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <Link to={`/admin/documents/${job.document_id}`} className="min-w-0 truncate font-medium hover:underline">
                {job.original_filename}
              </Link>
              <span className="text-xs text-graphite">
                v{job.version_number}
                {job.retry_count > 0 && ` · retry ${job.retry_count}`} · started {formatDate(job.started_at ?? job.created_at)} ·{' '}
                {duration(job.started_at, job.completed_at)}
                {job.chunk_count ? ` · ${job.chunk_count} chunks` : ''}
              </span>
            </div>
            <div className="mt-3">
              <StageTrack status={job.status} />
            </div>
            {job.error_message && (
              <p className="mt-3 text-sm text-signal">
                <span aria-hidden>! </span>
                {job.error_message}
              </p>
            )}
          </li>
        ))}
      </ul>
      {data && <Pagination page={page} pageSize={data.page_size} total={data.total} onPage={setPage} />}
    </>
  )
}
