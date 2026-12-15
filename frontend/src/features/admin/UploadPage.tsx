import { useRef, useState, type DragEvent } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { uploadDocuments } from '../../services/adminApi'
import type { UploadResult } from '../../types/admin'
import { Notice, PageHeader } from './ui'
import { errorText, formatBytes } from './utils'

const ACCEPT = ['.pdf', '.docx', '.txt']
const MAX_FILES = 10
const MAX_MB = 20

function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot >= 0 ? name.slice(dot).toLowerCase() : ''
}

export function UploadPage() {
  const { user } = useAuth()
  const inputRef = useRef<HTMLInputElement>(null)
  const [files, setFiles] = useState<File[]>([])
  // The name people will see for each file, keyed by file. Starts as the file name without extension.
  const [names, setNames] = useState<Record<string, string>>({})
  const keyOf = (f: File) => `${f.name}-${f.size}`
  const nameOf = (f: File) => names[keyOf(f)] ?? f.name.replace(/\.[^.]+$/, '')
  const missingName = files.some((f) => !nameOf(f).trim())
  const [problems, setProblems] = useState<string[]>([])
  const [results, setResults] = useState<UploadResult[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)

  function add(list: FileList | null) {
    if (!list) return
    const next = [...files]
    const issues: string[] = []
    for (const file of Array.from(list)) {
      // Quick checks for a friendly message; the server checks everything again.
      if (!ACCEPT.includes(extensionOf(file.name))) issues.push(`${file.name}: only PDF, DOCX and TXT files are supported.`)
      else if (file.size > MAX_MB * 1024 * 1024) issues.push(`${file.name}: larger than ${MAX_MB} MB.`)
      else if (!next.some((f) => f.name === file.name && f.size === file.size)) next.push(file)
    }
    if (next.length > MAX_FILES) issues.push(`Upload at most ${MAX_FILES} files at a time.`)
    setFiles(next.slice(0, MAX_FILES))
    setProblems(issues)
    setResults(null)
  }

  function onDrop(e: DragEvent) {
    e.preventDefault()
    setDragging(false)
    add(e.dataTransfer.files)
  }

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      setResults(await uploadDocuments(files, files.map((f) => nameOf(f).trim())))
      setFiles([])
      setNames({})
    } catch (err) {
      setError(errorText(err, 'The upload failed. Try again.'))
    } finally {
      setBusy(false)
    }
  }

  const accepted = results?.filter((r) => r.document) ?? []
  const rejected = results?.filter((r) => r.error) ?? []

  return (
    <>
      <PageHeader
        title="Upload documents"
        description={
          user?.is_demo
            ? 'Demo: upload up to 2 PDF, DOCX or TXT files of 5 MB each, then ask Mogo about them in the chat.'
            : 'PDF, DOCX or TXT, up to 20 MB each and 10 at a time. Processing continues in the background after upload.'
        }
      />

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors ${dragging ? 'border-ink bg-white/5' : 'border-rule bg-panel'}`}
      >
        <p className="text-base font-medium">Drag files here</p>
        <p className="mt-1 text-sm text-graphite">or</p>
        <button type="button" className="btn-ghost mt-3" onClick={() => inputRef.current?.click()}>
          Choose files
        </button>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept={ACCEPT.join(',')}
          className="sr-only"
          aria-label="Choose files to upload"
          onChange={(e) => {
            add(e.target.files)
            e.target.value = ''
          }}
        />
      </div>

      {problems.length > 0 && (
        <div className="mt-4 space-y-2">
          {problems.map((p) => (
            <Notice key={p} kind="error">
              {p}
            </Notice>
          ))}
        </div>
      )}

      {files.length > 0 && (
        <section className="mt-6">
          <h2 className="mb-1 text-sm font-semibold">Ready to upload ({files.length})</h2>
          <p className="mb-2 text-xs text-graphite">
            Give each document a clear name that says what's inside (for example “VPN setup guide 2026”). People pick
            documents by this name in the chat, and answers show it as the source.
          </p>
          <ul className="divide-y divide-rule rounded-2xl border border-rule bg-panel">
            {files.map((f) => (
              <li key={keyOf(f)} className="flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-sm">
                <label className="flex min-w-0 flex-1 flex-col gap-1">
                  <span className="sr-only">Document name for {f.name}</span>
                  <input
                    className="input w-full"
                    value={nameOf(f)}
                    maxLength={120}
                    placeholder="Document name"
                    aria-label={`Document name for ${f.name}`}
                    onChange={(e) => setNames({ ...names, [keyOf(f)]: e.target.value })}
                  />
                  <span className="truncate text-xs text-graphite">{f.name}</span>
                </label>
                <span className="flex shrink-0 items-center gap-3 text-graphite">
                  {formatBytes(f.size)}
                  <button
                    type="button"
                    className="text-xs hover:text-ink"
                    aria-label={`Remove ${f.name}`}
                    onClick={() => setFiles(files.filter((x) => x !== f))}
                  >
                    Remove
                  </button>
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex justify-end">
            {missingName && <p className="mr-auto self-center text-xs text-signal">Every document needs a name.</p>}
            <button type="button" className="btn-primary" disabled={busy || missingName} onClick={() => void submit()}>
              {busy ? 'Uploading…' : `Upload ${files.length} ${files.length === 1 ? 'file' : 'files'}`}
            </button>
          </div>
        </section>
      )}

      {error && (
        <div className="mt-4">
          <Notice kind="error">{error}</Notice>
        </div>
      )}

      {results && (
        <section className="mt-6 space-y-2" aria-live="polite">
          {accepted.length > 0 && (
            <Notice kind="success">
              {accepted.length} {accepted.length === 1 ? 'file is' : 'files are'} uploaded and being processed.{' '}
              <Link to="/admin/ingestion" className="underline">
                Follow progress in the ingestion monitor
              </Link>
              .
              {user?.is_demo && (
                <>
                  {' '}
                  It's ready in about a minute, then{' '}
                  <Link to="/portal" className="font-semibold underline">
                    ask about it in the chat →
                  </Link>
                </>
              )}
            </Notice>
          )}
          {rejected.map((r) => (
            <Notice key={r.filename} kind="error">
              {r.error}
            </Notice>
          ))}
        </section>
      )}
    </>
  )
}
