import { useQuery } from '@tanstack/react-query'
import { fetchHealth } from '../api/health.ts'

// The serverless backend starts cold after idle time; pinging on load warms it while the user fills the form.
export function useBackendWarmup(): void {
  useQuery({
    queryKey: ['backend-health'],
    queryFn: ({ signal }) => fetchHealth(signal),
    staleTime: Infinity,
    retry: 2,
  })
}
