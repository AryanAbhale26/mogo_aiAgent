import { useCallback, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Link, NavLink } from 'react-router'
import { homeFor } from '../../auth/home'
import { useAuth } from '../../auth/useAuth'
import { LOGO_SRC, NAV_ITEMS } from './content'

const MOBILE_QUERY = '(max-width: 720px)'

function linkClass(base: string) {
  return ({ isActive }: { isActive: boolean }) => (isActive ? `${base} is-active` : base)
}

function Logo() {
  return (
    <Link to="/" className="logo-btn" aria-label="Mogo home">
      <img
        src={LOGO_SRC}
        alt=""
        width={46}
        height={46}
        decoding="async"
        // if the logo file is missing, keep the clean white circle instead of a broken-image icon
        onError={(e) => {
          e.currentTarget.style.visibility = 'hidden'
        }}
      />
    </Link>
  )
}

function useAccountLink() {
  const { user } = useAuth()
  if (!user) return { to: '/login', label: 'Sign in' }
  return { to: homeFor(user.role), label: 'Open Mogo' }
}

function DesktopNavigation() {
  return (
    <nav className="nav-pill" aria-label="Main">
      {NAV_ITEMS.map((item) => (
        <NavLink key={item.to} to={item.to} end className={linkClass('nav-link')}>
          {item.label}
        </NavLink>
      ))}
    </nav>
  )
}

function MobileMenu({ onClose }: { onClose: () => void }) {
  const account = useAccountLink()

  return createPortal(
    <>
      <div className="menu-overlay" onClick={onClose} aria-hidden="true" />
      <nav id="mobile-menu" className="menu-sheet" aria-label="Main">
        {NAV_ITEMS.map((item, i) => (
          <NavLink
            key={item.to}
            to={item.to}
            end
            onClick={onClose}
            className={linkClass('menu-link')}
            style={{ '--i': i } as React.CSSProperties}
          >
            {item.label}
          </NavLink>
        ))}
        <Link
          to={account.to}
          onClick={onClose}
          className="menu-signin"
          style={{ '--i': NAV_ITEMS.length } as React.CSSProperties}
        >
          {account.label}
        </Link>
      </nav>
    </>,
    document.body,
  )
}

export function SiteHeader() {
  const [menuOpen, setMenuOpen] = useState(false)
  const close = useCallback(() => setMenuOpen(false), [])
  const account = useAccountLink()

  useEffect(() => {
    if (!menuOpen) return
    document.body.classList.add('menu-open') // stops the page scrolling behind the menu

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOpen(false)
    }
    const media = window.matchMedia?.(MOBILE_QUERY)
    const onViewport = (e: MediaQueryListEvent) => {
      if (!e.matches) setMenuOpen(false) // grew wider than 720px
    }
    window.addEventListener('keydown', onKey)
    media?.addEventListener('change', onViewport)

    return () => {
      document.body.classList.remove('menu-open')
      window.removeEventListener('keydown', onKey)
      media?.removeEventListener('change', onViewport)
    }
  }, [menuOpen])

  return (
    <header className="site-header">
      <Logo />
      <DesktopNavigation />
      <Link to={account.to} className="signin-pill">
        {account.label}
      </Link>

      <button
        type="button"
        className="burger"
        aria-expanded={menuOpen}
        aria-controls="mobile-menu"
        aria-label={menuOpen ? 'Close menu' : 'Open menu'}
        onClick={() => setMenuOpen((open) => !open)}
      >
        <span className="burger-bars" aria-hidden="true">
          <span />
          <span />
          <span />
        </span>
      </button>

      {menuOpen && <MobileMenu onClose={close} />}
    </header>
  )
}
