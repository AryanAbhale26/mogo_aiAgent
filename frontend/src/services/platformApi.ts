import type { User } from '../types/auth'
import type { NewWorkspace, Workspace } from '../types/platform'
import { authed, JSON_HEADERS } from './api'

// Platform owner only; the backend refuses everyone else with 403.
const id = (value: string) => encodeURIComponent(value)

export const listWorkspaces = () => authed<Workspace[]>('/api/platform/workspaces')

export const createWorkspace = (body: NewWorkspace) =>
  authed<Workspace>('/api/platform/workspaces', { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body) })

export const updateWorkspace = (workspaceId: string, body: Partial<Pick<Workspace, 'name' | 'is_active'>>) =>
  authed<Workspace>(`/api/platform/workspaces/${id(workspaceId)}`, {
    method: 'PATCH',
    headers: JSON_HEADERS,
    body: JSON.stringify(body),
  })

export const listAdmins = (workspaceId: string) => authed<User[]>(`/api/platform/workspaces/${id(workspaceId)}/admins`)

export const addAdmin = (workspaceId: string, body: { name: string; email: string; password: string }) =>
  authed<User>(`/api/platform/workspaces/${id(workspaceId)}/admins`, {
    method: 'POST',
    headers: JSON_HEADERS,
    body: JSON.stringify(body),
  })
