import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import { RequireAuth } from '../../auth/RequireAuth'
import * as api from '../../services/api'
import type { TokenResponse } from '../../types/auth'
import { LoginPage } from '../auth/LoginPage'
import { LandingPage } from './LandingPage'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), login: vi.fn(), logout: vi.fn() }
})

const session: TokenResponse = {
  access_token: 'token',
  token_type: 'bearer',
  expires_in: 900,
  user: {
    id: 'u1',
    name: 'Asha Employee',
    email: 'asha@example.com',
    role: 'EMPLOYEE',
    is_active: true,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    last_login_at: null,
    workspace_id: 'w1',
    workspace_name: 'Acme',
    is_platform_owner: false,
  },
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/portal"
            element={
              <RequireAuth>
                <p>Portal screen</p>
              </RequireAuth>
            }
          />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.mocked(api.refreshSession).mockResolvedValue(null)
  vi.mocked(api.login).mockReset()
  document.body.className = ''
})

describe('landing page', () => {
  it('shows the exact copy, four statistics and real links', async () => {
    renderAt('/')

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('IntelligenceDesigned To Evolve')
    expect(screen.getByText('Trusted by 2000+ Enterprises')).toBeInTheDocument()
    expect(
      screen.getByText(
        'Build applications that reason, adapt and collaborate using a modular AI platform designed for production.',
      ),
    ).toBeInTheDocument()

    // no IntersectionObserver in the test browser, so numbers show their final values straight away
    for (const value of ['120ms', '99.99%', '24/7', '2.4M']) expect(screen.getAllByText(value)).toHaveLength(2) // shown + screen reader
    for (const label of ['Inference Time', 'Platform Uptime', 'Autonomous Runtime', 'Context Windows'])
      expect(screen.getByText(label)).toBeInTheDocument()

    const nav = screen.getByRole('navigation', { name: 'Main' })
    expect(nav.querySelectorAll('a')).toHaveLength(4)
    expect(screen.getByRole('link', { name: 'Home' })).toHaveClass('is-active')
    expect(screen.getByRole('link', { name: 'Product' })).toHaveAttribute('href', '/product')
    await waitFor(() => expect(screen.getByRole('link', { name: 'Get Started' })).toHaveAttribute('href', '/login'))
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login')
    expect(document.body).toHaveClass('page-locked')
  })

  it('opens and closes the mobile menu', async () => {
    const user = userEvent.setup()
    renderAt('/')

    const burger = screen.getByRole('button', { name: 'Open menu' })
    await user.click(burger)
    expect(burger).toHaveAttribute('aria-expanded', 'true')
    expect(burger).toHaveAccessibleName('Close menu')
    expect(document.body).toHaveClass('menu-open')
    expect(document.getElementById('mobile-menu')).toBeInTheDocument()

    await user.keyboard('{Escape}')
    expect(burger).toHaveAttribute('aria-expanded', 'false')
    expect(document.body).not.toHaveClass('menu-open')
    expect(document.getElementById('mobile-menu')).not.toBeInTheDocument()
  })
})

describe('sign in', () => {
  it('sends signed-out visitors from the portal to the sign-in page', async () => {
    renderAt('/portal')
    expect(await screen.findByRole('heading', { name: 'Sign In' })).toBeInTheDocument()
  })

  it("shows the backend's message when sign-in fails", async () => {
    const user = userEvent.setup()
    vi.mocked(api.login).mockRejectedValue(new api.ApiError('Email or password is incorrect.', 401))
    renderAt('/login')

    await user.type(await screen.findByLabelText('Work email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'wrong-password')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Email or password is incorrect.')
    expect(screen.getByLabelText('Password')).toHaveValue('')
  })

  it('opens the portal after a successful sign-in', async () => {
    const user = userEvent.setup()
    vi.mocked(api.login).mockResolvedValue(session)
    renderAt('/login')

    await user.type(await screen.findByLabelText('Work email'), 'asha@example.com')
    await user.type(screen.getByLabelText('Password'), 'right-password')
    await act(() => user.click(screen.getByRole('button', { name: 'Sign in' })))

    expect(await screen.findByText('Portal screen')).toBeInTheDocument()
    expect(api.login).toHaveBeenCalledWith('asha@example.com', 'right-password')
  })

  it('keeps a signed-in user signed in after a reload', async () => {
    vi.mocked(api.refreshSession).mockResolvedValue(session)
    renderAt('/portal')
    expect(await screen.findByText('Portal screen')).toBeInTheDocument()
  })
})
