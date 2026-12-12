import { memo } from 'react'
import { legendFor } from '../../domain/legend.ts'
import type { HeatmapVariable } from '../../domain/heatmap.ts'
import { RISK_META } from '../../domain/risk.ts'
import styles from './MapLegend.module.css'

interface MapLegendProps {
  variable: HeatmapVariable
  loadWeightLb: number
}

export const MapLegend = memo(function MapLegend({ variable, loadWeightLb }: MapLegendProps) {
  const legend = legendFor(variable, loadWeightLb)

  return (
    <section className={styles.legend} aria-label={`${legend.title} legend`}>
      <p className={styles.title}>{legend.title}</p>
      <ol className={styles.scale}>
        {legend.entries.map((entry) => (
          <li key={entry.level} className={styles.step}>
            <span
              className={styles.swatch}
              style={{ backgroundColor: RISK_META[entry.level].color }}
              aria-hidden="true"
            />
            <span className={styles.label}>
              {entry.label}
              <span className="visually-hidden"> ({RISK_META[entry.level].label})</span>
            </span>
          </li>
        ))}
      </ol>
      <p className={styles.note}>{legend.note}</p>
    </section>
  )
})
