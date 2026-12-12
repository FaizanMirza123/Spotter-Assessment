import { ApiError } from '../api/http.ts'

export interface ErrorDescription {
  title: string
  details: string[]
}

export const ERROR_TITLES: Record<string, string> = {
  route_not_found: 'No truck route was found between these places',
  upstream_rate_limited: 'Weather/route provider is busy; retry in a minute',
  upstream_unavailable: 'Weather/route provider is unavailable; please try again shortly',
  throttled: 'Too many requests; please wait a moment and try again',
  network_error: "Can't reach the server; check your connection and try again",
  validation_error: 'Please fix the following and try again',
}

const FALLBACK_TITLE = 'Something went wrong; please try again'

const FIELD_LABELS: Record<string, string> = {
  origin: 'Origin',
  destination: 'Destination',
  departure_time: 'Departure',
  load_weight_lb: 'Load weight',
  checkpoint_interval_mi: 'Checkpoint spacing',
  lat: 'latitude',
  lng: 'longitude',
  label: 'name',
}

function fieldMessages(details: unknown, path: string[] = []): string[] {
  if (Array.isArray(details)) {
    const prefix = path.filter((key) => key !== 'non_field_errors')
    const label = prefix.map((key) => FIELD_LABELS[key] ?? key).join(' ')
    return details.map((message) => (label ? `${label}: ${String(message)}` : String(message)))
  }
  if (typeof details === 'object' && details !== null) {
    return Object.entries(details).flatMap(([key, value]) => fieldMessages(value, [...path, key]))
  }
  return []
}

export function describeApiError(error: unknown): ErrorDescription {
  if (!(error instanceof ApiError)) {
    return { title: FALLBACK_TITLE, details: [] }
  }
  const title = ERROR_TITLES[error.code] ?? FALLBACK_TITLE
  if (error.code === 'validation_error') {
    return { title, details: fieldMessages(error.details) }
  }
  if (error.code === 'route_not_found') {
    return { title, details: [error.message] }
  }
  return { title, details: [] }
}
