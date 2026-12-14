import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { homeFor } from '../../auth/home'
import { useAuth } from '../../auth/useAuth'
import { ApiError } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

function safeDestination(from: unknown): string | null {
  // only send people to pages inside this app
  return typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && from !== '/login' ? from : null
}

export function LoginPage() {
  const { status, user, signIn } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const destination = safeDestination((location.state as { from?: unknown } | null)?.from)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (status === 'signed-in' && user) return <Navigate to={destination ?? homeFor(user.role)} replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const signedIn = await signIn(email.trim(), password)
      navigate(destination ?? homeFor(signedIn.role), { replace: true })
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
          <p className="text-center text-sm">
            <Link to="/forgot-password" className="underline underline-offset-4">
              Forgot password?
            </Link>
          </p>
        </form>
      </main>
    </SiteLayout>
  )
}
