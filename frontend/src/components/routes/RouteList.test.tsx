import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { formatDuration, formatMiles } from '../../domain/format.ts'
import { planFixture } from '../../test/fixtures/index.ts'
import { RouteList } from './RouteList.tsx'

const { routes, recommended_route_id: recommendedId } = planFixture

function renderList(selectedId: string | null = recommendedId) {
  const onSelect = vi.fn()
  render(
    <RouteList
      routes={routes}
      recommendedId={recommendedId}
      selectedId={selectedId}
      onSelect={onSelect}
    />,
  )
  return onSelect
}

describe('RouteList', () => {
  it('renders one card per route with rank, distance and duration', () => {
    renderList()

    const cards = screen.getAllByRole('button')
    expect(cards).toHaveLength(routes.length)
    routes.forEach((route, index) => {
      const card = within(cards[index])
      expect(card.getByText(`#${route.rank}`)).toBeInTheDocument()
      expect(card.getByText(`(${formatMiles(route.distance_mi)})`)).toBeInTheDocument()
      expect(card.getByText(formatDuration(route.duration_s))).toBeInTheDocument()
    })
  })

  it('marks only the recommended route as recommended', () => {
    renderList()

    const badges = screen.getAllByText(/^Recommended/)
    expect(badges).toHaveLength(1)
    const recommended = routes.find((route) => route.id === recommendedId)
    expect(badges[0].closest('button')).toHaveTextContent(recommended?.label ?? '')
  })

  it('selects a route on click and reflects the selection', async () => {
    const other = routes.find((route) => route.id !== recommendedId)
    const onSelect = renderList()

    await userEvent.click(screen.getByRole('button', { name: new RegExp(other?.label ?? '') }))

    expect(onSelect).toHaveBeenCalledWith(other?.id)
    const pressed = screen.getAllByRole('button', { pressed: true })
    expect(pressed).toHaveLength(1)
    expect(pressed[0]).toHaveTextContent(`#${routes.find((r) => r.id === recommendedId)?.rank}`)
  })
})
