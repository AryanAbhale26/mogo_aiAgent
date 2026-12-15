import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import * as api from '../../services/api'
import type { Role, TokenResponse } from '../../types/auth'
import type { ChatTurnResponse } from '../../types/chat'
import { ChatPage } from './ChatPage'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), listSessions: vi.fn(), askQuestion: vi.fn(), listChatDocuments: vi.fn() }
})

Element.prototype.scrollIntoView = vi.fn()

function session(role: Role): TokenResponse {
  return {
    access_token: 't',
    token_type: 'bearer',
    expires_in: 900,
    user: {
      id: 'u1',
      name: 'Asha',
      email: 'asha@example.com',
      role,
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
      last_login_at: null,
      workspace_id: 'w1',
      workspace_name: 'Acme',
    },
  }
}

const answer: ChatTurnResponse = {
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
  assistant_message_id: 'a1',
}

function renderChat(role: Role = 'EMPLOYEE') {
  vi.mocked(api.refreshSession).mockResolvedValue(session(role))
  return render(
    <MemoryRouter>
      <AuthProvider>
        <ChatPage />
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.mocked(api.listSessions).mockResolvedValue({ items: [], total: 0, page: 1, page_size: 50 })
  vi.mocked(api.askQuestion).mockReset().mockResolvedValue(answer)
  vi.mocked(api.listChatDocuments).mockResolvedValue([
    { id: 'd1', title: 'Leave policy 2026' },
    { id: 'd2', title: 'VPN setup guide' },
  ])
})

describe('choosing documents in the chat', () => {
  it('searches all documents by default', async () => {
    renderChat()
    expect(await screen.findByRole('button', { name: 'All documents ▾' })).toBeInTheDocument()
    await userEvent.type(screen.getByRole('textbox'), 'How do I connect?{Enter}')
    expect(api.askQuestion).toHaveBeenCalledWith('How do I connect?', null, expect.anything(), [])
  })

  it('lists documents by name and sends only the chosen ones', async () => {
    renderChat()
    await userEvent.click(await screen.findByRole('button', { name: 'All documents ▾' }))
    const picker = await screen.findByRole('dialog', { name: 'Choose documents' })
    await userEvent.click(within(picker).getByRole('checkbox', { name: 'VPN setup guide' }))
    expect(screen.getByRole('button', { name: 'VPN setup guide ▾' })).toBeInTheDocument()
    expect(within(picker).getByText('Answers will only use the chosen documents.')).toBeInTheDocument()

    await userEvent.type(screen.getByRole('textbox'), 'How do I connect?{Enter}')
    expect(api.askQuestion).toHaveBeenCalledWith('How do I connect?', null, expect.anything(), ['d2'])
  })

  it('goes back to all documents', async () => {
    renderChat()
    await userEvent.click(await screen.findByRole('button', { name: 'All documents ▾' }))
    const picker = await screen.findByRole('dialog', { name: 'Choose documents' })
    await userEvent.click(within(picker).getByRole('checkbox', { name: 'Leave policy 2026' }))
    await userEvent.click(within(picker).getByRole('checkbox', { name: 'VPN setup guide' }))
    expect(screen.getByRole('button', { name: '2 documents ▾' })).toBeInTheDocument()
    await userEvent.click(within(picker).getByRole('radio', { name: 'All documents' }))
    expect(screen.getByRole('button', { name: 'All documents ▾' })).toBeInTheDocument()
  })

  it('offers admins a link to the Upload page', async () => {
    renderChat('ADMIN')
    await userEvent.click(await screen.findByRole('button', { name: 'All documents ▾' }))
    const picker = await screen.findByRole('dialog', { name: 'Choose documents' })
    expect(within(picker).getByRole('link', { name: '+ Upload a document →' })).toHaveAttribute('href', '/admin/upload')
  })

  it('does not offer upload to employees', async () => {
    renderChat('EMPLOYEE')
    await userEvent.click(await screen.findByRole('button', { name: 'All documents ▾' }))
    const picker = await screen.findByRole('dialog', { name: 'Choose documents' })
    await within(picker).findByRole('checkbox', { name: 'VPN setup guide' })
    expect(within(picker).queryByRole('link', { name: /Upload/ })).not.toBeInTheDocument()
  })
})
