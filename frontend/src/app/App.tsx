import { useCallback, useMemo, useState } from 'react'
import type { PlanRequest, PlanResponse } from '../api/types.ts'
import { ErrorMessage } from '../components/feedback/ErrorMessage.tsx'
import { LoadingOverlay } from '../components/feedback/LoadingOverlay.tsx'
import { MapStatus } from '../components/feedback/MapStatus.tsx'
import { MapLegend } from '../components/map/MapLegend.tsx'
import { TripMap } from '../components/map/TripMap.tsx'
import { RecommendationBanner } from '../components/routes/RecommendationBanner.tsx'
import { RouteList } from '../components/routes/RouteList.tsx'
import { HeatmapVariablePicker } from '../components/timeline/HeatmapVariablePicker.tsx'
import { TimeSlider } from '../components/timeline/TimeSlider.tsx'
import { TripForm } from '../components/trip-form/TripForm.tsx'
import type { HeatmapVariable } from '../domain/heatmap.ts'
import { routeBounds } from '../domain/routeGeojson.ts'
import { HOUR_MS, MAX_OFFSET_HOURS, frameIndexAt } from '../domain/timeline.ts'
import { useBackendWarmup } from '../hooks/useBackendWarmup.ts'
import { useCorridorWeather } from '../hooks/useCorridorWeather.ts'
import { usePlanTrip } from '../hooks/usePlanTrip.ts'
import { usePlayback } from '../hooks/usePlayback.ts'
import styles from './App.module.css'

interface RouteSelection {
  plan: PlanResponse | null
  routeId: string | null
}

export function App() {
  useBackendWarmup()
  const planMutation = usePlanTrip()
  const plan = planMutation.data ?? null
  const corridorQuery = useCorridorWeather(plan)
  const playback = usePlayback()
  const [selection, setSelection] = useState<RouteSelection>({ plan: null, routeId: null })
  const [heatmapVariable, setHeatmapVariable] = useState<HeatmapVariable>('risk')
  const selectedRouteId =
    selection.plan === plan ? selection.routeId : (plan?.recommended_route_id ?? null)
  const bounds = useMemo(() => (plan ? routeBounds(plan.routes) : null), [plan])
  const recommended = plan?.routes.find((route) => route.id === plan.recommended_route_id)
  const departureMs = plan ? Date.parse(plan.departure_time) : 0
  const frameTimesMs = useMemo(
    () => corridorQuery.data?.frame_times.map((time) => Date.parse(time)) ?? [],
    [corridorQuery.data],
  )
  const frame = frameIndexAt(frameTimesMs, departureMs + playback.offsetHours * HOUR_MS)
  const forecastTimeMs = frameTimesMs.length > 0 ? frameTimesMs[frame] : null

  const selectRoute = useCallback(
    (routeId: string) => setSelection({ plan, routeId }),
    [plan],
  )

  const { mutate } = planMutation
  const { reset: resetPlayback } = playback
  const submitPlan = useCallback(
    (request: PlanRequest) => {
      resetPlayback()
      mutate(request)
    },
    [mutate, resetPlayback],
  )

  return (
    <div className={styles.layout}>
      <aside className={styles.panel} aria-label="Trip planner">
        <header className={styles.header}>
          <h1 className={styles.title}>Truck Route Safety Planner</h1>
          <p className={styles.subtitle}>
            Compare up to three truck routes by the forecast weather along the way.
          </p>
        </header>
        <TripForm pending={planMutation.isPending} onSubmit={submitPlan} />
        {planMutation.isPending && <LoadingOverlay message="Finding safe routes and checking the forecast…" />}
        {planMutation.isError && <ErrorMessage error={planMutation.error} />}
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
      <main className={styles.mapArea} aria-label="Map" data-has-timeline={plan !== null}>
        <TripMap
          plan={plan}
          bounds={bounds}
          selectedRouteId={selectedRouteId}
          onSelectRoute={selectRoute}
          corridor={corridorQuery.data}
          heatmapVariable={heatmapVariable}
          frame={frame}
          offsetHours={playback.offsetHours}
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
            <div className={styles.legend}>
              <MapLegend variable={heatmapVariable} loadWeightLb={plan.load_weight_lb} />
            </div>
            <div className={styles.timeline}>
              <TimeSlider
                offsetHours={playback.offsetHours}
                maxHours={MAX_OFFSET_HOURS}
                departureMs={departureMs}
                forecastTimeMs={forecastTimeMs}
                playing={playback.playing}
                onChange={playback.seek}
                onTogglePlay={playback.togglePlaying}
              />
            </div>
          </>
        )}
      </main>
    </div>
  )
}
