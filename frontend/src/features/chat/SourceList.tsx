import type { Citation } from '../../types/chat'

function hostOf(url: string | null): string | null {
  if (!url) return null
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return null
  }
}

/** Numbered sources. The numbers match the markers in the answer, so numbering is real information here. */
export function SourceList({ citations, messageId }: { citations: Citation[]; messageId: string }) {
  if (citations.length === 0) return null

  return (
    <section aria-label="Sources" className="mt-5 max-w-[68ch] border-t border-rule pt-4">
      <h3 className="mb-3 text-sm font-bold text-ink">Sources</h3>
      <ol className="space-y-3">
        {citations.map((c) => {
          const host = hostOf(c.url)
          const internal = c.kind === 'internal'
          return (
            <li
              key={c.id}
              id={`cite-${messageId}-${c.id}`}
              className="grid scroll-mt-24 grid-cols-[1.5rem_1fr] gap-x-3 rounded-sm target:bg-cobalt-soft/60 target:outline target:outline-4 target:outline-cobalt-soft/60"
            >
              <span
                className="mt-0.5 flex size-6 items-center justify-center rounded-full text-xs font-bold text-paper"
                style={{ background: internal ? 'var(--color-pine)' : 'var(--color-cobalt)' }}
              >
                {c.id}
              </span>
              <div className="min-w-0">
                <p className="text-sm leading-snug font-semibold text-ink">
                  {c.url ? (
                    <a href={c.url} target="_blank" rel="noopener noreferrer" className="hover:underline">
                      {c.title}
                    </a>
                  ) : (
                    c.title
                  )}
                </p>
                <p className="mt-0.5 text-xs text-graphite">
                  {internal ? 'Company document' : `Web, ${host ?? 'external site'}`}
                  {c.page !== null && `, page ${c.page}`}
                </p>
                <p className="mt-1 line-clamp-2 text-[0.82rem] leading-snug text-graphite">{c.snippet}</p>
              </div>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
