import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import * as api from '../../services/api'
import type { TokenResponse, User } from '../../types/auth'
import type { ChatTurnResponse } from '../../types/chat'
import { ChatPage } from './ChatPage'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), listSessions: vi.fn(), askQuestion: vi.fn() }
})

// jsdom has no scrollIntoView
Element.prototype.scrollIntoView = vi.fn()

function sessionFor(user: Partial<User>): TokenResponse {
  return {
    access_token: 'token',
    token_type: 'bearer',
    expires_in: 900,
    user: {
      id: 'u1',
      name: 'Demo Visitor',
      email: 'demo@example.com',
      role: 'EMPLOYEE',
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
      last_login_at: null,
      workspace_id: 'w1',
      workspace_name: 'Demo',
      ...user,
    },
  }
}

function answer(questionsLeft: number | null): ChatTurnResponse {
  return {
    answer: 'Restart the VPN client.',
    source_used: 'private_kb',
    citations: [],
    trace: [],
    grounded: 'grounded',
    judge: null,
    rewrites: 0,
    latency_ms: 10,
    session_id: 's1',
    user_message_id: 'm1',
    assistant_message_id: `a${Math.random()}`,
    questions_left: questionsLeft,
  }
}

function renderChat() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <ChatPage />
      </AuthProvider>
    </MemoryRouter>,
  )
}

async function askVia(text: string) {
  await userEvent.type(screen.getByRole('textbox'), text)
  await userEvent.keyboard('{Enter}')
}

beforeEach(() => {
  vi.mocked(api.listSessions).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 30 })
  vi.mocked(api.askQuestion).mockReset()
})

describe('demo accounts', () => {
  it('shows how many questions are left and counts down', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({ question_limit: 4, questions_left: 4 }))
    vi.mocked(api.askQuestion).mockResolvedValue(answer(3))
    renderChat()
    expect(await screen.findByText('Demo: 4 of 4 questions left')).toBeInTheDocument()
    await askVia('How do I reset VPN?')
    expect(await screen.findByText('Demo: 3 of 4 questions left')).toBeInTheDocument()
  })

  it('locks the chat box when the last question is used', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({ question_limit: 4, questions_left: 1 }))
    vi.mocked(api.askQuestion).mockResolvedValue(answer(0))
    renderChat()
    await screen.findByText('Demo: 1 of 4 questions left')
    await askVia('Last question')
    expect(await screen.findByText("You've used all 4 demo questions.")).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Contact us' })).toHaveAttribute('href', '/contact')
    expect(screen.getByRole('textbox')).toBeDisabled()
  })

  it('starts locked when the allowance was already used up', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({ question_limit: 4, questions_left: 0 }))
    renderChat()
    expect(await screen.findByText("You've used all 4 demo questions.")).toBeInTheDocument()
    expect(screen.getByRole('textbox')).toBeDisabled()
  })

  it('locks instead of showing an error when the server says the allowance is gone', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({ question_limit: 4, questions_left: 2 }))
    vi.mocked(api.askQuestion).mockRejectedValue(new api.ApiError("You've used all your demo questions.", 403))
    renderChat()
    await screen.findByText('Demo: 2 of 4 questions left')
    await askVia('Another one')
    expect(await screen.findByText("You've used all 4 demo questions.")).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })
})

it('shows no demo banner for normal accounts', async () => {
  vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({}))
  renderChat()
  await screen.findByRole('textbox')
  expect(screen.queryByText(/questions left/)).not.toBeInTheDocument()
})

describe('demo start screen', () => {
  it('points the demo visitor to upload first, with an Upload button in the sidebar', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(
      sessionFor({ role: 'ADMIN', is_demo: true, question_limit: 4, questions_left: 4 }),
    )
    renderChat()
    expect(await screen.findByRole('link', { name: 'Upload a document to start' })).toHaveAttribute(
      'href',
      '/admin/upload',
    )
    expect(screen.getByRole('link', { name: 'Upload documents' })).toHaveAttribute('href', '/admin/upload')
    expect(screen.queryByRole('link', { name: 'Admin panel →' })).not.toBeInTheDocument()
  })

  it('keeps the normal screen and Admin panel link for real admins', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(sessionFor({ role: 'ADMIN' }))
    renderChat()
    expect(await screen.findByRole('link', { name: 'Admin panel →' })).toHaveAttribute('href', '/admin')
    expect(screen.queryByRole('link', { name: 'Upload a document to start' })).not.toBeInTheDocument()
  })
})
