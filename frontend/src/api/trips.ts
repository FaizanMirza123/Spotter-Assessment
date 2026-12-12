import { fetchJson } from './http.ts'
import type { PlanRequest, PlanResponse } from './types.ts'

export function planTrip(request: PlanRequest): Promise<PlanResponse> {
  return fetchJson<PlanResponse>('/api/trips/plan', {
    method: 'POST',
    body: JSON.stringify(request),
  })
}
