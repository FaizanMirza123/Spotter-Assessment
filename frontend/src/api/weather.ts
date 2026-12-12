import { fetchJson } from './http.ts'
import type { CorridorRequest, CorridorResponse } from './types.ts'

export function fetchCorridorWeather(
  request: CorridorRequest,
  signal?: AbortSignal,
): Promise<CorridorResponse> {
  return fetchJson<CorridorResponse>('/api/weather/corridor', {
    method: 'POST',
    body: JSON.stringify(request),
    signal,
  })
}
