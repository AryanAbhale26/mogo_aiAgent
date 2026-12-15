import type { ReactNode } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from '../../auth/useAuth'

/** Admin pages the public demo account can't use (the backend refuses them too): send it to Upload. */
export function NotForDemo({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  if (user?.is_demo) return <Navigate to="/admin/upload" replace />
  return <>{children}</>
}
