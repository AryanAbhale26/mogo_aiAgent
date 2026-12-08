import { Outlet, useNavigate } from 'react-router'
import { Logo } from '../../components/Logo'
import { useAuth } from '../../auth/useAuth'

/** The super admin's console: just companies. Deliberately no link into any company's data. */
export function PlatformLayout() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="flex min-h-dvh flex-col bg-paper text-ink">
      <header className="flex items-center justify-between gap-4 border-b border-rule px-5 py-3 sm:px-8">
        <div className="flex items-center gap-3">
          <Logo size={22} />
          <span className="rounded-full bg-[#28282a] px-2 py-0.5 text-[11px] font-medium text-[#c8c8c8]">Super admin</span>
        </div>
        {user && (
          <div className="flex items-center gap-3">
            <span className="hidden text-xs text-graphite sm:inline">{user.email}</span>
            <button
              type="button"
              className="btn-ghost !px-3 !py-1.5 !text-xs"
              onClick={async () => {
                await signOut()
                navigate('/', { replace: true })
              }}
            >
              Sign out
            </button>
          </div>
        )}
      </header>
      <main className="flex-1">
        <div className="mx-auto w-full max-w-6xl px-5 py-8 sm:px-8">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
