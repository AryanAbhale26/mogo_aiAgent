import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'
import { ApiError, demoReset, demoResetPreview, type DemoResetPreview, type DemoResetResult } from '../../services/api'
import { SiteLayout } from '../landing/SiteLayout'

/**
 * Opened from the "Your Mogo demo was fully used" email. Opening it only shows what would be wiped
 * (so an email scanner that opens links changes nothing); the button does the reset. No login needed:
 * the one-time token in the link is the permission.
 */
export function DemoResetPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [preview, setPreview] = useState<DemoResetPreview | null>(null)
  const [result, setResult] = useState<DemoResetResult | null>(null)
  const [error, setError] = useState<string | null>(token ? null : 'This page needs the link from the demo email.')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!token) return
    let stale = false
    demoResetPreview(token)
      .then((p) => !stale && setPreview(p))
      .catch((err) => !stale && setError(err instanceof ApiError ? err.message : 'Something went wrong. Try again.'))
    return () => {
      stale = true
    }
  }, [token])

  async function reset() {
    setBusy(true)
    setError(null)
    try {
      setResult(await demoReset(token))
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Something went wrong. Try again.')
    } finally {
      setBusy(false)
    }
  }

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
          {result ? (
            <div role="status" className="hero-desc">
              <p>The demo is ready again.</p>
              <ul className="mt-3 list-disc pl-5 text-left text-sm">
                <li>{result.questions_left} questions available</li>
                <li>{result.documents_deleted} uploaded document(s) deleted</li>
                <li>{result.conversations_deleted} conversation(s) deleted</li>
                {result.documents_kept > 0 && (
                  <li>{result.documents_kept} document(s) were still processing and were kept</li>
                )}
              </ul>
            </div>
          ) : (
            preview && (
              <>
                <div className="hero-desc text-left">
                  <p>
                    The demo account <b>{preview.email}</b> has {preview.questions_left} of {preview.question_limit}{' '}
                    questions left. Resetting will:
                  </p>
                  <ul className="mt-3 list-disc pl-5 text-sm">
                    <li>give it {preview.question_limit} questions again</li>
                    <li>delete the {preview.documents} document(s) demo visitors uploaded</li>
                    <li>delete its {preview.conversations} conversation(s)</li>
                  </ul>
                  <p className="mt-3 text-sm">Documents you uploaded to the Demo company are kept.</p>
                </div>
                <div className="flex justify-center">
                  <button type="button" className="cta" disabled={busy} onClick={() => void reset()}>
                    {busy ? 'Resetting…' : 'Reset demo'}
                  </button>
                </div>
              </>
            )
          )}
        </div>
      </main>
    </SiteLayout>
  )
}
