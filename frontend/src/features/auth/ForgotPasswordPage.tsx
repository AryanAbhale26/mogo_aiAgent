import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ApiError, forgotPassword } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      setSent(await forgotPassword(email.trim()))
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <SiteLayout>
      <main className="page-main site-content">
        <h1 className="page-title anim" style={delay('0.1s')}>
          Forgot Password
        </h1>

        {sent ? (
          <div className="anim mt-8 grid w-full max-w-sm gap-4" style={delay('0.2s')}>
            <p role="status" className="hero-desc">
              {sent}
            </p>
            <p className="text-center text-sm">
              <Link to="/login" className="underline underline-offset-4">
                Back to sign in
              </Link>
            </p>
          </div>
        ) : (
          <>
            <p className="hero-desc anim" style={delay('0.2s')}>
              Enter your work email and we'll send you a link to choose a new password.
            </p>
            <form onSubmit={submit} className="anim mt-8 grid w-full max-w-sm gap-4" style={delay('0.3s')} noValidate>
              <label className="field">
                <span>Work email</span>
                <input
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </label>

              {error && (
                <p role="alert" className="text-left text-sm font-medium text-signal">
                  {error}
                </p>
              )}

              <div className="mt-2 flex justify-center">
                <button type="submit" className="cta" disabled={busy || !email.trim()}>
                  {busy ? 'Sending…' : 'Send reset link'}
                </button>
              </div>
              <p className="text-center text-sm">
                <Link to="/login" className="underline underline-offset-4">
                  Back to sign in
                </Link>
              </p>
            </form>
          </>
        )}
      </main>
    </SiteLayout>
  )
}
