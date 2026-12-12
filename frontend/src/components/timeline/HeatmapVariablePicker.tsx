import { memo, type ComponentType } from 'react'
import type { HeatmapVariable } from '../../domain/heatmap.ts'
import { RainIcon, RiskIcon, SnowIcon, WindIcon } from '../icons/Icons.tsx'
import styles from './HeatmapVariablePicker.module.css'

const OPTIONS: ReadonlyArray<{
  value: HeatmapVariable
  label: string
  Icon: ComponentType<{ className?: string }>
}> = [
  { value: 'risk', label: 'Risk', Icon: RiskIcon },
  { value: 'gust', label: 'Wind gusts', Icon: WindIcon },
  { value: 'rain', label: 'Rain', Icon: RainIcon },
  { value: 'snow', label: 'Snow', Icon: SnowIcon },
]

interface HeatmapVariablePickerProps {
  value: HeatmapVariable
  onChange: (value: HeatmapVariable) => void
}

export const HeatmapVariablePicker = memo(function HeatmapVariablePicker({
  value,
  onChange,
}: HeatmapVariablePickerProps) {
  return (
    <div className={styles.menu} role="group" aria-label="Weather layer">
      {OPTIONS.map(({ value: option, label, Icon }) => (
        <button
          key={option}
          type="button"
          className={styles.item}
          aria-pressed={option === value}
          onClick={() => onChange(option)}
        >
          <Icon className={styles.icon} />
          <span className={styles.label}>{label}</span>
        </button>
      ))}
    </div>
  )
})
