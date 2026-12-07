import type { TraceStep } from '../../types/chat'
import { RouteLine } from './RouteLine'

const EXAMPLES = [
  'How do I reset my company password?',
  'What is our leave policy?',
  'Summarise the steps for onboarding a new hire',
]

// A typical route, shown only to explain how Mogo answers. Real answers draw their own.
const EXAMPLE_ROUTE: TraceStep[] = [
  { node: 'input_guard', outcome: 'ok', detail: '' },
  { node: 'retrieve_kb', outcome: 'Searched first', detail: '' },
  { node: 'grade_kb', outcome: 'weak', detail: 'Only then the web' },
  { node: 'search_web', outcome: 'If needed', detail: '' },
  { node: 'fact_check', outcome: 'grounded', detail: '' },
]

export function EmptyState({ onPick, disabled }: { onPick: (q: string) => void; disabled: boolean }) {
  return (
    <div className="pt-[9vh]">
      <h1 className="max-w-[14ch] font-display text-[2.6rem] leading-[1.02] font-bold tracking-[-0.03em] text-ink sm:text-[3.6rem]">
        Ask Mogo anything.
      </h1>
      <p className="mt-5 max-w-[52ch] text-lg leading-relaxed text-graphite">
        Mogo answers from your company's own documents first and the web only when it has to. Every answer shows the route it took and
        the sources behind it.
      </p>

      <figure className="mt-10 max-w-[60ch] rounded-lg border border-rule bg-panel px-5 pt-5 pb-4">
        <RouteLine trace={EXAMPLE_ROUTE} />
        <figcaption className="mt-3 text-xs text-graphite">
          How an answer travels. Green is company knowledge, blue is the web.
        </figcaption>
      </figure>

      <div className="mt-10 max-w-[60ch]">
        <h2 className="text-sm font-bold text-ink">Try asking</h2>
        <ul className="mt-3 divide-y divide-rule border-y border-rule">
          {EXAMPLES.map((q) => (
            <li key={q}>
              <button
                type="button"
                disabled={disabled}
                onClick={() => onPick(q)}
                className="w-full px-1 py-3 text-left text-[0.98rem] text-ink hover:text-pine disabled:opacity-50"
              >
                {q}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
