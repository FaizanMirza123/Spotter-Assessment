import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { CheckpointDto } from '../../api/types.ts'
import {
  formatInchesPerHour,
  formatLocalDateTime,
  formatMph,
} from '../../domain/format.ts'
import { planFixture } from '../../test/fixtures/index.ts'
import { CheckpointDetails } from './CheckpointDetails.tsx'

const RECORDED: CheckpointDto = planFixture.routes[0].checkpoints[1]

function renderWith(changes: Partial<CheckpointDto> = {}) {
  render(<CheckpointDetails checkpoint={{ ...RECORDED, ...changes }} />)
}

function valueFor(term: 'Wind' | 'Rain' | 'Snow'): string {
  return screen.getByText(term, { selector: 'dt' }).nextElementSibling?.textContent ?? ''
}

describe('CheckpointDetails', () => {
  it('shows ETA, mile marker and weather values with units', () => {
    renderWith()

    expect(screen.getByText(`Mile ${RECORDED.distance_mi.toFixed(1)}`)).toBeInTheDocument()
    expect(screen.getByText(`ETA ${formatLocalDateTime(RECORDED.eta)}`)).toBeInTheDocument()
    expect(valueFor('Wind')).toContain(formatMph(RECORDED.weather.gust_mph))
    expect(valueFor('Rain')).toBe(formatInchesPerHour(RECORDED.weather.rain_in_hr))
    expect(valueFor('Snow')).toBe(formatInchesPerHour(RECORDED.weather.snow_in_hr))
  })

  it('explains the 30,000 lb load rule', () => {
    renderWith({ load_rule_applied: 'wind_45_54_over_30000_lb' })

    expect(
      screen.getByText('Load > 30,000 lb raises 45–54 mph gusts to No Travel'),
    ).toBeInTheDocument()
  })

  it('explains the 40,000 lb load rule', () => {
    renderWith({ load_rule_applied: 'wind_35_44_over_40000_lb' })

    expect(screen.getByText('Load > 40,000 lb raises 35–44 mph gusts to Severe')).toBeInTheDocument()
  })

  it('notes sustained wind when gust is unavailable', () => {
    renderWith({ wind_metric: 'sustained' })

    expect(screen.getByText('(sustained; gust unavailable)')).toBeInTheDocument()
  })

  it('explains beyond-forecast unknowns', () => {
    renderWith({ unknown_reason: 'beyond_forecast', risk_level: 'unknown' })

    expect(screen.getByText('Forecast not available this far ahead')).toBeInTheDocument()
  })
})
