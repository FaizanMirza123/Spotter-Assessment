import { useCallback, useMemo, useState } from 'react'
import type { PlanResponse } from '../api/types.ts'
import { MapStatus } from '../components/feedback/MapStatus.tsx'
import { MapLegend } from '../components/map/MapLegend.tsx'
import { TripMap } from '../components/map/TripMap.tsx'
import { RecommendationBanner } from '../components/routes/RecommendationBanner.tsx'
import { RouteList } from '../components/routes/RouteList.tsx'
import { HeatmapVariablePicker } from '../components/timeline/HeatmapVariablePicker.tsx'
import { TripForm } from '../components/trip-form/TripForm.tsx'
import type { HeatmapVariable } from '../domain/heatmap.ts'
import { routeBounds } from '../domain/routeGeojson.ts'
import { useCorridorWeather } from '../hooks/useCorridorWeather.ts'
import { usePlanTrip } from '../hooks/usePlanTrip.ts'
import styles from './App.module.css'

interface RouteSelection {
  plan: PlanResponse | null
  routeId: string | null
}

export function App() {
  const planMutation = usePlanTrip()
  const plan = planMutation.data ?? null
  const corridorQuery = useCorridorWeather(plan)
  const [selection, setSelection] = useState<RouteSelection>({ plan: null, routeId: null })
  const [heatmapVariable, setHeatmapVariable] = useState<HeatmapVariable>('risk')
  const selectedRouteId =
    selection.plan === plan ? selection.routeId : (plan?.recommended_route_id ?? null)
  const bounds = useMemo(() => (plan ? routeBounds(plan.routes) : null), [plan])
  const recommended = plan?.routes.find((route) => route.id === plan.recommended_route_id)
  const frame = 0

  const selectRoute = useCallback(
    (routeId: string) => setSelection({ plan, routeId }),
    [plan],
  )

  return (
    <div className={styles.layout}>
      <aside className={styles.panel} aria-label="Trip planner">
        <header className={styles.header}>
          <h1 className={styles.title}>Truck Route Safety Planner</h1>
        </header>
        <TripForm pending={planMutation.isPending} onSubmit={planMutation.mutate} />
        {plan && recommended && (
          <>
            <RecommendationBanner
              routeLabel={recommended.label}
              reason={plan.recommendation_reason}
              notices={plan.notices}
            />
            <RouteList
              routes={plan.routes}
              recommendedId={plan.recommended_route_id}
              selectedId={selectedRouteId}
              onSelect={selectRoute}
            />
          </>
        )}
      </aside>
      <main className={styles.mapArea} aria-label="Map">
        <TripMap
          plan={plan}
          bounds={bounds}
          selectedRouteId={selectedRouteId}
          onSelectRoute={selectRoute}
          corridor={corridorQuery.data}
          heatmapVariable={heatmapVariable}
          frame={frame}
        />
        {plan && (
          <>
            <div className={styles.topCenter}>
              {corridorQuery.isFetching && <MapStatus tone="info" message="Loading weather…" />}
              {corridorQuery.isError && (
                <MapStatus tone="error" message="Weather layer unavailable; routes are still shown" />
              )}
            </div>
            <div className={styles.topRight}>
              <HeatmapVariablePicker value={heatmapVariable} onChange={setHeatmapVariable} />
            </div>
            <div className={styles.bottomLeft}>
              <MapLegend variable={heatmapVariable} loadWeightLb={plan.load_weight_lb} />
            </div>
          </>
        )}
      </main>
    </div>
  )
}
