import type { CheckpointIntervalMi } from '../../api/types.ts'
import styles from './IntervalPicker.module.css'

const INTERVALS: readonly CheckpointIntervalMi[] = [10, 25, 50]

interface IntervalPickerProps {
  value: CheckpointIntervalMi
  onChange: (value: CheckpointIntervalMi) => void
}

export function IntervalPicker({ value, onChange }: IntervalPickerProps) {
  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>Weather checkpoint every</legend>
      <div className={styles.chips}>
        {INTERVALS.map((interval) => (
          <label key={interval} className={styles.chip}>
            <input
              type="radio"
              name="checkpoint-interval"
              className="visually-hidden"
              value={interval}
              checked={interval === value}
              onChange={() => onChange(interval)}
            />
            <span>{interval} mi</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}
