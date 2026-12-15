import type { TokenResponse } from '../types/auth'
import type { ChatTurnResponse, Page, SessionDetail, SessionOut } from '../types/chat'

// Same-origin by default: the Vite dev server forwards /api to FastAPI.
// Where the backend lives. Empty = same site (local dev proxy, docker compose, Kubernetes ingress).
// On Vercel set VITE_API_BASE_URL to the backend's address, e.g. https://mogo-backend.onrender.com
const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

// The agent can take a while when Gemini is busy, but never wait forever.
const CHAT_TIMEOUT_MS = 120_000
const DEFAULT_TIMEOUT_MS = 20_000

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/*
 * Sign-in model:
 * - The short-lived access token is kept only in memory (never localStorage),
 *   so other scripts on the page can't pick it up from storage.
 * - The long-lived refresh token is an httpOnly cookie set by the backend; the
 *   browser sends it to /api/auth automatically and JavaScript can't read it.
 * - When a request gets 401, we refresh once and retry. If that fails, the
 *   app is told the session is over and shows the sign-in page.
 */
let accessToken: string | null = null
// The company the super admin is working inside (sent as X-Workspace-Id). Ignored by the server for others.
let activeCompany: string | null = null
let onSessionLost: (() => void) | null = null
let refreshing: Promise<TokenResponse | null> | null = null

export function setActiveCompany(workspaceId: string | null): void {
  activeCompany = workspaceId
}

export function setSessionLostHandler(handler: (() => void) | null): void {
  onSessionLost = handler
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json()
    if (typeof body?.detail === 'string') return body.detail
    if (Array.isArray(body?.detail)) return 'Check what you entered and try again.'
  } catch {
    /* not JSON */
  }
  return `The server answered with an error (${res.status}). Try again.`
}

async function send(path: string, init: RequestInit, timeoutMs: number, signal?: AbortSignal): Promise<Response> {
  const timeout = AbortSignal.timeout(timeoutMs)
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout
  try {
    return await fetch(`${API_BASE}${path}`, { ...init, credentials: 'include', signal: combined })
  } catch (err) {
    if (timeout.aborted) throw new ApiError('Mogo took too long to answer. Try again in a moment.', 0)
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError("Can't reach Mogo. Check that the backend is running.", 0)
  }
}

/** Swap the refresh cookie for a new access token. Parallel callers share one request. */
export function refreshSession(): Promise<TokenResponse | null> {
  refreshing ??= (async () => {
    try {
      const res = await send('/api/auth/refresh', { method: 'POST' }, DEFAULT_TIMEOUT_MS)
      if (!res.ok) {
        accessToken = null
        return null
      }
      const body = (await res.json()) as TokenResponse
      accessToken = body.access_token
      return body
    } catch {
      return null
    } finally {
      refreshing = null
    }
  })()
  return refreshing
}

export interface AuthedOptions {
  timeoutMs?: number
  signal?: AbortSignal
}

/** A request that needs the user to be signed in. Returns the raw response (already checked). */
export async function authedResponse(path: string, init: RequestInit = {}, opts: AuthedOptions = {}): Promise<Response> {
  const attempt = () => {
    const headers = new Headers(init.headers)
    if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
    if (activeCompany) headers.set('X-Workspace-Id', activeCompany)
    return send(path, { ...init, headers }, opts.timeoutMs ?? DEFAULT_TIMEOUT_MS, opts.signal)
  }

  let res = await attempt()
  if (res.status === 401) {
    // A 401 means the request was refused before anything ran, so retrying is safe.
    if (await refreshSession()) res = await attempt()
    if (res.status === 401) {
      accessToken = null
      onSessionLost?.()
      throw new ApiError(await readError(res), 401)
    }
  }
  if (!res.ok) throw new ApiError(await readError(res), res.status)
  return res
}

/** Same as authedResponse, but reads the JSON body (nothing for 204). */
export async function authed<T>(path: string, init: RequestInit = {}, opts: AuthedOptions = {}): Promise<T> {
  const res = await authedResponse(path, init, opts)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const JSON_HEADERS = { 'Content-Type': 'application/json' }

export async function login(email: string, password: string): Promise<TokenResponse> {
  const res = await send(
    '/api/auth/login',
    { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify({ email, password }) },
    DEFAULT_TIMEOUT_MS,
  )
  if (!res.ok) throw new ApiError(await readError(res), res.status)
  const body = (await res.json()) as TokenResponse
  accessToken = body.access_token
  return body
}

/** Asks for a reset link by email. The answer is the same whether or not the email has an account. */
export async function forgotPassword(email: string): Promise<string> {
  const res = await send(
    '/api/auth/forgot-password',
    { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify({ email }) },
    DEFAULT_TIMEOUT_MS,
  )
  if (!res.ok) throw new ApiError(await readError(res), res.status)
  return ((await res.json()) as { detail: string }).detail
}

/** Sets a new password with the token from the reset email. */
export async function resetPassword(token: string, newPassword: string): Promise<void> {
  const res = await send(
    '/api/auth/reset-password',
    { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify({ token, new_password: newPassword }) },
    DEFAULT_TIMEOUT_MS,
  )
  if (!res.ok) throw new ApiError(await readError(res), res.status)
}

export interface DemoResetPreview {
  email: string
  question_limit: number
  questions_left: number
  documents: number
  conversations: number
}

export interface DemoResetResult {
  documents_deleted: number
  documents_kept: number
  conversations_deleted: number
  questions_left: number
}

/** What a demo reset would wipe. Only looks; changes nothing. */
export async function demoResetPreview(token: string): Promise<DemoResetPreview> {
  const res = await send(`/api/demo/reset?token=${encodeURIComponent(token)}`, { method: 'GET' }, DEFAULT_TIMEOUT_MS)
  if (!res.ok) throw new ApiError(await readError(res), res.status)
  return (await res.json()) as DemoResetPreview
}

/** Resets the demo account with the one-time token from the owner's email. */
export async function demoReset(token: string): Promise<DemoResetResult> {
  const res = await send(
    '/api/demo/reset',
    { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify({ token }) },
    60_000, // deleting documents from Pinecone can take a little while
  )
  if (!res.ok) throw new ApiError(await readError(res), res.status)
  return (await res.json()) as DemoResetResult
}

/** Ends the session on the server. Always clears the local token, even if the server can't be reached. */
export async function logout(): Promise<void> {
  const headers = new Headers()
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  accessToken = null
  try {
    await send('/api/auth/logout', { method: 'POST', headers }, DEFAULT_TIMEOUT_MS)
  } catch {
    /* signed out locally either way */
  }
}

export function askQuestion(question: string, sessionId: string | null, signal?: AbortSignal, documentIds: string[] = []) {
  return authed<ChatTurnResponse>(
    '/api/chat',
    {
      method: 'POST',
      headers: JSON_HEADERS,
      body: JSON.stringify({ question, session_id: sessionId, document_ids: documentIds }),
    },
    { timeoutMs: CHAT_TIMEOUT_MS, signal },
  )
}

export interface ChatDocument {
  id: string
  title: string
}

/** Searchable documents someone can pick in the chat. */
export function listChatDocuments() {
  return authed<ChatDocument[]>('/api/chat/documents')
}

export function listSessions() {
  return authed<Page<SessionOut>>('/api/chat/sessions?page_size=50')
}

export function getSession(id: string) {
  return authed<SessionDetail>(`/api/chat/sessions/${encodeURIComponent(id)}`)
}

export function deleteSession(id: string) {
  return authed<void>(`/api/chat/sessions/${encodeURIComponent(id)}`, { method: 'DELETE' })
}
