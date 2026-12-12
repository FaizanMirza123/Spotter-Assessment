import { act, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { PlaceInput } from '../../api/types.ts'
import { jsonResponse, stubFetch } from '../../test/fetchStub.ts'
import { geocodeFixture } from '../../test/fixtures/index.ts'
import { renderWithQuery } from '../../test/renderWithQuery.tsx'
import { LocationInput } from './LocationInput.tsx'

function Harness({ onChange }: { onChange: (place: PlaceInput | null) => void }) {
  const [value, setValue] = useState<PlaceInput | null>(null)
  return (
    <LocationInput
      label="Origin"
      placeholder="Choose starting point"
      value={value}
      onChange={(place) => {
        onChange(place)
        setValue(place)
      }}
    />
  )
}

function setup() {
  const fetchMock = stubFetch(async () => jsonResponse(geocodeFixture))
  const onChange = vi.fn()
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
  renderWithQuery(<Harness onChange={onChange} />)
  const input = screen.getByRole('combobox', { name: 'Origin' })
  return { fetchMock, onChange, user, input }
}

async function advance(ms: number) {
  await act(() => vi.advanceTimersByTimeAsync(ms))
}

describe('LocationInput', () => {
  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('does not request suggestions for fewer than 3 characters', async () => {
    const { fetchMock, user, input } = setup()

    await user.type(input, 'De')
    await advance(300)

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('requests once after the 250 ms debounce', async () => {
    const { fetchMock, user, input } = setup()

    await user.type(input, 'Denv')
    await advance(300)

    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(fetchMock.mock.calls[0][0]).toBe('/api/geocode/suggest?q=Denv')
  })

  it('selects a suggestion with ArrowDown and Enter', async () => {
    const { onChange, user, input } = setup()
    const [first] = geocodeFixture.suggestions

    await user.type(input, 'Denver')
    await screen.findAllByRole('option')
    await user.keyboard('{ArrowDown}{Enter}')

    expect(onChange).toHaveBeenLastCalledWith({ label: first.label, lat: first.lat, lng: first.lng })
    expect(input).toHaveAttribute('aria-expanded', 'false')
    expect(input).toHaveValue(first.label)
  })

  it('moves aria-activedescendant with the highlighted option', async () => {
    const { user, input } = setup()

    await user.type(input, 'Denver')
    const options = await screen.findAllByRole('option')
    await user.keyboard('{ArrowDown}')
    expect(input).toHaveAttribute('aria-activedescendant', options[0].id)
    await user.keyboard('{ArrowDown}')
    expect(input).toHaveAttribute('aria-activedescendant', options[1].id)
  })

  it('closes without selecting on Escape', async () => {
    const { onChange, user, input } = setup()

    await user.type(input, 'Denver')
    await screen.findAllByRole('option')
    await user.keyboard('{ArrowDown}{Escape}')

    expect(input).toHaveAttribute('aria-expanded', 'false')
    expect(onChange).not.toHaveBeenCalled()
  })

  it('clears the selection when the user types again', async () => {
    const { onChange, user, input } = setup()

    await user.type(input, 'Denver')
    await screen.findAllByRole('option')
    await user.keyboard('{ArrowDown}{Enter}')
    await user.type(input, 'x')

    expect(onChange).toHaveBeenLastCalledWith(null)
  })

  it('never looks up the label that was just selected', async () => {
    const { fetchMock, user, input } = setup()
    const [first] = geocodeFixture.suggestions

    await user.type(input, 'Denver')
    await screen.findAllByRole('option')
    await user.keyboard('{ArrowDown}{Enter}')
    await advance(300)
    await user.type(input, 'x')
    await advance(300)

    const selectedLabelUrl = `/api/geocode/suggest?${new URLSearchParams({ q: first.label })}`
    expect(fetchMock.mock.calls.map(([url]) => url)).not.toContain(selectedLabelUrl)
  })
})
