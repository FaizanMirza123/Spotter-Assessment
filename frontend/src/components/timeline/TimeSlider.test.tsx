import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { TimeSlider } from './TimeSlider.tsx'

const DEPARTURE_MS = Date.parse('2026-12-13T15:00:00Z')

function Harness({ onChange, onTogglePlay }: { onChange: (h: number) => void; onTogglePlay: () => void }) {
  const [offset, setOffset] = useState(0)
  const [playing, setPlaying] = useState(false)
  return (
    <TimeSlider
      offsetHours={offset}
      maxHours={48}
      departureMs={DEPARTURE_MS}
      forecastTimeMs={DEPARTURE_MS}
      playing={playing}
      onChange={(hours) => {
        onChange(hours)
        setOffset(hours)
      }}
      onTogglePlay={() => {
        onTogglePlay()
        setPlaying((current) => !current)
      }}
    />
  )
}

function setup() {
  const onChange = vi.fn()
  const onTogglePlay = vi.fn()
  render(<Harness onChange={onChange} onTogglePlay={onTogglePlay} />)
  return { onChange, onTogglePlay, slider: screen.getByRole('slider') }
}

describe('TimeSlider', () => {
  it('advances 15 minutes with ArrowRight', async () => {
    const { onChange, slider } = setup()

    slider.focus()
    await userEvent.keyboard('{ArrowRight}')

    expect(onChange).toHaveBeenLastCalledWith(0.25)
    expect(screen.getByRole('status')).toHaveTextContent('+0h 15m')
  })

  it('jumps to 48 hours with End', async () => {
    const { onChange, slider } = setup()

    slider.focus()
    await userEvent.keyboard('{End}')

    expect(onChange).toHaveBeenLastCalledWith(48)
    expect(screen.getByRole('status')).toHaveTextContent('+48h 00m')
  })

  it('toggles playback with the play button', async () => {
    const { onTogglePlay } = setup()
    const play = screen.getByRole('button', { name: 'Play forecast' })

    expect(play).toHaveAttribute('aria-pressed', 'false')
    await userEvent.click(play)

    expect(onTogglePlay).toHaveBeenCalledTimes(1)
    expect(play).toHaveAttribute('aria-pressed', 'true')
  })
})
