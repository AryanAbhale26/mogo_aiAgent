import { createContext, useContext } from 'react'
import type { User } from '../types/auth'

export type AuthStatus = 'loading' | 'signed-in' | 'signed-out'

/** The company a super admin has opened. Company accounts are always in their own company. */
export interface ActiveCompany {
  id: string
  name: string
}

export interface AuthValue {
  status: AuthStatus
  user: User | null
  company: ActiveCompany | null
  enterCompany: (company: ActiveCompany) => void
  leaveCompany: () => void
  signIn: (email: string, password: string) => Promise<User>
  signOut: () => Promise<void>
}

export const AuthContext = createContext<AuthValue | null>(null)

export function useAuth(): AuthValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}
