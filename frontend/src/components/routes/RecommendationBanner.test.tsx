import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { planFixture } from '../../test/fixtures/index.ts'
import { RecommendationBanner } from './RecommendationBanner.tsx'

const recommended = planFixture.routes.find(
  (route) => route.id === planFixture.recommended_route_id,
)
const label = recommended?.label ?? ''

describe('RecommendationBanner', () => {
  it('shows the recommended label and the reason verbatim', () => {
    render(
      <RecommendationBanner
        routeLabel={label}
        reason={planFixture.recommendation_reason}
        notices={[]}
      />,
    )

    expect(screen.getByText(label)).toBeInTheDocument()
    expect(screen.getByText(planFixture.recommendation_reason)).toBeInTheDocument()
  })

  it('lists notices when present and renders no list when empty', () => {
    const notice = 'Only 2 distinct truck routes were found between these points.'
    const { rerender } = render(
      <RecommendationBanner routeLabel={label} reason="reason" notices={[notice]} />,
    )

    expect(screen.getByRole('listitem')).toHaveTextContent(notice)

    rerender(<RecommendationBanner routeLabel={label} reason="reason" notices={[]} />)

    expect(screen.queryByRole('list')).not.toBeInTheDocument()
  })
})
