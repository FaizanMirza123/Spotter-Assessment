import type { PositionSample } from '../api/types.ts'

export const HOUR_MS = 3_600_000
export const MAX_OFFSET_HOURS = 48

export function frameIndexAt(frameTimesMs: readonly number[], timeMs: number): number {
  if (frameTimesMs.length === 0) {
    return 0
  }
  // D-24: a moment uses the forecast step that ends at or after it.
  const hoursAfterFirst = Math.ceil((timeMs - frameTimesMs[0]) / HOUR_MS)
  return Math.min(Math.max(hoursAfterFirst, 0), frameTimesMs.length - 1)
}

export interface TruckPosition {
  lng: number
  lat: number
  arrived: boolean
}

function lastSampleAtOrBefore(samples: readonly PositionSample[], seconds: number): number {
  let low = 0
  let high = samples.length - 1
  while (low < high) {
    const middle = Math.ceil((low + high) / 2)
    if (samples[middle][0] <= seconds) {
      low = middle
    } else {
      high = middle - 1
    }
  }
  return low
}

export function truckPositionAt(
  samples: readonly PositionSample[],
  secondsSinceDeparture: number,
): TruckPosition {
  const first = samples[0]
  const last = samples[samples.length - 1]
  if (secondsSinceDeparture >= last[0]) {
    return { lng: last[1], lat: last[2], arrived: true }
  }
  if (secondsSinceDeparture <= first[0]) {
    return { lng: first[1], lat: first[2], arrived: false }
  }
  const index = lastSampleAtOrBefore(samples, secondsSinceDeparture)
  const [startS, startLng, startLat] = samples[index]
  const [endS, endLng, endLat] = samples[index + 1]
  const span = endS - startS
  const fraction = span > 0 ? (secondsSinceDeparture - startS) / span : 1
  return {
    lng: startLng + fraction * (endLng - startLng),
    lat: startLat + fraction * (endLat - startLat),
    arrived: false,
  }
}
