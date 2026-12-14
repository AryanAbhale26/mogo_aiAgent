import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../../auth/AuthContext'
import * as api from '../../services/api'
import { ForgotPasswordPage } from './ForgotPasswordPage'
import { LoginPage } from './LoginPage'
import { ResetPasswordPage } from './ResetPasswordPage'

vi.mock('../../services/api', async (importOriginal) => {
  const real = await importOriginal<typeof import('../../services/api')>()
  return { ...real, refreshSession: vi.fn(), forgotPassword: vi.fn(), resetPassword: vi.fn() }
})

const GENERIC = 'If an account uses this email, a reset link is on its way. Check your inbox and spam folder.'

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.mocked(api.refreshSession).mockResolvedValue(null)
  vi.mocked(api.forgotPassword).mockReset()
  vi.mocked(api.resetPassword).mockReset()
})

describe('forgot password', () => {
  it('is linked from the sign-in page', async () => {
    renderAt('/login')
    expect(await screen.findByRole('link', { name: 'Forgot password?' })).toHaveAttribute('href', '/forgot-password')
  })

  it('sends the email and shows the same answer for any address', async () => {
    vi.mocked(api.forgotPassword).mockResolvedValue(GENERIC)
    renderAt('/forgot-password')
    await userEvent.type(await screen.findByLabelText('Work email'), '  asha@example.com ')
    await userEvent.click(screen.getByRole('button', { name: 'Send reset link' }))
    expect(api.forgotPassword).toHaveBeenCalledWith('asha@example.com')
    expect(await screen.findByRole('status')).toHaveTextContent(GENERIC)
  })

  it('shows a server error', async () => {
    vi.mocked(api.forgotPassword).mockRejectedValue(new api.ApiError('Too many password reset attempts.', 429))
    renderAt('/forgot-password')
    await userEvent.type(await screen.findByLabelText('Work email'), 'asha@example.com')
    await userEvent.click(screen.getByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Too many password reset attempts.')
  })
})

describe('reset password', () => {
  it('sets the new password with the token from the link', async () => {
    vi.mocked(api.resetPassword).mockResolvedValue()
    renderAt('/reset-password?token=abc123token')
    await userEvent.type(await screen.findByLabelText('New password'), 'brand-new-password')
    await userEvent.type(screen.getByLabelText('Repeat new password'), 'brand-new-password')
    await userEvent.click(screen.getByRole('button', { name: 'Set new password' }))
    expect(api.resetPassword).toHaveBeenCalledWith('abc123token', 'brand-new-password')
    expect(await screen.findByRole('status')).toHaveTextContent('Your password has been changed')
    expect(screen.getByRole('link', { name: 'Go to sign in' })).toHaveAttribute('href', '/login')
  })

  it('checks length and matching before sending', async () => {
    renderAt('/reset-password?token=abc123token')
    await userEvent.type(await screen.findByLabelText('New password'), 'short')
    expect(screen.getByRole('alert')).toHaveTextContent('at least 10')
    await userEvent.type(screen.getByLabelText('New password'), '-but-now-long')
    await userEvent.type(screen.getByLabelText('Repeat new password'), 'different-password')
    expect(screen.getByRole('alert')).toHaveTextContent("don't match")
    expect(screen.getByRole('button', { name: 'Set new password' })).toBeDisabled()
    expect(api.resetPassword).not.toHaveBeenCalled()
  })

  it('offers a new link when the old one has expired', async () => {
    vi.mocked(api.resetPassword).mockRejectedValue(
      new api.ApiError('This reset link is invalid or has expired. Ask for a new one.', 400),
    )
    renderAt('/reset-password?token=old-token-123')
    await userEvent.type(await screen.findByLabelText('New password'), 'brand-new-password')
    await userEvent.type(screen.getByLabelText('Repeat new password'), 'brand-new-password')
    await userEvent.click(screen.getByRole('button', { name: 'Set new password' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('invalid or has expired')
    expect(screen.getByRole('link', { name: 'Ask for a new link' })).toHaveAttribute('href', '/forgot-password')
  })

  it('explains when the page is opened without a link', async () => {
    renderAt('/reset-password')
    expect(await screen.findByRole('alert')).toHaveTextContent('needs the link from your reset email')
  })
})

it('does not keep the reset token in the page after success', async () => {
  vi.mocked(api.resetPassword).mockResolvedValue()
  renderAt('/reset-password?token=abc123token')
  await userEvent.type(await screen.findByLabelText('New password'), 'brand-new-password')
  await userEvent.type(screen.getByLabelText('Repeat new password'), 'brand-new-password')
  await userEvent.click(screen.getByRole('button', { name: 'Set new password' }))
  await waitFor(() => expect(screen.queryByLabelText('New password')).not.toBeInTheDocument())
})
