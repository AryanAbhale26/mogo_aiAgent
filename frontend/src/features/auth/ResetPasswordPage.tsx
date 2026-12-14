import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { ApiError, resetPassword } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

const MIN_CHARS = 10

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''

  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [done, setDone] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const tooShort = password.length > 0 && password.length < MIN_CHARS
  const mismatch = repeat.length > 0 && repeat !== password

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (tooShort || mismatch) return
    setBusy(true)
    setError(null)
    try {
      await resetPassword(token, password)
      setDone(true)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Try again.')
    } finally {
      setBusy(false)
    }
  }

  let body
  if (!token) {
    body = (
      <div className="anim mt-8 grid w-full max-w-sm gap-4" style={delay('0.2s')}>
        <p role="alert" className="hero-desc">
          This page needs the link from your reset email.
        </p>
        <p className="text-center text-sm">
          <Link to="/forgot-password" className="underline underline-offset-4">
            Ask for a new link
          </Link>
        </p>
      </div>
    )
  } else if (done) {
    body = (
      <div className="anim mt-8 grid w-full max-w-sm gap-4" style={delay('0.2s')}>
        <p role="status" className="hero-desc">
          Your password has been changed. You've been signed out on every device.
        </p>
        <div className="flex justify-center">
          <Link to="/login" className="cta">
            Go to sign in
          </Link>
        </div>
      </div>
    )
  } else {
    body = (
      <>
        <p className="hero-desc anim" style={delay('0.2s')}>
          Choose a new password of at least {MIN_CHARS} characters.
        </p>
        <form onSubmit={submit} className="anim mt-8 grid w-full max-w-sm gap-4" style={delay('0.3s')} noValidate>
          <label className="field">
            <span>New password</span>
            <input
              type="password"
              autoComplete="new-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <label className="field">
            <span>Repeat new password</span>
            <input
              type="password"
              autoComplete="new-password"
              required
              value={repeat}
              onChange={(e) => setRepeat(e.target.value)}
            />
          </label>

          {(tooShort || mismatch || error) && (
            <p role="alert" className="text-left text-sm font-medium text-signal">
              {tooShort ? `Use at least ${MIN_CHARS} characters.` : mismatch ? "The passwords don't match." : error}
            </p>
          )}
          {error && (
            <p className="text-center text-sm">
              <Link to="/forgot-password" className="underline underline-offset-4">
                Ask for a new link
              </Link>
            </p>
          )}

          <div className="mt-2 flex justify-center">
            <button type="submit" className="cta" disabled={busy || !password || !repeat || tooShort || mismatch}>
              {busy ? 'Saving…' : 'Set new password'}
            </button>
          </div>
        </form>
      </>
    )
  }

  return (
    <SiteLayout>
      <main className="page-main site-content">
        <h1 className="page-title anim" style={delay('0.1s')}>
          Reset Password
        </h1>
        {body}
      </main>
    </SiteLayout>
  )
}
