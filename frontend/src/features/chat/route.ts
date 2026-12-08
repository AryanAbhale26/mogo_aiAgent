import type { SourceUsed, TraceStep } from '../../types/chat'

// Turns the backend's decision trace into "stations" on the route line.

export type Line = 'check' | 'company' | 'web' | 'direct' | 'stop'

export interface Station {
  key: string
  label: string
  note: string
  line: Line
  failed?: boolean
}

const outcomeNote = (step: TraceStep) => (step.detail ? `${step.outcome}, ${step.detail}` : step.outcome)

export function toStations(trace: TraceStep[]): Station[] {
  return trace
    .filter((s) => s.node !== 'final' || s.outcome !== 'direct')
    .map((step, i): Station | null => {
      const key = `${step.node}-${i}`
      switch (step.node) {
        case 'input_guard':
          return step.outcome === 'blocked'
            ? { key, label: 'Question blocked', note: step.detail, line: 'stop', failed: true }
            : { key, label: 'Question checked', note: 'Passed safety checks', line: 'check' }
        case 'topic_guard':
          if (step.outcome === 'company') return { key, label: 'Work question', note: 'Searching company docs first', line: 'company' }
          if (step.outcome === 'greeting') return { key, label: 'Small talk', note: 'Answered directly', line: 'direct' }
          return {
            key,
            label: step.outcome === 'unsafe' ? 'Unsafe request' : 'Off-topic',
            note: step.outcome === 'unsafe' ? 'Blocked by the topic guardrail' : 'Not about your work, so not answered',
            line: 'stop',
            failed: true,
          }
        case 'judge':
          return {
            key,
            label: step.outcome === 'passed' ? 'Passed the LLM judge' : 'Failed the LLM judge',
            note: step.outcome === 'passed' ? step.detail : `${step.detail}, answer withheld`,
            line: step.outcome === 'passed' ? 'check' : 'stop',
            failed: step.outcome !== 'passed',
          }
        case 'output_guard':
          if (step.outcome === 'blocked') return { key, label: 'Answer blocked', note: step.detail, line: 'stop', failed: true }
          return { key, label: 'Answer checked', note: step.detail || 'No secrets or fake citations', line: 'check' }
        // Older conversations were saved with these step names.
        case 'router':
          return step.outcome === 'kb'
            ? { key, label: 'Needs a lookup', note: 'Searching company docs first', line: 'company' }
            : { key, label: 'Small talk', note: 'Answered directly', line: 'direct' }
        case 'retrieve_kb':
          return { key, label: 'Company docs', note: outcomeNote(step), line: 'company' }
        case 'grade_kb':
          return {
            key,
            label: step.outcome === 'good' ? 'Docs are enough' : 'Docs not enough',
            note: step.detail || (step.outcome === 'good' ? 'Answering from company docs' : 'Trying the web'),
            line: 'company',
            failed: step.outcome !== 'good',
          }
        case 'search_web':
          return { key, label: 'Web search', note: outcomeNote(step), line: 'web' }
        case 'grade_web':
          return {
            key,
            label: step.outcome === 'good' ? 'Web is enough' : 'Web not enough',
            note: step.detail || '',
            line: 'web',
            failed: step.outcome !== 'good',
          }
        case 'rewrite_query':
          return { key, label: 'Rephrased question', note: step.detail, line: 'company' }
        case 'generate':
          return {
            key,
            label: 'Answer written',
            note: step.outcome === 'private_kb' ? 'From company docs' : 'From web results',
            line: step.outcome === 'private_kb' ? 'company' : 'web',
          }
        case 'fact_check':
          return {
            key,
            label: step.outcome === 'grounded' ? 'Fact-checked' : 'Failed fact-check',
            note: step.outcome === 'grounded' ? 'Every claim matches a source' : 'Answer withheld',
            line: step.outcome === 'grounded' ? 'check' : 'stop',
            failed: step.outcome !== 'grounded',
          }
        case 'final':
          if (step.outcome === 'off_topic' || step.outcome === 'blocked') return null
          return { key, label: 'Not enough evidence', note: 'No answer given', line: 'stop', failed: true }
        default:
          return { key, label: step.node, note: outcomeNote(step), line: 'check' }
      }
    })
    .filter((s): s is Station => s !== null)
}

export const SOURCE_LABEL: Record<SourceUsed, string> = {
  private_kb: 'From company docs',
  web_search: 'From the web',
  direct: 'Quick reply',
  blocked: 'Request blocked',
  off_topic: 'Outside what Mogo answers',
  insufficient_evidence: 'Not enough evidence',
}
