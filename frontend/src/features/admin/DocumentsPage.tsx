import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { deleteDocument, listDocuments } from '../../services/adminApi'
import type { DocumentItem } from '../../types/admin'
import { Notice, PageHeader, Pagination, StatusBadge } from './ui'
import {
  ACTIVE_STATUSES,
  ALL_STATUSES,
  errorText,
  formatBytes,
  formatDate,
  STATUS_LABEL,
  useDebounced,
  usePolling,
  useResource,
  userLabel,
} from './utils'

export function DocumentsPage() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const term = useDebounced(search)

  const load = useCallback(() => listDocuments({ page, search: term, status }), [page, term, status])
  const { data, error, loading, reload } = useResource(load)
  usePolling(reload, !!data?.items.some((d) => ACTIVE_STATUSES.includes(d.status)))

  const { user } = useAuth()
  const [confirming, setConfirming] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  // The demo account may only delete what it uploaded; everyone else here is an admin.
  const canDelete = (d: DocumentItem) => !user?.is_demo || d.uploaded_by.id === user.id

  async function remove(d: DocumentItem) {
    setDeleting(d.id)
    setDeleteError(null)
    try {
      await deleteDocument(d.id)
      setConfirming(null)
      reload()
    } catch (err) {
      setDeleteError(errorText(err))
    } finally {
      setDeleting(null)
    }
  }

  return (
    <>
      <PageHeader
        title="Documents"
        description="Everything the assistant can answer from. Only indexed documents are searched."
        actions={
          <Link to="/admin/upload" className="btn-primary">
            Upload documents
          </Link>
        }
      />
      <div className="mb-4 flex flex-wrap gap-3">
        <input
          type="search"
          className="input w-full max-w-xs"
          placeholder="Search by file name"
          aria-label="Search documents"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
        />
        <select
          className="input"
          aria-label="Filter by status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value)
            setPage(1)
          }}
        >
          <option value="">All statuses</option>
          {ALL_STATUSES.map((s) => (
            <option key={s} value={s}>
              {STATUS_LABEL[s]}
            </option>
          ))}
        </select>
      </div>

      {error && <Notice kind="error">{error}</Notice>}
      {deleteError && <Notice kind="error">{deleteError}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}
      {data && data.items.length === 0 && (
        <p className="rounded-2xl border border-dashed border-rule px-5 py-10 text-center text-sm text-graphite">
          {term || status ? 'No documents match these filters.' : 'No documents yet. Upload PDF, DOCX or TXT files to get started.'}
        </p>
      )}
      {data && data.items.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-rule bg-panel">
          <table className="data-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Status</th>
                <th>Version</th>
                <th>Chunks</th>
                <th>Size</th>
                <th>Uploaded by</th>
                <th>Uploaded</th>
                <th>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((d) => (
                <tr key={d.id}>
                  <td className="max-w-[18rem]">
                    <Link to={`/admin/documents/${d.id}`} className="block truncate font-medium hover:underline">
                      {d.title}
                    </Link>
                    <span className="block truncate text-xs text-graphite">{d.original_filename}</span>
                    {d.status === 'FAILED' && d.last_error && (
                      <span className="mt-0.5 block truncate text-xs text-signal">{d.last_error}</span>
                    )}
                  </td>
                  <td>
                    <StatusBadge status={d.status} />
                  </td>
                  <td className="tabular-nums">v{d.current_version}</td>
                  <td className="tabular-nums">{d.chunk_count ?? '—'}</td>
                  <td className="tabular-nums whitespace-nowrap">{formatBytes(d.file_size)}</td>
                  <td className="whitespace-nowrap">{userLabel(d.uploaded_by)}</td>
                  <td className="whitespace-nowrap text-graphite">{formatDate(d.created_at)}</td>
                  <td className="whitespace-nowrap text-right">
                    {canDelete(d) &&
                      (confirming === d.id ? (
                        <span className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            className="btn-ghost !px-3 !py-1 !text-signal"
                            disabled={deleting === d.id}
                            onClick={() => void remove(d)}
                          >
                            {deleting === d.id ? 'Deleting…' : 'Confirm delete'}
                          </button>
                          <button type="button" className="btn-ghost !px-3 !py-1" onClick={() => setConfirming(null)}>
                            Cancel
                          </button>
                        </span>
                      ) : (
                        <button
                          type="button"
                          className="btn-ghost !px-3 !py-1 !text-signal"
                          aria-label={`Delete ${d.title}`}
                          disabled={ACTIVE_STATUSES.includes(d.status)}
                          title={ACTIVE_STATUSES.includes(d.status) ? 'Wait until processing finishes' : undefined}
                          onClick={() => setConfirming(d.id)}
                        >
                          Delete
                        </button>
                      ))}
                  </td>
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
