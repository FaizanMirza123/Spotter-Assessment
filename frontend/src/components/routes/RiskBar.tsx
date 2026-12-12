import type { RiskLevelName, RouteSummaryDto } from '../../api/types.ts'
import { formatMiles } from '../../domain/format.ts'
import { RISK_META } from '../../domain/risk.ts'
import styles from './RiskBar.module.css'

type MilesKey = 'no_travel_mi' | 'severe_mi' | 'high_mi' | 'moderate_mi' | 'low_mi' | 'unknown_mi'

const LEVELS_WORST_FIRST: ReadonlyArray<[RiskLevelName, MilesKey]> = [
  ['no_travel', 'no_travel_mi'],
  ['severe', 'severe_mi'],
  ['high', 'high_mi'],
  ['moderate', 'moderate_mi'],
  ['low', 'low_mi'],
  ['unknown', 'unknown_mi'],
]

interface RiskBarProps {
  summary: RouteSummaryDto
}

export function RiskBar({ summary }: RiskBarProps) {
  const parts = LEVELS_WORST_FIRST.map(([level, key]) => ({ level, miles: summary[key] })).filter(
    (part) => part.miles > 0,
  )
  const total = parts.reduce((sum, part) => sum + part.miles, 0)
  const description = parts
    .map((part) => `${RISK_META[part.level].label} ${formatMiles(part.miles)}`)
    .join(', ')

  return (
    <div className={styles.bar} role="img" aria-label={description}>
      {parts.map((part) => (
        <span
          key={part.level}
          className={styles.part}
          data-level={part.level}
          style={{
            width: `${(part.miles / total) * 100}%`,
            backgroundColor: RISK_META[part.level].color,
          }}
        />
      ))}
    </div>
  )
}
