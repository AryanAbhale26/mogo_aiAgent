import { TRUST_ICONS } from './content'

export function TrustIndicator() {
  return (
    <div className="trust anim" style={{ '--d': '0.05s' } as React.CSSProperties}>
      {TRUST_ICONS.map((icon) => (
        <span key={icon} className="trust-avatar" aria-hidden="true">
          <span className="trust-inner">
            <i className={`fa-brands ${icon}`} />
          </span>
        </span>
      ))}
      <span className="trust-pill">Trusted by 2000+ Enterprises</span>
    </div>
  )
}
