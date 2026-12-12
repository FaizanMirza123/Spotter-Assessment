const milesFormat = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
  timeZoneName: 'short',
})

const clockFormat = new Intl.DateTimeFormat(undefined, {
  weekday: 'short',
  hour: 'numeric',
  minute: '2-digit',
})

const dayFormat = new Intl.DateTimeFormat(undefined, { weekday: 'short', day: 'numeric' })

function hoursAndMinutes(totalMinutes: number): string {
  const hours = Math.floor(totalMinutes / 60)
  const minutes = totalMinutes % 60
  return `${hours}h ${String(minutes).padStart(2, '0')}m`
}

export function formatDuration(seconds: number): string {
  return hoursAndMinutes(Math.round(seconds / 60))
}

export function formatOffset(hours: number): string {
  return `+${hoursAndMinutes(Math.round(hours * 60))}`
}

export function formatMiles(miles: number): string {
  return `${milesFormat.format(miles)} mi`
}

export function formatLocalDateTime(isoOrMs: string | number): string {
  return dateTimeFormat.format(new Date(isoOrMs))
}

export function formatClock(isoOrMs: string | number): string {
  return clockFormat.format(new Date(isoOrMs))
}

export function formatDay(isoOrMs: string | number): string {
  return dayFormat.format(new Date(isoOrMs))
}

export function formatMph(value: number | null): string {
  return value === null ? '—' : `${value.toFixed(1)} mph`
}

export function formatInchesPerHour(value: number | null): string {
  return value === null ? '—' : `${value.toFixed(2)} in/hr`
}
