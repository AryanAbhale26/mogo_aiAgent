import { STAT_DELAYS, STATISTICS, type Statistic } from './content'
import { useCountUp } from './useCountUp'

function StatisticItem({ stat, index }: { stat: Statistic; index: number }) {
  const { ref, value } = useCountUp<HTMLDivElement>(stat.target, index)
  const shown = `${value.toFixed(stat.decimals)}${stat.suffix}`
  const final = `${stat.target.toFixed(stat.decimals)}${stat.suffix}`

  return (
    <div ref={ref} className="stat anim" style={{ '--d': `${STAT_DELAYS[index]}s` } as React.CSSProperties}>
      <div className="stat-top">
        <span className="stat-icon" aria-hidden="true">
          {stat.icon}
        </span>
        {/* screen readers get the final number, not every step of the count */}
        <span className="stat-value" aria-hidden="true">
          {shown}
        </span>
        <span className="sr-only">{final}</span>
      </div>
      <span className="stat-label">{stat.label}</span>
    </div>
  )
}

export function StatisticsFooter() {
  return (
    <footer className="stats site-content" aria-label="Platform statistics">
      {STATISTICS.map((stat, i) => (
        <StatisticItem key={stat.label} stat={stat} index={i} />
      ))}
    </footer>
  )
}
