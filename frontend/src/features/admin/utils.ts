import { useCallback, useEffect, useState } from 'react'
import { ApiError } from '../../services/api'
import type { DocumentStatus } from '../../types/admin'

export function errorText(err: unknown, fallback = 'Something went wrong. Try again.'): string {
  return err instanceof ApiError ? err.message : fallback
}

/** Loads data with a memoized loader; call reload() to fetch again. Keeps old data while reloading. */
export function useResource<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | undefined>(undefined)
  const [error, setError] = useState<string | null>(null)
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let cancelled = false
    load()
      .then((value) => {
        if (cancelled) return
        setData(value)
        setError(null)
      })
      .catch((err) => !cancelled && setError(errorText(err)))
    return () => {
      cancelled = true
    }
  }, [load, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { data, error, loading: data === undefined && error === null, reload }
}

/** Calls fn every `ms` while `active` is true (used to follow ingestion progress). */
export function usePolling(fn: () => void, active: boolean, ms = 2500) {
  useEffect(() => {
    if (!active) return
    const timer = setInterval(fn, ms)
    return () => clearInterval(timer)
  }, [fn, active, ms])
}

/** Waits until typing pauses before using a search value. */
export function useDebounced<T>(value: T, ms = 300): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), ms)
    return () => clearTimeout(timer)
  }, [value, ms])
  return debounced
}

export const ACTIVE_STATUSES: DocumentStatus[] = [
  'UPLOADED',
  'RETRYING',
  'VALIDATING',
  'PROCESSING',
  'EXTRACTING_TEXT',
  'CHUNKING',
  'GENERATING_EMBEDDINGS',
  'INDEXING',
]

export const ALL_STATUSES: DocumentStatus[] = [...ACTIVE_STATUSES, 'INDEXED', 'FAILED', 'DELETING']

export const STATUS_LABEL: Record<DocumentStatus, string> = {
  UPLOADED: 'Uploaded',
  VALIDATING: 'Validating',
  PROCESSING: 'Processing',
  EXTRACTING_TEXT: 'Extracting text',
  CHUNKING: 'Chunking',
  GENERATING_EMBEDDINGS: 'Generating embeddings',
  INDEXING: 'Indexing in Pinecone',
  INDEXED: 'Indexed',
  FAILED: 'Failed',
  RETRYING: 'Retrying',
  DELETING: 'Deleting',
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function userLabel(user: { name: string | null; email: string | null; id: string }): string {
  return user.name ?? user.email ?? 'Unknown user'
}
