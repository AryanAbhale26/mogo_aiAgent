function Station({ ring, stroke, filled }: { ring: number; stroke: number; filled?: boolean }) {
  return (
    <span
      aria-hidden
      className="relative z-10 inline-block rounded-full"
      style={{
        width: ring,
        height: ring,
        border: `${stroke}px solid var(--color-pine)`,
        background: filled ? 'var(--color-pine)' : 'var(--color-panel)',
      }}
    />
  )
}

/**
 * "mogo" wordmark. The two o's are route stations: the first is where a question
 * starts (hollow), the second is where the answer arrives (filled).
 */
export function Logo({ size = 28 }: { size?: number }) {
  const ring = Math.round(size * 0.62)
  const stroke = Math.max(3, Math.round(size * 0.14))

  return (
    <span
      role="img"
      aria-label="Mogo"
      className="inline-flex items-baseline font-display leading-none font-bold text-ink"
      style={{ fontSize: size, gap: size * 0.04 }}
    >
      <span aria-hidden>m</span>
      <Station ring={ring} stroke={stroke} />
      <span aria-hidden>g</span>
      <Station ring={ring} stroke={stroke} filled />
    </span>
  )
}
