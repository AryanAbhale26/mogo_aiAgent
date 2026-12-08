import { describe, expect, it } from 'vitest'
import { toStations } from './route'

describe('decision steps', () => {
  it('shows an off-topic refusal as a stop, without a second "not enough evidence" step', () => {
    const stations = toStations([
      { node: 'input_guard', outcome: 'ok', detail: '' },
      { node: 'topic_guard', outcome: 'off_topic', detail: 'coding exercise' },
      { node: 'final', outcome: 'off_topic', detail: '' },
    ])
    expect(stations.map((s) => s.label)).toEqual(['Question checked', 'Off-topic'])
    expect(stations[1]).toMatchObject({ line: 'stop', failed: true })
  })

  it('shows the judge scores and the output check', () => {
    const stations = toStations([
      { node: 'judge', outcome: 'passed', detail: 'grounded 5/5 · relevant 4/5 · citations 5/5' },
      { node: 'output_guard', outcome: 'cleaned', detail: 'hid 1 secret(s)' },
    ])
    expect(stations[0]).toMatchObject({ label: 'Passed the LLM judge', line: 'check' })
    expect(stations[0].note).toContain('relevant 4/5')
    expect(stations[1]).toMatchObject({ label: 'Answer checked', note: 'hid 1 secret(s)' })
  })
})
