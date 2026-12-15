import { useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router'
import { Logo } from '../../components/Logo'
import { useAuth } from '../../auth/useAuth'

const SECTIONS = [
  { to: '/admin', label: 'Dashboard', end: true, demo: false },
  { to: '/admin/documents', label: 'Documents', demo: true },
  { to: '/admin/upload', label: 'Upload documents', demo: true },
  { to: '/admin/ingestion', label: 'Ingestion monitor', demo: true },
  { to: '/admin/users', label: 'Users', demo: false },
  { to: '/admin/audit', label: 'Audit logs', demo: false },
  { to: '/admin/settings', label: 'Settings', demo: false },
]

export function AdminLayout() {
  const { user, company, leaveCompany, signOut } = useAuth()
  const companyName = company?.name ?? user?.workspace_name
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  const nav = (
    <nav aria-label="Admin" className="flex h-full flex-col border-r border-rule bg-panel">
      <div className="flex items-center justify-between px-6 pt-6 pb-2">
        <Logo size={24} />
        <span className="rounded-full bg-[#28282a] px-2 py-0.5 text-[11px] font-medium text-[#c8c8c8]">
          {user?.is_demo ? 'Demo' : 'Admin'}
        </span>
      </div>
      {companyName && (
        <p className="px-6 text-xs text-graphite">
          Workspace · <span className="font-medium text-ink/80">{companyName}</span>
        </p>
      )}
      {user?.role === 'SUPERADMIN' && (
        <button
          type="button"
          className="mx-6 mt-3 rounded-full border border-rule px-3 py-1.5 text-left text-xs text-ink/80 hover:bg-white/5"
          onClick={() => {
            leaveCompany()
            navigate('/platform')
          }}
        >
          ← All companies (super admin)
        </button>
      )}
      <ul className="mt-5 flex-1 space-y-0.5 px-3">
        {SECTIONS.filter((s) => s.demo || !user?.is_demo).map((s) => (
          <li key={s.to}>
            <NavLink
              to={s.to}
              end={s.end}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `block rounded-full px-4 py-2 text-sm ${isActive ? 'bg-ink font-semibold text-paper' : 'text-ink/70 hover:bg-white/5 hover:text-ink'}`
              }
            >
              {s.label}
            </NavLink>
          </li>
        ))}
        <li className="pt-3">
          <Link to="/portal" className="block rounded-full px-4 py-2 text-sm text-ink/70 hover:bg-white/5 hover:text-ink">
            Open chat →
          </Link>
        </li>
      </ul>
      {user && (
        <div className="flex items-center justify-between gap-3 border-t border-rule px-5 py-4">
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-ink">{user.name}</p>
            <p className="truncate text-xs text-graphite">{user.email}</p>
          </div>
          <button
            type="button"
            className="btn-ghost shrink-0 !px-3 !py-1.5 !text-xs"
            onClick={async () => {
              await signOut()
              navigate('/', { replace: true })
            }}
          >
            Sign out
          </button>
        </div>
      )}
    </nav>
  )

  return (
    <div className="flex h-dvh bg-paper text-ink">
      <aside className="hidden w-64 shrink-0 lg:block">{nav}</aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button type="button" aria-label="Close menu" className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="relative h-full w-64 max-w-[85vw]">{nav}</aside>
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-rule px-4 py-3 lg:hidden">
          <button type="button" className="btn-ghost !px-3" aria-label="Open admin menu" onClick={() => setOpen(true)}>
            ☰
          </button>
          <Logo size={20} />
        </header>
        <main className="flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-6xl px-5 py-8 sm:px-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
