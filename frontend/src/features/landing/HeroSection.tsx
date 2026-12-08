import { Link } from 'react-router'
import { homeFor } from '../../auth/home'
import { useAuth } from '../../auth/useAuth'
import { TrustIndicator } from './TrustIndicator'

const delay = (d: string) => ({ '--d': d }) as React.CSSProperties

export function HeroSection() {
  const { user } = useAuth()

  return (
    <main className="hero site-content">
      <TrustIndicator />

      {/* the wrapper has no animation of its own; each line fades in separately */}
      <h1 className="headline">
        <span className="headline-line" style={delay('0.12s')}>
          Intelligence
        </span>
        <span className="headline-line" style={delay('0.3s')}>
          Designed To Evolve
        </span>
      </h1>

      <p className="hero-desc anim" style={delay('0.28s')}>
        Build applications that reason, adapt and collaborate using a modular AI platform designed for production.
      </p>

      {/* There is no public sign-up (admins create accounts), so Get Started opens the
          portal, which asks signed-out visitors to sign in first. */}
      <div className="cta-wrap anim-pulse" style={delay('0.4s')}>
        <Link to={!user ? '/login' : homeFor(user.role)} className="cta">
          Get Started
        </Link>
      </div>
    </main>
  )
}
