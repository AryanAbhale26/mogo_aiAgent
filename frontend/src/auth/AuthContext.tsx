import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { login, logout, refreshSession, setActiveCompany, setSessionLostHandler } from '../services/api'
import type { User } from '../types/auth'
import { AuthContext, type ActiveCompany, type AuthStatus } from './useAuth'

const COMPANY_KEY = 'mogo.company' // tab-only memory of which company the super admin opened

function savedCompany(): ActiveCompany | null {
  try {
    const raw = sessionStorage.getItem(COMPANY_KEY)
    return raw ? (JSON.parse(raw) as ActiveCompany) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [user, setUser] = useState<User | null>(null)
  const [company, setCompany] = useState<ActiveCompany | null>(savedCompany)

  const chooseCompany = useCallback((next: ActiveCompany | null) => {
    setActiveCompany(next?.id ?? null)
    if (next) sessionStorage.setItem(COMPANY_KEY, JSON.stringify(next))
    else sessionStorage.removeItem(COMPANY_KEY)
    setCompany(next)
  }, [])

  useEffect(() => {
    let cancelled = false
    setSessionLostHandler(() => {
      setUser(null)
      setStatus('signed-out')
    })
    // If the browser still has a valid refresh cookie, the user stays signed in after a reload.
    void refreshSession().then((session) => {
      if (cancelled) return
      // Only a super admin carries a chosen company; anyone else starts clean.
      setActiveCompany(session?.user.role === 'SUPERADMIN' ? (savedCompany()?.id ?? null) : null)
      if (session?.user.role !== 'SUPERADMIN') setCompany(null)
      setUser(session?.user ?? null)
      setStatus(session ? 'signed-in' : 'signed-out')
    })
    return () => {
      cancelled = true
      setSessionLostHandler(null)
    }
  }, [])

  const signIn = useCallback(async (email: string, password: string) => {
    const session = await login(email, password)
    chooseCompany(null)
    setUser(session.user)
    setStatus('signed-in')
    return session.user
  }, [chooseCompany])

  const signOut = useCallback(async () => {
    await logout()
    chooseCompany(null)
    setUser(null)
    setStatus('signed-out')
  }, [chooseCompany])

  const enterCompany = useCallback((next: ActiveCompany) => chooseCompany(next), [chooseCompany])
  const leaveCompany = useCallback(() => chooseCompany(null), [chooseCompany])

  const value = useMemo(
    () => ({ status, user, company, enterCompany, leaveCompany, signIn, signOut }),
    [status, user, company, enterCompany, leaveCompany, signIn, signOut],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
