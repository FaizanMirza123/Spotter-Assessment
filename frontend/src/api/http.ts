import type { ApiErrorEnvelope } from './types.ts'

export class ApiError extends Error {
  readonly code: string
  readonly details: Record<string, unknown> | undefined
  readonly status: number | undefined

  constructor(code: string, message: string, details?: Record<string, unknown>, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.details = details
    this.status = status
  }
}

function isEnvelope(body: unknown): body is ApiErrorEnvelope {
  if (typeof body !== 'object' || body === null || !('error' in body)) {
    return false
  }
  const { error } = body as { error: unknown }
  return (
    typeof error === 'object' &&
    error !== null &&
    typeof (error as { code?: unknown }).code === 'string' &&
    typeof (error as { message?: unknown }).message === 'string'
  )
}

async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json()
  } catch {
    return undefined
  }
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

export async function fetchJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? ''
  let response: Response
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...init,
      headers: { Accept: 'application/json', 'Content-Type': 'application/json', ...init.headers },
    })
  } catch (error) {
    if (isAbortError(error)) {
      throw error
    }
    throw new ApiError('network_error', 'Network request failed')
  }
  const body = await readJson(response)
  if (response.ok) {
    return body as T
  }
  if (isEnvelope(body)) {
    const { code, message, details } = body.error
    throw new ApiError(code, message, details, response.status)
  }
  throw new ApiError(
    'unexpected_response',
    `Unexpected response (${response.status})`,
    undefined,
    response.status,
  )
}
