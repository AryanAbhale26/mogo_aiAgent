import type {
  AdminSettings,
  AuditLog,
  Dashboard,
  DocumentDetail,
  DocumentItem,
  JobItem,
  NewUser,
  UploadResult,
} from '../types/admin'
import type { User } from '../types/auth'
import type { Page } from '../types/chat'
import { authed, authedResponse, JSON_HEADERS } from './api'

// Every call here is admin-only; the backend refuses anyone else with 403.
const UPLOAD_TIMEOUT_MS = 180_000

function query(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value))
  }
  const text = search.toString()
  return text ? `?${text}` : ''
}

const id = (value: string) => encodeURIComponent(value)

export const getDashboard = () => authed<Dashboard>('/api/admin/dashboard')
export const getSettings = () => authed<AdminSettings>('/api/admin/settings')

export const listDocuments = (p: { page: number; search?: string; status?: string }) =>
  authed<Page<DocumentItem>>(`/api/admin/documents${query({ page: p.page, page_size: 20, search: p.search, status: p.status })}`)

export const getDocument = (documentId: string) => authed<DocumentDetail>(`/api/admin/documents/${id(documentId)}`)

export function uploadDocuments(files: File[], titles: string[] = []) {
  const form = new FormData()
  for (const file of files) form.append('files', file) // the browser sets the multipart header
  for (const title of titles) form.append('titles', title) // one name per file, same order
  return authed<UploadResult[]>('/api/admin/documents', { method: 'POST', body: form }, { timeoutMs: UPLOAD_TIMEOUT_MS })
}

export const renameDocument = (documentId: string, title: string) =>
  authed<DocumentItem>(`/api/admin/documents/${id(documentId)}`, {
    method: 'PATCH',
    headers: JSON_HEADERS,
    body: JSON.stringify({ title }),
  })

export function replaceDocument(documentId: string, file: File) {
  const form = new FormData()
  form.append('file', file)
  return authed<DocumentItem>(
    `/api/admin/documents/${id(documentId)}/replace`,
    { method: 'POST', body: form },
    { timeoutMs: UPLOAD_TIMEOUT_MS },
  )
}

export const retryDocument = (documentId: string) =>
  authed<DocumentItem>(`/api/admin/documents/${id(documentId)}/retry`, { method: 'POST' })

export const deleteDocument = (documentId: string) =>
  authed<void>(`/api/admin/documents/${id(documentId)}`, { method: 'DELETE' })

/** Downloads the original file with the user's token, then hands it to the browser. */
export async function downloadDocument(documentId: string, filename: string) {
  const res = await authedResponse(`/api/admin/documents/${id(documentId)}/file`, {}, { timeoutMs: UPLOAD_TIMEOUT_MS })
  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const listJobs = (p: { page: number; status?: string }) =>
  authed<Page<JobItem>>(`/api/admin/ingestion-jobs${query({ page: p.page, page_size: 30, status: p.status })}`)

export const listUsers = (p: { page: number; search?: string; role?: string }) =>
  authed<Page<User>>(`/api/admin/users${query({ page: p.page, page_size: 20, search: p.search, role: p.role })}`)

export const createUser = (body: NewUser) =>
  authed<User>('/api/admin/users', { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body) })

export const updateUser = (userId: string, body: Partial<Pick<User, 'name' | 'role' | 'is_active'>>) =>
  authed<User>(`/api/admin/users/${id(userId)}`, { method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify(body) })

export const listAuditLogs = (p: { page: number; action?: string }) =>
  authed<Page<AuditLog>>(`/api/admin/audit-logs${query({ page: p.page, page_size: 50, action: p.action })}`)
