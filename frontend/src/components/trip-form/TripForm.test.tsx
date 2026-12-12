import { fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { jsonResponse, stubFetch } from '../../test/fetchStub.ts'
import { geocodeFixture } from '../../test/fixtures/index.ts'
import { renderWithQuery } from '../../test/renderWithQuery.tsx'
import { TripForm } from './TripForm.tsx'

type User = ReturnType<typeof userEvent.setup>

function setup(pending = false) {
  stubFetch(async () => jsonResponse(geocodeFixture))
  const onSubmit = vi.fn()
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
  renderWithQuery(<TripForm pending={pending} onSubmit={onSubmit} />)
  return { onSubmit, user }
}

async function pickPlace(user: User, name: 'Origin' | 'Destination', optionIndex: number) {
  await user.type(screen.getByRole('combobox', { name }), 'Denver')
  const options = await screen.findAllByRole('option')
  await user.click(options[optionIndex])
}

function setDeparture(value: string) {
  fireEvent.change(screen.getByLabelText('Leave at'), { target: { value } })
}

async function submit(user: User) {
  await user.click(screen.getByRole('button', { name: 'Find safest routes' }))
}

describe('TripForm', () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    vi.setSystemTime(new Date('2026-12-12T12:10:00Z'))
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('defaults to the next full local hour and 25-mile spacing', () => {
    setup()

    expect(screen.getByLabelText('Leave at')).toHaveValue('2026-12-12T07:00')
    expect(screen.getByRole('radio', { name: '25 mi' })).toBeChecked()
  })

  it('requires picking a suggestion', async () => {
    const { onSubmit, user } = setup()

    await user.type(screen.getByRole('combobox', { name: 'Origin' }), 'Denver')
    await submit(user)

    expect(screen.getAllByText('Pick a suggestion from the list').length).toBeGreaterThan(0)
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('rejects load outside 0–80,000 lb', async () => {
    const { user } = setup()

    await user.type(screen.getByLabelText('Load weight (lb)'), '80001')
    await submit(user)

    expect(screen.getByText('Load must be between 0 and 80,000 lb')).toBeInTheDocument()
  })

  it('rejects departures more than 15 minutes in the past', async () => {
    const { user } = setup()

    setDeparture('2026-12-12T05:50')
    await submit(user)

    expect(
      screen.getByText("Departure can't be more than 15 minutes in the past"),
    ).toBeInTheDocument()
  })

  it('rejects identical origin and destination', async () => {
    const { onSubmit, user } = setup()

    await pickPlace(user, 'Origin', 0)
    await pickPlace(user, 'Destination', 0)
    await user.type(screen.getByLabelText('Load weight (lb)'), '42000')
    await submit(user)

    expect(screen.getByText('Origin and destination must be different places')).toBeInTheDocument()
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('submits the exact API payload', async () => {
    const { onSubmit, user } = setup()
    const [origin, destination] = geocodeFixture.suggestions

    await pickPlace(user, 'Origin', 0)
    await pickPlace(user, 'Destination', 1)
    setDeparture('2026-12-13T08:00')
    await user.type(screen.getByLabelText('Load weight (lb)'), '42000')
    await user.click(screen.getByRole('radio', { name: '50 mi' }))
    await submit(user)

    expect(onSubmit).toHaveBeenCalledWith({
      origin: { label: origin.label, lat: origin.lat, lng: origin.lng },
      destination: { label: destination.label, lat: destination.lat, lng: destination.lng },
      departure_time: '2026-12-13T14:00:00.000Z',
      load_weight_lb: 42_000,
      checkpoint_interval_mi: 50,
    })
  })

  it('disables submit and shows "Planning…" while pending', () => {
    setup(true)

    expect(screen.getByRole('button', { name: 'Planning…' })).toBeDisabled()
  })
})
