import { memo, useMemo, type CSSProperties, type KeyboardEvent } from 'react'
import { formatClock, formatDay, formatOffset } from '../../domain/format.ts'
import { HOUR_MS } from '../../domain/timeline.ts'
import { PauseIcon, PlayIcon } from '../icons/Icons.tsx'
import styles from './TimeSlider.module.css'

const STEP_HOURS = 0.25
const PAGE_STEP_HOURS = 6

interface TimeSliderProps {
  offsetHours: number
  maxHours: number
  departureMs: number
  forecastTimeMs: number | null
  playing: boolean
  onChange: (hours: number) => void
  onTogglePlay: () => void
}

interface DayMark {
  label: string
  percent: number
}

function dayMarks(departureMs: number, maxHours: number): DayMark[] {
  const endMs = departureMs + maxHours * HOUR_MS
  const marks: DayMark[] = [{ label: formatDay(departureMs), percent: 0 }]
  const midnight = new Date(departureMs)
  midnight.setHours(24, 0, 0, 0)
  while (midnight.getTime() < endMs) {
    marks.push({
      label: formatDay(midnight.getTime()),
      percent: ((midnight.getTime() - departureMs) / (endMs - departureMs)) * 100,
    })
    midnight.setDate(midnight.getDate() + 1)
  }
  return marks
}

export const TimeSlider = memo(function TimeSlider({
  offsetHours,
  maxHours,
  departureMs,
  forecastTimeMs,
  playing,
  onChange,
  onTogglePlay,
}: TimeSliderProps) {
  const marks = useMemo(() => dayMarks(departureMs, maxHours), [departureMs, maxHours])
  const currentMs = departureMs + offsetHours * HOUR_MS
  const percent = (offsetHours / maxHours) * 100
  const offsetLabel = formatOffset(offsetHours)
  const forecastLabel = forecastTimeMs === null ? '' : ` · forecast ${formatClock(forecastTimeMs)}`

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    const steps: Record<string, number> = {
      ArrowRight: offsetHours + STEP_HOURS,
      ArrowUp: offsetHours + STEP_HOURS,
      ArrowLeft: offsetHours - STEP_HOURS,
      ArrowDown: offsetHours - STEP_HOURS,
      PageUp: offsetHours + PAGE_STEP_HOURS,
      PageDown: offsetHours - PAGE_STEP_HOURS,
      Home: 0,
      End: maxHours,
    }
    if (event.key in steps) {
      event.preventDefault()
      onChange(Math.min(Math.max(steps[event.key], 0), maxHours))
    }
  }

  return (
    <div className={styles.bar}>
      <button
        type="button"
        className={styles.play}
        aria-label="Play forecast"
        aria-pressed={playing}
        onClick={onTogglePlay}
      >
        {playing ? <PauseIcon /> : <PlayIcon />}
      </button>
      <div className={styles.timeline}>
        <div className={styles.bubble} style={{ left: `${percent}%` }} aria-hidden="true">
          <span className={styles.clock}>{formatClock(currentMs)}</span>
          <span className={styles.offset}>
            {offsetLabel}
            {forecastLabel}
          </span>
        </div>
        <input
          type="range"
          className={styles.range}
          min={0}
          max={maxHours}
          step={STEP_HOURS}
          value={offsetHours}
          aria-label="Forecast time after departure"
          aria-valuetext={`${offsetLabel}, ${formatClock(currentMs)}`}
          style={{ '--progress': `${percent}%` } as CSSProperties}
          onChange={(event) => onChange(Number(event.target.value))}
          onKeyDown={handleKeyDown}
        />
        <div className={styles.days} aria-hidden="true">
          {marks.map((mark) => (
            <span key={mark.percent} className={styles.day} style={{ left: `${mark.percent}%` }}>
              {mark.label}
            </span>
          ))}
        </div>
      </div>
      <output className={styles.readout} aria-live="off">
        {offsetLabel}
      </output>
    </div>
  )
})
