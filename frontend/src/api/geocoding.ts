import { fetchJson } from './http.ts'
import type { SuggestResponse } from './types.ts'

export function suggestPlaces(query: string, signal?: AbortSignal): Promise<SuggestResponse> {
  const params = new URLSearchParams({ q: query })
  return fetchJson<SuggestResponse>(`/api/geocode/suggest?${params.toString()}`, { signal })
}
