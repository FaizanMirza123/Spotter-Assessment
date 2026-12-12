import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../api/health.ts'

// The free hosting tier sleeps when idle; pinging on load wakes it while the user fills the form.
export function useBackendWarmup(): void {
  useQuery({
    queryKey: ['backend-health'],
    queryFn: ({ signal }) => fetchHealth(signal),
    staleTime: Infinity,
    retry: 2,
  })
}
