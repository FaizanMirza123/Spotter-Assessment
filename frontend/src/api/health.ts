import { fetchJson } from './http.ts'

export interface HealthResponse {
  status: 'ok'
}

export function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return fetchJson<HealthResponse>('/api/health', { signal })
}
