import { useEffect, useRef, useState } from 'react'

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/**
 * Counts from 0 to `target` once, when the element first comes into view.
 * Ease-out cubic; duration 1500 + i*80 ms, starting 480 + i*90 ms after it is seen.
 * Everything is cancelled if the component goes away mid-count.
 */
export function useCountUp<T extends Element>(target: number, index: number) {
  const ref = useRef<T>(null)
  const canAnimate = typeof IntersectionObserver !== 'undefined' && !prefersReducedMotion()
  const [value, setValue] = useState(() => (canAnimate ? 0 : target))

  useEffect(() => {
    const el = ref.current
    if (!el || !canAnimate) return

    const duration = 1500 + index * 80
    const delay = 480 + index * 90
    let frame = 0
    let timer = 0

    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((e) => e.isIntersecting)) return
        observer.disconnect() // run once only
        timer = window.setTimeout(() => {
          const start = performance.now()
          const tick = (now: number) => {
            const t = Math.min(1, (now - start) / duration)
            const eased = 1 - (1 - t) ** 3
            setValue(t >= 1 ? target : target * eased) // finish exactly on the target
            if (t < 1) frame = requestAnimationFrame(tick)
          }
          frame = requestAnimationFrame(tick)
        }, delay)
      },
      { threshold: 0.25 },
    )
    observer.observe(el)

    return () => {
      observer.disconnect()
      window.clearTimeout(timer)
      cancelAnimationFrame(frame)
    }
  }, [target, index, canAnimate])

  return { ref, value }
}
