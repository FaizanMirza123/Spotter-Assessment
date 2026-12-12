import { describe, expect, it } from 'vitest'
import { formatDuration, formatMiles, formatOffset } from './format.ts'

describe('formatDuration', () => {
  it.each([
    [0, '0h 00m'],
    [59, '0h 01m'],
    [3599, '1h 00m'],
    [50_520, '14h 02m'],
  ])('formats %d seconds as %s', (seconds, expected) => {
    expect(formatDuration(seconds)).toBe(expected)
  })
})

describe('formatMiles', () => {
  it.each([
    [0.04, '0.0 mi'],
    [1003.45, '1,003.5 mi'],
  ])('formats %d miles as %s', (miles, expected) => {
    expect(formatMiles(miles)).toBe(expected)
  })
})

describe('formatOffset', () => {
  it.each([
    [0, '+0h 00m'],
    [1.25, '+1h 15m'],
    [48, '+48h 00m'],
  ])('formats %d hours as %s', (hours, expected) => {
    expect(formatOffset(hours)).toBe(expected)
  })
})
