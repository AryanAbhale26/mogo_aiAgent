import { useEffect, type ReactNode } from 'react'
import { BackgroundVideo } from './BackgroundVideo'
import { SiteHeader } from './SiteHeader'
import './landing.css'

/**
 * Shell for the public pages: video behind everything, header on top.
 * `fit` pages (the landing page) fill exactly one screen with no scrolling.
 */
export function SiteLayout({ children, fit = false }: { children: ReactNode; fit?: boolean }) {
  useEffect(() => {
    if (!fit) return
    document.body.classList.add('page-locked')
    return () => document.body.classList.remove('page-locked')
  }, [fit])

  return (
    <div className={fit ? 'site' : 'site site--scroll'}>
      <BackgroundVideo />
      <SiteHeader />
      {children}
    </div>
  )
}
