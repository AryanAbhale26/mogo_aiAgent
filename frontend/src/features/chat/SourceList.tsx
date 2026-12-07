import type { Citation } from '../../types/chat'

function hostOf(url: string | null): string | null {
  if (!url) return null
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return null
  }
}

/** Numbered sources. The numbers match the markers in the answer. */
export function SourceList({ citations, messageId }: { citations: Citation[]; messageId: string }) {
  if (citations.length === 0) return null

  return (
    <section aria-label="Sources" className="mt-4">
      <h3 className="mb-2 text-xs font-medium text-graphite">Sources</h3>
      <ol className="flex flex-wrap gap-2">
        {citations.map((c) => {
          const host = hostOf(c.url)
          const internal = c.kind === 'internal'
          const where = internal ? (c.page !== null ? `page ${c.page}` : 'company doc') : (host ?? 'web')
          const body = (
            <>
              <span
                className="grid size-5 shrink-0 place-items-center rounded-full text-[0.68rem] font-bold text-paper"
                style={{ background: internal ? 'var(--color-pine)' : 'var(--color-cobalt)' }}
              >
                {c.id}
              </span>
              <span className="min-w-0 truncate">{c.title}</span>
              <span className="shrink-0 text-graphite">· {where}</span>
            </>
          )
          return (
            <li
              key={c.id}
              id={`cite-${messageId}-${c.id}`}
              title={c.snippet}
              className="max-w-full scroll-mt-24 rounded-full border border-rule bg-panel text-xs text-ink/90 target:border-ink"
            >
              {c.url ? (
                <a href={c.url} target="_blank" rel="noopener noreferrer" className="flex max-w-[22rem] items-center gap-2 px-2.5 py-1.5 hover:text-ink">
                  {body}
                </a>
              ) : (
                <span className="flex max-w-[22rem] items-center gap-2 px-2.5 py-1.5">{body}</span>
              )}
            </li>
          )
        })}
      </ol>
    </section>
  )
}
