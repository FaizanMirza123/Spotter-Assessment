import { useCallback, useEffect, useRef, useState } from 'react'
import { MAX_OFFSET_HOURS } from '../domain/timeline.ts'

export const MS_PER_SIMULATED_HOUR = 500

export interface Playback {
  offsetHours: number
  playing: boolean
  seek: (hours: number) => void
  togglePlaying: () => void
  reset: () => void
}

export function usePlayback(maxHours = MAX_OFFSET_HOURS): Playback {
  const [offsetHours, setOffsetHours] = useState(0)
  const [playing, setPlaying] = useState(false)
  const offsetRef = useRef(0)

  const seek = useCallback(
    (hours: number) => {
      const clamped = Math.min(Math.max(hours, 0), maxHours)
      offsetRef.current = clamped
      setOffsetHours(clamped)
    },
    [maxHours],
  )

  const togglePlaying = useCallback(() => {
    if (!playing && offsetRef.current >= maxHours) {
      seek(0)
    }
    setPlaying((current) => !current)
  }, [maxHours, playing, seek])

  const reset = useCallback(() => {
    setPlaying(false)
    seek(0)
  }, [seek])

  useEffect(() => {
    if (!playing) {
      return
    }
    let frameId = 0
    let last = performance.now()
    const tick = (now: number) => {
      const next = Math.min(maxHours, offsetRef.current + (now - last) / MS_PER_SIMULATED_HOUR)
      last = now
      offsetRef.current = next
      setOffsetHours(next)
      if (next >= maxHours) {
        setPlaying(false)
        return
      }
      frameId = requestAnimationFrame(tick)
    }
    frameId = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frameId)
  }, [maxHours, playing])

  return { offsetHours, playing, seek, togglePlaying, reset }
}
