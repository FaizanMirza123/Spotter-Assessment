import type { CheckpointIntervalMi, PlaceInput, PlanRequest } from '../api/types.ts'
import { distanceMiles } from './geo.ts'

export const MAX_LOAD_WEIGHT_LB = 80_000
const PAST_TOLERANCE_MS = 15 * 60 * 1000
const HORIZON_MS = 7 * 24 * 60 * 60 * 1000
const MIN_TRIP_DISTANCE_MI = 1

export const MESSAGES = {
  pickSuggestion: 'Pick a suggestion from the list',
  load: 'Load must be between 0 and 80,000 lb',
  departureMissing: 'Enter a departure date and time',
  departurePast: "Departure can't be more than 15 minutes in the past",
  departureTooFar: 'Departure must be within the next 7 days',
  samePlace: 'Origin and destination must be different places',
} as const

export interface TripFormValues {
  origin: PlaceInput | null
  destination: PlaceInput | null
  departureLocal: string
  loadLb: string
  intervalMi: CheckpointIntervalMi
}

export type TripFormErrors = Partial<Record<'origin' | 'destination' | 'departure' | 'load', string>>

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

export function nextFullHourInput(nowMs: number): string {
  const moment = new Date(nowMs)
  moment.setMinutes(0, 0, 0)
  moment.setHours(moment.getHours() + 1)
  return (
    `${moment.getFullYear()}-${pad(moment.getMonth() + 1)}-${pad(moment.getDate())}` +
    `T${pad(moment.getHours())}:${pad(moment.getMinutes())}`
  )
}

function departureError(departureLocal: string, nowMs: number): string | undefined {
  const departureMs = new Date(departureLocal).getTime()
  if (!departureLocal || Number.isNaN(departureMs)) {
    return MESSAGES.departureMissing
  }
  if (departureMs < nowMs - PAST_TOLERANCE_MS) {
    return MESSAGES.departurePast
  }
  if (departureMs > nowMs + HORIZON_MS) {
    return MESSAGES.departureTooFar
  }
  return undefined
}

function loadError(loadLb: string): string | undefined {
  const load = Number(loadLb)
  const valid =
    loadLb.trim() !== '' && Number.isInteger(load) && load >= 0 && load <= MAX_LOAD_WEIGHT_LB
  return valid ? undefined : MESSAGES.load
}

export function validateTripForm(values: TripFormValues, nowMs: number): TripFormErrors {
  const errors: TripFormErrors = {
    origin: values.origin ? undefined : MESSAGES.pickSuggestion,
    destination: values.destination ? undefined : MESSAGES.pickSuggestion,
    departure: departureError(values.departureLocal, nowMs),
    load: loadError(values.loadLb),
  }
  if (
    values.origin &&
    values.destination &&
    distanceMiles(values.origin, values.destination) <= MIN_TRIP_DISTANCE_MI
  ) {
    errors.destination = MESSAGES.samePlace
  }
  return Object.fromEntries(
    Object.entries(errors).filter(([, message]) => message !== undefined),
  ) as TripFormErrors
}

export function toPlanRequest(values: TripFormValues): PlanRequest | null {
  if (!values.origin || !values.destination) {
    return null
  }
  return {
    origin: values.origin,
    destination: values.destination,
    departure_time: new Date(values.departureLocal).toISOString(),
    load_weight_lb: Number(values.loadLb),
    checkpoint_interval_mi: values.intervalMi,
  }
}
