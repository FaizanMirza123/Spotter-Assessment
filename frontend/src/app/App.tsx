import { useCallback, useMemo, useState } from 'react'
import { TripMap } from '../components/map/TripMap.tsx'
import { RecommendationBanner } from '../components/routes/RecommendationBanner.tsx'
import { RouteList } from '../components/routes/RouteList.tsx'
import { TripForm } from '../components/trip-form/TripForm.tsx'
import type { PlanResponse } from '../api/types.ts'
import { routeBounds } from '../domain/routeGeojson.ts'
import { usePlanTrip } from '../hooks/usePlanTrip.ts'
import styles from './App.module.css'

interface RouteSelection {
  plan: PlanResponse | null
  routeId: string | null
}

export function App() {
  const planMutation = usePlanTrip()
  const plan = planMutation.data ?? null
  const [selection, setSelection] = useState<RouteSelection>({ plan: null, routeId: null })
  const selectedRouteId =
    selection.plan === plan ? selection.routeId : (plan?.recommended_route_id ?? null)
  const bounds = useMemo(() => (plan ? routeBounds(plan.routes) : null), [plan])
  const recommended = plan?.routes.find((route) => route.id === plan.recommended_route_id)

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
        />
      </main>
    </div>
  )
}
