import { vi, type Mock } from 'vitest'

type FetchHandler = (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

export function stubFetch(handler: FetchHandler): Mock<FetchHandler> {
  const mock = vi.fn(handler)
  vi.stubGlobal('fetch', mock)
  return mock
}
