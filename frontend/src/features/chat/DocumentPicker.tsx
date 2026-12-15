import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { ApiError, listChatDocuments, type ChatDocument } from '../../services/api'

interface Props {
  selected: string[]
  onChange: (ids: string[]) => void
  /** Admins (and the demo) may upload: offer a link to the Upload page. */
  canUpload: boolean
  disabled?: boolean
}

/**
 * "Search in: All documents ▾" above the chat box. Picking documents limits the answer to them
 * (Mogo then won't fall back to the web). Nothing picked = search every company document.
 */
export function DocumentPicker({ selected, onChange, canUpload, disabled = false }: Props) {
  const [open, setOpen] = useState(false)
  const [docs, setDocs] = useState<ChatDocument[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const boxRef = useRef<HTMLDivElement>(null)

  // Load the list each time the picker opens, so new uploads show up.
  useEffect(() => {
    if (!open) return
    let stale = false
    listChatDocuments()
      .then((list) => {
        if (stale) return
        setDocs(list)
        setError(null)
        const ids = new Set(list.map((d) => d.id))
        if (selected.some((id) => !ids.has(id))) onChange(selected.filter((id) => ids.has(id))) // forget deleted ones
      })
      .catch((err) => !stale && setError(err instanceof ApiError ? err.message : "Couldn't load the documents."))
    return () => {
      stale = true
    }
    // Runs only when the picker opens (selected/onChange are read at that moment on purpose).
  }, [open])

  // Close when clicking outside.
  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [open])

  const names = new Map((docs ?? []).map((d) => [d.id, d.title]))
  const label =
    selected.length === 0
      ? 'All documents'
      : selected.length === 1
        ? (names.get(selected[0]) ?? '1 document')
        : `${selected.length} documents`

  function toggle(id: string) {
    onChange(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id])
  }

  return (
    <div ref={boxRef} className="relative mb-2 flex items-center gap-2 text-xs">
      <span className="text-graphite">Search in:</span>
      <button
        type="button"
        disabled={disabled}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="max-w-[18rem] truncate rounded-full border border-rule px-3 py-1 font-semibold text-ink hover:bg-white/5 disabled:opacity-50"
      >
        {label} ▾
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Choose documents"
          className="absolute bottom-full left-0 z-30 mb-2 w-80 max-w-[90vw] rounded-2xl border border-rule bg-panel p-3 shadow-xl"
        >
          <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-white/5">
            <input type="radio" checked={selected.length === 0} onChange={() => onChange([])} />
            <span className="font-semibold">All documents</span>
          </label>
          <div className="my-2 border-t border-rule" />
          {error && <p className="px-2 py-1 text-signal">{error}</p>}
          {!docs && !error && <p className="px-2 py-1 text-graphite">Loading…</p>}
          {docs && docs.length === 0 && <p className="px-2 py-1 text-graphite">No searchable documents yet.</p>}
          {docs && docs.length > 0 && (
            <ul className="max-h-60 overflow-y-auto">
              {docs.map((d) => (
                <li key={d.id}>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-white/5">
                    <input type="checkbox" checked={selected.includes(d.id)} onChange={() => toggle(d.id)} />
                    <span className="truncate">{d.title}</span>
                  </label>
                </li>
              ))}
            </ul>
          )}
          {selected.length > 0 && (
            <p className="mt-2 px-2 text-graphite">Answers will only use the chosen documents.</p>
          )}
          {canUpload && (
            <>
              <div className="my-2 border-t border-rule" />
              <Link to="/admin/upload" className="block rounded-lg px-2 py-1.5 font-semibold hover:bg-white/5">
                + Upload a document →
              </Link>
            </>
          )}
        </div>
      )}
    </div>
  )
}
