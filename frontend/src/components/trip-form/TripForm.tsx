import { useState, type FormEvent } from 'react'
import type { CheckpointIntervalMi, PlaceInput, PlanRequest } from '../../api/types.ts'
import {
  MAX_LOAD_WEIGHT_LB,
  nextFullHourInput,
  toPlanRequest,
  validateTripForm,
  type TripFormErrors,
} from '../../domain/tripValidation.ts'
import { DestinationPinIcon } from '../icons/Icons.tsx'
import { IntervalPicker } from './IntervalPicker.tsx'
import { LocationInput } from './LocationInput.tsx'
import styles from './TripForm.module.css'

interface TripFormProps {
  pending: boolean
  onSubmit: (request: PlanRequest) => void
}

export function TripForm({ pending, onSubmit }: TripFormProps) {
  const [origin, setOrigin] = useState<PlaceInput | null>(null)
  const [destination, setDestination] = useState<PlaceInput | null>(null)
  const [departureLocal, setDepartureLocal] = useState(() => nextFullHourInput(Date.now()))
  const [loadLb, setLoadLb] = useState('')
  const [intervalMi, setIntervalMi] = useState<CheckpointIntervalMi>(25)
  const [errors, setErrors] = useState<TripFormErrors>({})

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = { origin, destination, departureLocal, loadLb, intervalMi }
    const found = validateTripForm(values, Date.now())
    setErrors(found)
    const request = toPlanRequest(values)
    if (Object.keys(found).length === 0 && request) {
      onSubmit(request)
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <div className={styles.places}>
        <div className={styles.placeRow}>
          <span className={styles.markerCell} aria-hidden="true">
            <span className={styles.originDot} />
          </span>
          <LocationInput
            label="Origin"
            placeholder="Choose starting point"
            value={origin}
            onChange={setOrigin}
            error={errors.origin}
          />
        </div>
        <span className={styles.connector} aria-hidden="true" />
        <div className={styles.placeRow}>
          <span className={styles.markerCell} aria-hidden="true">
            <DestinationPinIcon className={styles.destinationPin} />
          </span>
          <LocationInput
            label="Destination"
            placeholder="Choose destination"
            value={destination}
            onChange={setDestination}
            error={errors.destination}
          />
        </div>
      </div>

      <div className={styles.options}>
        <label className={styles.option}>
          <span className={styles.optionLabel}>Leave at</span>
          <input
            type="datetime-local"
            className={styles.input}
            value={departureLocal}
            onChange={(event) => setDepartureLocal(event.target.value)}
            aria-invalid={errors.departure ? true : undefined}
          />
          {errors.departure && <span className={styles.error}>{errors.departure}</span>}
        </label>
        <label className={styles.option}>
          <span className={styles.optionLabel}>Load weight (lb)</span>
          <input
            type="number"
            inputMode="numeric"
            className={styles.input}
            min={0}
            max={MAX_LOAD_WEIGHT_LB}
            step={1000}
            placeholder="e.g. 42000"
            value={loadLb}
            onChange={(event) => setLoadLb(event.target.value)}
            aria-invalid={errors.load ? true : undefined}
          />
          {errors.load && <span className={styles.error}>{errors.load}</span>}
        </label>
      </div>

      <IntervalPicker value={intervalMi} onChange={setIntervalMi} />

      <button type="submit" className={styles.submit} disabled={pending}>
        {pending ? 'Planning…' : 'Find safest routes'}
      </button>
    </form>
  )
}
