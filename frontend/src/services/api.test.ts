import { afterEach, describe, expect, it, vi } from 'vitest'
import { authed, setActiveCompany } from './api'

afterEach(() => {
  setActiveCompany(null)
  vi.unstubAllGlobals()
})

describe('company header', () => {
  it('sends the super admin’s chosen company with every request, and stops when they leave it', async () => {
    const fetchMock = vi.fn(async () => new Response('{}', { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    const header = (call: number) => new Headers((fetchMock.mock.calls[call] as unknown as [string, RequestInit])[1].headers).get('X-Workspace-Id')

    setActiveCompany('w1')
    await authed('/api/admin/documents')
    setActiveCompany(null)
    await authed('/api/admin/documents')

    expect(header(0)).toBe('w1')
    expect(header(1)).toBeNull()
  })
})
