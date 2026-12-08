// Mirrors backend/app/schemas/users.py. Keep the two in step.

// SUPERADMIN: Mogo's own operator (companies only). ADMIN: a company's admin. EMPLOYEE: chat only.
export type Role = 'SUPERADMIN' | 'ADMIN' | 'EMPLOYEE'
export type CompanyRole = Exclude<Role, 'SUPERADMIN'>

export interface User {
  id: string
  name: string
  email: string
  role: Role
  is_active: boolean
  created_at: string
  updated_at: string
  last_login_at: string | null
  workspace_id: string | null
  workspace_name: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}
