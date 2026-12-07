import type { Citation } from '../../types/chat'

export const CITE_PREFIX = '#cite-'

/**
 * Turns "[2]" markers into links to the matching source. Markers that point at a source
 * the backend did not return are removed, so the page never shows an invented citation.
 */
export function linkCitations(answer: string, citations: Citation[], messageId: string): string {
  const known = new Set(citations.map((c) => c.id))
  return answer.replace(/\[(\d+)\]/g, (_match, raw: string) => {
    const id = Number(raw)
    return known.has(id) ? `[${id}](${CITE_PREFIX}${messageId}-${id})` : ''
  })
}
