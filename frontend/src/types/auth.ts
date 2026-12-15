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
  /** Demo accounts only: total questions allowed and how many are left. Absent/null = unlimited. */
  question_limit?: number | null
  questions_left?: number | null
  /** The public demo account: no Dashboard, Users, Audit, Settings or Evals. */
  is_demo?: boolean
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}
