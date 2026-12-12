import { describe, expect, it, vi } from 'vitest'
import { jsonResponse, stubFetch } from '../test/fetchStub.ts'
import { validationErrorFixture } from '../test/fixtures/index.ts'
import { ApiError, fetchJson } from './http.ts'

async function caught(promise: Promise<unknown>): Promise<unknown> {
  try {
    await promise
  } catch (error) {
    return error
  }
  throw new Error('expected the promise to reject')
}

describe('fetchJson', () => {
  it('returns parsed JSON for 2xx', async () => {
    stubFetch(async () => jsonResponse({ status: 'ok' }))

    await expect(fetchJson('/api/health')).resolves.toEqual({ status: 'ok' })
  })

  it('prefixes VITE_API_BASE_URL read at call time', async () => {
    const fetchMock = stubFetch(async () => jsonResponse({ status: 'ok' }))
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example')

    await fetchJson('/api/health')

    expect(fetchMock).toHaveBeenCalledWith('https://api.example/api/health', expect.anything())
  })

  it('throws ApiError with envelope fields for a recorded validation error', async () => {
    const { status, body } = validationErrorFixture
    stubFetch(async () => jsonResponse(body, status))

    const error = await caught(fetchJson('/api/trips/plan'))

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      code: body.error.code,
      message: body.error.message,
      details: body.error.details,
      status: 400,
    })
  })

  it('throws network_error when fetch rejects', async () => {
    stubFetch(async () => {
      throw new TypeError('Failed to fetch')
    })

    await expect(fetchJson('/api/health')).rejects.toMatchObject({ code: 'network_error' })
  })

  it('throws unexpected_response for a non-envelope error body', async () => {
    stubFetch(
      async () =>
        new Response('<html>Bad gateway</html>', {
          status: 502,
          headers: { 'Content-Type': 'text/html' },
        }),
    )

    await expect(fetchJson('/api/health')).rejects.toMatchObject({
      code: 'unexpected_response',
      status: 502,
    })
  })

  it('rethrows AbortError unchanged', async () => {
    const abortError = new DOMException('The operation was aborted.', 'AbortError')
    stubFetch(async () => {
      throw abortError
    })

    await expect(fetchJson('/api/health')).rejects.toBe(abortError)
  })
})
