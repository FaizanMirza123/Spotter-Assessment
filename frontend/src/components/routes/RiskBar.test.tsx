import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { RouteSummaryDto } from '../../api/types.ts'
import { RiskBar } from './RiskBar.tsx'

const SUMMARY: RouteSummaryDto = {
  no_travel_mi: 0,
  severe_mi: 25,
  high_mi: 0,
  moderate_mi: 0,
  low_mi: 75,
  unknown_mi: 0,
  average_risk: 0.75,
  max_level: 'severe',
}

function segments(container: HTMLElement): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>('[data-level]'))
}

describe('RiskBar', () => {
  it('sizes segments proportionally to miles', () => {
    const { container } = render(<RiskBar summary={SUMMARY} />)

    expect(segments(container).map((segment) => segment.style.width)).toEqual(['25%', '75%'])
  })

  it('omits levels with zero miles', () => {
    const { container } = render(<RiskBar summary={SUMMARY} />)

    expect(segments(container).map((segment) => segment.dataset.level)).toEqual(['severe', 'low'])
  })

  it('exposes a text alternative', () => {
    render(<RiskBar summary={SUMMARY} />)

    expect(screen.getByRole('img', { name: 'Severe 25.0 mi, Low 75.0 mi' })).toBeInTheDocument()
  })
})
