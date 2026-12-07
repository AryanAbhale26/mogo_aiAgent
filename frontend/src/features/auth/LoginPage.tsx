import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { useAuth } from '../../auth/useAuth'
import { ApiError } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

function safeDestination(from: unknown): string {
  // only send people to pages inside this app
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && from !== '/login'
    ? from
    : '/portal'
}

export function LoginPage() {
  const { status, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const destination = safeDestination((location.state as { from?: unknown } | null)?.from)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (status === 'signed-in') return <Navigate to={destination} replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await signIn(email.trim(), password)
      navigate(destination, { replace: true })
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Try again.')
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <SiteLayout>
      <main className="page-main site-content">
        <h1 className="page-title anim" style={delay('0.1s')}>
          Sign In
        </h1>
        <p className="hero-desc anim" style={delay('0.2s')}>
          Use the account your company administrator gave you.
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
          <label className="field">
            <span>Password</span>
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>

          {error && (
            <p role="alert" className="text-left text-sm font-medium text-signal">
              {error}
            </p>
          )}

          <div className="mt-2 flex justify-center">
            <button type="submit" className="cta" disabled={busy || !email.trim() || !password}>
              {busy ? 'Signing in…' : 'Sign in'}
            </button>
          </div>
        </form>
      </main>
    </SiteLayout>
  )
}
