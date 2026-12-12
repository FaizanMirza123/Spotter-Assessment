import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ApiError } from '../../api/http.ts'
import { validationErrorFixture } from '../../test/fixtures/index.ts'
import { ErrorMessage } from './ErrorMessage.tsx'

describe('ErrorMessage', () => {
  it.each([
    ['route_not_found', 'No truck route was found between these places'],
    ['upstream_rate_limited', 'Weather/route provider is busy; retry in a minute'],
    ['upstream_unavailable', 'Weather/route provider is unavailable; please try again shortly'],
    ['throttled', 'Too many requests; please wait a moment and try again'],
    ['network_error', "Can't reach the server; check your connection and try again"],
    ['unexpected_response', 'Something went wrong; please try again'],
  ])('explains %s', (code, text) => {
    render(<ErrorMessage error={new ApiError(code, 'server message')} />)

    expect(screen.getByText(text)).toBeInTheDocument()
  })

  it('shows the provider explanation for route_not_found', () => {
    const message = "Route calculation failed: Couldn't match origin."
    render(<ErrorMessage error={new ApiError('route_not_found', message)} />)

    expect(screen.getByText(message)).toBeInTheDocument()
  })

  it('lists field messages for validation_error', () => {
    const { body, status } = validationErrorFixture
    const error = new ApiError(body.error.code, body.error.message, body.error.details, status)

    render(<ErrorMessage error={error} />)

    expect(screen.getByRole('listitem')).toHaveTextContent(
      `Load weight: ${(body.error.details?.load_weight_lb as string[])[0]}`,
    )
  })

  it('announces errors politely', () => {
    render(<ErrorMessage error={new ApiError('throttled', 'slow down')} />)

    expect(screen.getByRole('status')).toHaveAttribute('aria-live', 'polite')
  })
})
