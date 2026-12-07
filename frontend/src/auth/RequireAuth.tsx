import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import type { Role } from '../types/auth'
import { useAuth } from './useAuth'

/**
 * Keeps signed-out people on the sign-in page. This only shapes the screens:
 * the backend checks the token and role on every request, which is the real lock.
 */
export function RequireAuth({ children, role }: { children: ReactNode; role?: Role }) {
  const { status, user } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return (
      <div className="grid h-dvh place-items-center bg-paper text-sm text-graphite" role="status">
        Checking your session…
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (role && user.role !== role) return <Navigate to="/portal" replace />
  return <>{children}</>
}
