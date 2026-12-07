import type { ChatResponse } from '../types/chat'

// Same-origin by default: the Vite dev server forwards /api to FastAPI.
const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ''

// The agent can take a while when Gemini is busy, but never wait forever.
const REQUEST_TIMEOUT_MS = 120_000

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json()
    if (typeof body?.detail === 'string') return body.detail
    if (Array.isArray(body?.detail)) return 'The question could not be sent. Check it is not empty or too long.'
  } catch {
    /* not JSON */
  }
  return `The server answered with an error (${res.status}). Try again.`
}

export async function askQuestion(question: string, signal?: AbortSignal): Promise<ChatResponse> {
  const timeout = AbortSignal.timeout(REQUEST_TIMEOUT_MS)
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout

  let res: Response
  try {
    res = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
      signal: combined,
    })
  } catch (err) {
    if (timeout.aborted) throw new ApiError('The answer took too long. Try again in a moment.', 0)
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError("Can't reach the help service. Check that the backend is running.", 0)
  }

  if (!res.ok) throw new ApiError(await readError(res), res.status)
  return (await res.json()) as ChatResponse
}
