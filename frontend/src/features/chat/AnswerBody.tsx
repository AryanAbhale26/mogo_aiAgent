import ReactMarkdown from 'react-markdown'
import type { Citation } from '../../types/chat'
import { CITE_PREFIX, linkCitations } from './citations'

export function AnswerBody({ answer, citations, messageId }: { answer: string; citations: Citation[]; messageId: string }) {
  return (
    <div className="answer-prose text-[0.97rem] leading-relaxed text-ink">
      {/* react-markdown escapes raw HTML by default, so model output cannot inject markup. */}
      <ReactMarkdown
        components={{
          a({ href, children }) {
            if (href?.startsWith(CITE_PREFIX)) {
              const id = href.split('-').pop()
              return (
                <a
                  href={href}
                  aria-label={`Source ${id}`}
                  className="mx-0.5 inline-flex min-w-[1.3rem] -translate-y-px items-center justify-center rounded-full bg-[#2a2a2c] px-1 align-middle text-[0.68rem] leading-[1.15rem] font-semibold text-ink no-underline hover:bg-ink hover:text-paper"
                >
                  {id}
                </a>
              )
            }
            return (
              <a href={href} target="_blank" rel="noopener noreferrer" className="text-cobalt underline underline-offset-2">
                {children}
              </a>
            )
          },
        }}
      >
        {linkCitations(answer, citations, messageId)}
      </ReactMarkdown>
    </div>
  )
}
