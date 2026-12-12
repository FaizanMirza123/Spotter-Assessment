import { memo } from 'react'
import type { RouteDto } from '../../api/types.ts'
import { formatDuration, formatLocalDateTime, formatMiles } from '../../domain/format.ts'
import { RISK_META } from '../../domain/risk.ts'
import { TruckIcon } from '../icons/Icons.tsx'
import { RiskBar } from './RiskBar.tsx'
import styles from './RouteCard.module.css'

interface RouteCardProps {
  route: RouteDto
  recommended: boolean
  selected: boolean
  onSelect: (routeId: string) => void
}

function riskSummary(route: RouteDto): string {
  const { summary } = route
  const average = summary.average_risk === null ? 'unknown' : summary.average_risk.toFixed(2)
  return [
    `Worst: ${RISK_META[summary.max_level].label}`,
    `Severe ${formatMiles(summary.severe_mi)}`,
    `High ${formatMiles(summary.high_mi)}`,
    `Avg risk ${average}`,
  ].join(' · ')
}

export const RouteCard = memo(function RouteCard({
  route,
  recommended,
  selected,
  onSelect,
}: RouteCardProps) {
  return (
    <button
      type="button"
      className={styles.card}
      aria-pressed={selected}
      data-recommended={recommended}
      onClick={() => onSelect(route.id)}
    >
      <TruckIcon className={styles.icon} />
      <span className={styles.body}>
        <span className={styles.headline}>
          <span className={styles.duration}>{formatDuration(route.duration_s)}</span>
          <span className={styles.distance}>({formatMiles(route.distance_mi)})</span>
        </span>
        <span className={styles.label}>{route.label}</span>
        {recommended && <span className={styles.badge}>Recommended · safest balance</span>}
        <span className={styles.meta}>Arrive {formatLocalDateTime(route.arrival_time)}</span>
        <RiskBar summary={route.summary} />
        <span className={styles.meta}>{riskSummary(route)}</span>
      </span>
      <span className={styles.rank}>#{route.rank}</span>
    </button>
  )
})
