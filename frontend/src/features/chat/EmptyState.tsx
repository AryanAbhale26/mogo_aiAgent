import { Link } from 'react-router'
import { useAuth } from '../../auth/useAuth'

// Questions the NovaRetail sample knowledge base can answer (sample-documents/), so a first try works.
const SUGGESTIONS = [
  'How do I reset my company password?',
  'How do I connect to the VPN?',
  'Who approves a new laptop request?',
  'What should I do if I see a ransomware alert?',
]

export function EmptyState({ onPick, disabled }: { onPick: (q: string) => void; disabled: boolean }) {
  const { user } = useAuth()
  const firstName = user?.name.split(' ')[0]

  return (
    <div className="flex min-h-[55vh] flex-col items-center justify-center text-center">
      <h1 className="font-display text-3xl leading-tight tracking-[-0.03em] text-ink sm:text-4xl">
        {firstName ? `Hi ${firstName}, how can I help?` : 'How can I help?'}
      </h1>
      {user?.is_demo ? (
        <>
          <p className="mt-3 max-w-[50ch] text-sm text-graphite">
            This is the Mogo demo. Upload up to 2 documents (PDF, DOCX or TXT), then ask up to 4 questions about
            them. Every answer comes with its sources.
          </p>
          <Link to="/admin/upload" className="cta mt-6">
            Upload a document to start
          </Link>
          <p className="mt-3 text-xs text-graphite">Already uploaded one? Ask below or pick a question.</p>
        </>
      ) : (
        <p className="mt-3 max-w-[46ch] text-sm text-graphite">
          Ask anything about your company. Answers come from your documents, with sources.
        </p>
      )}
      <div className="mt-8 grid w-full max-w-2xl gap-2 sm:grid-cols-2">
        {SUGGESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            disabled={disabled}
            onClick={() => onPick(q)}
            className="rounded-2xl border border-rule bg-panel px-4 py-3 text-left text-sm text-ink/85 transition-colors hover:border-graphite hover:text-ink disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  )
}
