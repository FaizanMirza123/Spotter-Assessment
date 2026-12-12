import { describe, expect, it } from 'vitest'
import type { PositionSample } from '../api/types.ts'
import { HOUR_MS, frameIndexAt, truckPositionAt } from './timeline.ts'

const F0 = Date.UTC(2026, 11, 13, 15)
const FRAMES = Array.from({ length: 49 }, (_, index) => F0 + index * HOUR_MS)
const MINUTE_MS = 60_000

describe('frameIndexAt', () => {
  it.each([
    ['40 minutes before the first frame', F0 - 40 * MINUTE_MS, 0],
    ['the first frame', F0, 0],
    ['one minute after the first frame', F0 + MINUTE_MS, 1],
    ['one hour after the first frame', F0 + 60 * MINUTE_MS, 1],
    ['after the last frame', F0 + 60 * HOUR_MS, 48],
  ])('maps %s to the covering frame', (_, timeMs, expected) => {
    expect(frameIndexAt(FRAMES, timeMs)).toBe(expected)
  })
})

describe('truckPositionAt', () => {
  const samples: PositionSample[] = [
    [0, -105, 39],
    [100, -104, 40],
    [300, -102, 40],
  ]

  it('stays at the origin before departure', () => {
    expect(truckPositionAt(samples, -50)).toEqual({ lng: -105, lat: 39, arrived: false })
  })

  it('interpolates linearly between samples', () => {
    const position = truckPositionAt(samples, 200)

    expect(position.lng).toBeCloseTo(-103, 9)
    expect(position.lat).toBeCloseTo(40, 9)
    expect(position.arrived).toBe(false)
  })

  it('reports arrival at and after the final sample', () => {
    expect(truckPositionAt(samples, 300)).toEqual({ lng: -102, lat: 40, arrived: true })
    expect(truckPositionAt(samples, 9_999)).toEqual({ lng: -102, lat: 40, arrived: true })
  })

  it('never produces NaN when two samples share a timestamp', () => {
    const duplicated: PositionSample[] = [
      [0, -105, 39],
      [100, -104, 40],
      [100, -103.5, 40],
      [200, -103, 40],
    ]

    const position = truckPositionAt(duplicated, 100)

    expect(Number.isNaN(position.lng)).toBe(false)
    expect(Number.isNaN(position.lat)).toBe(false)
  })
})
