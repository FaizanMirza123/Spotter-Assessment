import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MS_PER_SIMULATED_HOUR, usePlayback } from './usePlayback.ts'

describe('usePlayback', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance', 'Date'] })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('advances one simulated hour per 500 ms while playing', () => {
    const { result } = renderHook(() => usePlayback())

    act(() => result.current.togglePlaying())
    act(() => vi.advanceTimersByTime(MS_PER_SIMULATED_HOUR))

    expect(result.current.playing).toBe(true)
    expect(result.current.offsetHours).toBeCloseTo(1, 1)
  })

  it('stops at 48 hours and reports not playing', () => {
    const { result } = renderHook(() => usePlayback())

    act(() => result.current.togglePlaying())
    act(() => vi.advanceTimersByTime(49 * MS_PER_SIMULATED_HOUR))

    expect(result.current.offsetHours).toBe(48)
    expect(result.current.playing).toBe(false)
  })

  it('does not advance while paused', () => {
    const { result } = renderHook(() => usePlayback())

    act(() => result.current.seek(3))
    act(() => vi.advanceTimersByTime(5 * MS_PER_SIMULATED_HOUR))

    expect(result.current.offsetHours).toBe(3)
    expect(result.current.playing).toBe(false)
  })

  it('restarts from the beginning when played at the end', () => {
    const { result } = renderHook(() => usePlayback())

    act(() => result.current.seek(48))
    act(() => result.current.togglePlaying())

    expect(result.current.offsetHours).toBe(0)
    expect(result.current.playing).toBe(true)
  })
})
