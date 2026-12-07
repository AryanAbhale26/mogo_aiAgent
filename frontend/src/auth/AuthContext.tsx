import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { login, logout, refreshSession, setSessionLostHandler } from '../services/api'
import type { User } from '../types/auth'
import { AuthContext, type AuthStatus } from './useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    let cancelled = false
    setSessionLostHandler(() => {
      setUser(null)
      setStatus('signed-out')
    })
    // If the browser still has a valid refresh cookie, the user stays signed in after a reload.
    void refreshSession().then((session) => {
      if (cancelled) return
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
    setUser(session.user)
    setStatus('signed-in')
    return session.user
  }, [])

  const signOut = useCallback(async () => {
    await logout()
    setUser(null)
    setStatus('signed-out')
  }, [])

  const value = useMemo(() => ({ status, user, signIn, signOut }), [status, user, signIn, signOut])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
