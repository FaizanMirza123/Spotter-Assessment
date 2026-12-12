import { skipToken, useQuery } from '@tanstack/react-query'
import type { CorridorResponse, PlanResponse } from '../api/types.ts'
import { fetchCorridorWeather } from '../api/weather.ts'

export function useCorridorWeather(plan: PlanResponse | null) {
  return useQuery<CorridorResponse>({
    queryKey: ['corridor-weather', plan?.departure_time, plan?.load_weight_lb, plan?.corridor],
    queryFn: plan
      ? ({ signal }) =>
          fetchCorridorWeather(
            {
              departure_time: plan.departure_time,
              load_weight_lb: plan.load_weight_lb,
              cell_size_deg: plan.corridor.cell_size_deg,
              cells: plan.corridor.cells,
            },
            signal,
          )
      : skipToken,
    staleTime: Infinity,
  })
}
