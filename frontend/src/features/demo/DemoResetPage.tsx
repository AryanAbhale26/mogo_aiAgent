import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router'
import { ApiError, demoReset, type DemoResetResult } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

/**
 * Opened from the "Reset the demo" button in the owner's email. It resets straight away: one click
 * from the email, no second button. The reset is sent by this page's script, which email link
 * scanners don't run, so a scanner opening the link can't reset the demo by itself.
 * No login needed: the one-time token in the link is the permission.
 */
export function DemoResetPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [result, setResult] = useState<DemoResetResult | null>(null)
  const [error, setError] = useState<string | null>(token ? null : 'This page needs the link from the demo email.')
  const started = useRef(false) // the link works once: never send it twice (React may run effects twice in dev)

  useEffect(() => {
    if (!token || started.current) return
    started.current = true
    demoReset(token)
      .then(setResult)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Something went wrong. Try the link again.'))
  }, [token])

  return (
    <SiteLayout>
      <main className="page-main site-content">
        <h1 className="page-title">Reset the Demo</h1>
        <div className="mt-8 grid w-full max-w-md gap-4">
          {error && (
            <p role="alert" className="hero-desc text-signal">
              {error}
            </p>
          )}
          {!error && !result && (
            <p role="status" className="hero-desc">
              Resetting the demo…
            </p>
          )}
          {result && (
            <div role="status" className="hero-desc">
              <p className="font-semibold">✓ The demo has been reset.</p>
              <ul className="mt-3 list-disc pl-5 text-left text-sm">
                <li>{result.questions_left} questions available</li>
                <li>{result.documents_deleted} document(s) deleted</li>
                <li>{result.conversations_deleted} conversation(s) deleted</li>
                {result.documents_kept > 0 && (
                  <li>{result.documents_kept} document(s) were still processing and were kept</li>
                )}
              </ul>
              <p className="mt-3 text-sm">A confirmation email is on its way.</p>
            </div>
          )}
        </div>
      </main>
    </SiteLayout>
  )
}
