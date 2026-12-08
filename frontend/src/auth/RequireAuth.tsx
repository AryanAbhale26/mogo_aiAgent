import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import type { Role } from '../types/auth'
import { homeFor } from './home'
import { useAuth } from './useAuth'

/**
 * Keeps signed-out people on the sign-in page. This only shapes the screens:
 * the backend checks the token and role on every request, which is the real lock.
 */
export function RequireAuth({ children, role }: { children: ReactNode; role?: Role | Role[] }) {
  const { status, user, company } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return (
      <div className="grid h-dvh place-items-center bg-paper text-sm text-graphite" role="status">
        Checking your session…
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  // Inside a company they opened, the super admin can do everything that company's admin can.
  const actsAs: Role[] = user.role === 'SUPERADMIN' && company ? ['SUPERADMIN', 'ADMIN'] : [user.role]
  const wanted = role === undefined ? actsAs : Array.isArray(role) ? role : [role]
  const allowed = actsAs.some((r) => wanted.includes(r))
  if (!allowed) return <Navigate to={homeFor(user.role)} replace />
  return <>{children}</>
}
