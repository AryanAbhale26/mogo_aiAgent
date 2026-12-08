import type { Role } from '../types/auth'

/** Where each kind of account lands after signing in. */
export function homeFor(role: Role | string): string {
  if (role === 'SUPERADMIN') return '/platform'
  if (role === 'ADMIN') return '/admin'
  return '/portal'
}
