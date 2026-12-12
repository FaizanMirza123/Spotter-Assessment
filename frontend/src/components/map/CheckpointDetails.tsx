import { memo } from 'react'
import type { CheckpointDto, LoadRule, RiskLevelName, UnknownReason } from '../../api/types.ts'
import {
  formatInchesPerHour,
  formatLocalDateTime,
  formatMph,
} from '../../domain/format.ts'
import { RISK_META } from '../../domain/risk.ts'
import styles from './CheckpointDetails.module.css'

const LOAD_RULE_TEXT: Record<LoadRule, string> = {
  wind_45_54_over_30000_lb: 'Load > 30,000 lb raises 45–54 mph gusts to No Travel',
  wind_35_44_over_40000_lb: 'Load > 40,000 lb raises 35–44 mph gusts to Severe',
}

const UNKNOWN_REASON_TEXT: Record<UnknownReason, string> = {
  beyond_forecast: 'Forecast not available this far ahead',
  missing_data: 'Forecast data missing for this hour',
}

function LevelTag({ level }: { level: RiskLevelName }) {
  return (
    <span className={styles.tag} style={{ color: RISK_META[level].color }}>
      {RISK_META[level].label}
    </span>
  )
}

interface CheckpointDetailsProps {
  checkpoint: CheckpointDto
}

export const CheckpointDetails = memo(function CheckpointDetails({
  checkpoint,
}: CheckpointDetailsProps) {
  const { weather, levels } = checkpoint
  const level = RISK_META[checkpoint.risk_level]

  return (
    <article className={styles.card} aria-label={`Checkpoint at mile ${checkpoint.distance_mi.toFixed(1)}`}>
      <header className={styles.header}>
        <span className={styles.badge} style={{ backgroundColor: level.color }}>
          {level.label}
        </span>
        {checkpoint.drivers.length > 0 && (
          <span className={styles.drivers}>{checkpoint.drivers.join(', ')}</span>
        )}
      </header>
      <p className={styles.title}>Mile {checkpoint.distance_mi.toFixed(1)}</p>
      <p className={styles.eta}>ETA {formatLocalDateTime(checkpoint.eta)}</p>
      {checkpoint.unknown_reason && (
        <p className={styles.note}>{UNKNOWN_REASON_TEXT[checkpoint.unknown_reason]}</p>
      )}
      <dl className={styles.rows}>
        <dt>Wind</dt>
        <dd>
          {checkpoint.wind_metric === 'sustained' ? (
            <>
              {formatMph(weather.wind_mph)} <span className={styles.muted}>(sustained; gust unavailable)</span>
            </>
          ) : (
            <>
              {formatMph(weather.gust_mph)} gust{' '}
              <span className={styles.muted}>({formatMph(weather.wind_mph)} sustained)</span>
            </>
          )}
        </dd>
        <dd>
          <LevelTag level={levels.wind} />
        </dd>
        <dt>Rain</dt>
        <dd>{formatInchesPerHour(weather.rain_in_hr)}</dd>
        <dd>
          <LevelTag level={levels.rain} />
        </dd>
        <dt>Snow</dt>
        <dd>{formatInchesPerHour(weather.snow_in_hr)}</dd>
        <dd>
          <LevelTag level={levels.snow} />
        </dd>
      </dl>
      {checkpoint.load_rule_applied && (
        <p className={styles.note}>{LOAD_RULE_TEXT[checkpoint.load_rule_applied]}</p>
      )}
    </article>
  )
})
