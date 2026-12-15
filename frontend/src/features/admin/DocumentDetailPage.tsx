import { useCallback, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import {
  deleteDocument,
  downloadDocument,
  getDocument,
  renameDocument,
  replaceDocument,
  retryDocument,
} from '../../services/adminApi'
import { Notice, PageHeader, StatusBadge } from './ui'
import { ACTIVE_STATUSES, errorText, formatBytes, formatDate, usePolling, useResource, userLabel } from './utils'
import { StageTrack } from './StageTrack'

export function DocumentDetailPage() {
  const { documentId = '' } = useParams()
  const navigate = useNavigate()
  const replaceRef = useRef<HTMLInputElement>(null)
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [renaming, setRenaming] = useState<string | null>(null) // the name being typed, or null

  const load = useCallback(() => getDocument(documentId), [documentId])
  const { data: doc, error, loading, reload } = useResource(load)
  const processing = !!doc && ACTIVE_STATUSES.includes(doc.status)
  usePolling(reload, processing, 2000)

  async function act(action: () => Promise<unknown>, success: string) {
    setBusy(true)
    setMessage(null)
    try {
      await action()
      setMessage({ kind: 'success', text: success })
      reload()
    } catch (err) {
      setMessage({ kind: 'error', text: errorText(err) })
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <p className="text-sm text-graphite">Loading…</p>
  if (error || !doc)
    return (
      <>
        <Notice kind="error">{error ?? 'Document not found.'}</Notice>
        <Link to="/admin/documents" className="btn-ghost mt-4">
          ← Back to documents
        </Link>
      </>
    )

  const facts: [string, string][] = [
    ['Uploaded by', `${userLabel(doc.uploaded_by)}${doc.uploaded_by.email ? ` (${doc.uploaded_by.email})` : ''}`],
    ['Uploaded', formatDate(doc.created_at)],
    ['Last change', formatDate(doc.updated_at)],
    ['Type', doc.mime_type],
    ['Size', formatBytes(doc.file_size)],
    ['Pages', doc.page_count ? String(doc.page_count) : '—'],
    ['Chunks', doc.chunk_count ? String(doc.chunk_count) : '—'],
    ['Current version', `v${doc.current_version}`],
    ['Searchable version', doc.indexed_version ? `v${doc.indexed_version}` : 'None yet'],
    ['SHA-256', doc.checksum],
  ]

  return (
    <>
      <Link to="/admin/documents" className="text-sm text-graphite hover:text-ink">
        ← Documents
      </Link>
      <div className="mt-3">
        <PageHeader
          title={doc.title}
          description={`File: ${doc.original_filename}`}
          actions={
            <>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => setRenaming(doc.title)}>
                Rename
              </button>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => void act(() => downloadDocument(doc.id, doc.original_filename), 'Download started.')}>
                Download
              </button>
              {doc.status === 'FAILED' && (
                <button type="button" className="btn-primary" disabled={busy} onClick={() => void act(() => retryDocument(doc.id), 'Retry started.')}>
                  Retry ingestion
                </button>
              )}
              <button type="button" className="btn-ghost" disabled={busy || processing} onClick={() => replaceRef.current?.click()}>
                Replace file
              </button>
              <button type="button" className="btn-ghost !text-signal" disabled={busy || processing} onClick={() => setConfirmDelete(true)}>
                Delete
              </button>
              <input
                ref={replaceRef}
                type="file"
                accept=".pdf,.docx,.txt"
                className="sr-only"
                aria-label="Choose a replacement file"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  e.target.value = ''
                  if (file) void act(() => replaceDocument(doc.id, file), `Uploaded ${file.name} as version ${doc.current_version + 1}. The current version stays searchable until it is indexed.`)
                }}
              />
            </>
          }
        />
      </div>

      {renaming !== null && (
        <form
          className="mb-5 flex flex-wrap items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            void act(() => renameDocument(doc.id, renaming.trim()), 'Renamed.').then(() => setRenaming(null))
          }}
        >
          <input
            className="input w-full max-w-md"
            aria-label="New document name"
            value={renaming}
            maxLength={120}
            autoFocus
            onChange={(e) => setRenaming(e.target.value)}
          />
          <button type="submit" className="btn-primary" disabled={busy || !renaming.trim()}>
            Save name
          </button>
          <button type="button" className="btn-ghost" onClick={() => setRenaming(null)}>
            Cancel
          </button>
        </form>
      )}
      {confirmDelete && (
        <div role="alertdialog" aria-label="Confirm delete" className="mb-5 rounded-2xl border border-signal/40 bg-signal-soft px-5 py-4">
          <p className="text-sm font-semibold text-signal">Delete “{doc.title}” and all {doc.current_version} version(s)?</p>
          <p className="mt-1 text-sm text-ink/80">
            The assistant will stop using it, its vectors are removed from Pinecone and the stored files are deleted. This can't be undone.
          </p>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              className="btn-danger"
              disabled={busy}
              onClick={async () => {
                setBusy(true)
                try {
                  await deleteDocument(doc.id)
                  navigate('/admin/documents', { replace: true })
                } catch (err) {
                  setMessage({ kind: 'error', text: errorText(err) })
                  setConfirmDelete(false)
                  setBusy(false)
                }
              }}
            >
              {busy ? 'Deleting…' : 'Delete permanently'}
            </button>
            <button type="button" className="btn-ghost" onClick={() => setConfirmDelete(false)}>
              Keep it
            </button>
          </div>
        </div>
      )}

      {message && (
        <div className="mb-5">
          <Notice kind={message.kind}>{message.text}</Notice>
        </div>
      )}

      <section className="rounded-2xl border border-rule bg-panel p-5">
        <div className="flex flex-wrap items-center gap-3">
          <StatusBadge status={doc.status} />
          {processing && <span className="text-xs text-graphite">Updating every 2 seconds…</span>}
        </div>
        <div className="mt-4">
          <StageTrack status={doc.status} />
        </div>
        {doc.status === 'FAILED' && doc.last_error && (
          <div className="mt-4">
            <Notice kind="error">{doc.last_error}</Notice>
          </div>
        )}
        <dl className="mt-5 grid gap-x-8 gap-y-3 text-sm sm:grid-cols-2">
          {facts.map(([label, value]) => (
            <div key={label} className="min-w-0">
              <dt className="text-xs text-graphite">{label}</dt>
              <dd className="mt-0.5 truncate" title={value}>
                {value}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="mt-6">
        <h2 className="mb-2 text-sm font-semibold">Versions</h2>
        <div className="overflow-x-auto rounded-2xl border border-rule bg-panel">
          <table className="data-table">
            <thead>
              <tr>
                <th>Version</th>
                <th>File</th>
                <th>Size</th>
                <th>Uploaded by</th>
                <th>Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {doc.versions.map((v) => (
                <tr key={v.version_number}>
                  <td className="whitespace-nowrap">
                    v{v.version_number}
                    {v.version_number === doc.indexed_version && <span className="ml-2 text-xs text-pine">✓ searchable</span>}
                  </td>
                  <td className="max-w-[16rem] truncate">{v.original_filename}</td>
                  <td className="whitespace-nowrap">{formatBytes(v.file_size)}</td>
                  <td className="whitespace-nowrap">{userLabel(v.created_by)}</td>
                  <td className="whitespace-nowrap text-graphite">{formatDate(v.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-6">
        <h2 className="mb-2 text-sm font-semibold">Ingestion history</h2>
        <div className="overflow-x-auto rounded-2xl border border-rule bg-panel">
          <table className="data-table">
            <thead>
              <tr>
                <th>Version</th>
                <th>Status</th>
                <th>Retries</th>
                <th>Started</th>
                <th>Finished</th>
                <th>Error</th>
              </tr>
            </thead>
            <tbody>
              {doc.jobs.map((j) => (
                <tr key={j.id}>
                  <td>v{j.version_number}</td>
                  <td>
                    <StatusBadge status={j.status} />
                  </td>
                  <td className="tabular-nums">{j.retry_count}</td>
                  <td className="whitespace-nowrap text-graphite">{formatDate(j.started_at)}</td>
                  <td className="whitespace-nowrap text-graphite">{formatDate(j.completed_at)}</td>
                  <td className="max-w-[20rem] text-xs text-signal">{j.error_message ?? ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
