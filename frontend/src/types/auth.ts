// Mirrors backend/app/schemas/users.py. Keep the two in step.

export type Role = 'ADMIN' | 'EMPLOYEE'

export interface User {
  id: string
  name: string
  email: string
  role: Role
  is_active: boolean
  created_at: string
  updated_at: string
  last_login_at: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}
