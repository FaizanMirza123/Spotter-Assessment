import { useMemo } from 'react'
import { TripMap } from '../components/map/TripMap.tsx'
import { TripForm } from '../components/trip-form/TripForm.tsx'
import { routeBounds } from '../domain/routeGeojson.ts'
import { usePlanTrip } from '../hooks/usePlanTrip.ts'
import styles from './App.module.css'

export function App() {
  const planMutation = usePlanTrip()
  const plan = planMutation.data ?? null
  const bounds = useMemo(() => (plan ? routeBounds(plan.routes) : null), [plan])

  return (
    <div className={styles.layout}>
      <aside className={styles.panel} aria-label="Trip planner">
        <header className={styles.header}>
          <h1 className={styles.title}>Truck Route Safety Planner</h1>
        </header>
        <TripForm pending={planMutation.isPending} onSubmit={planMutation.mutate} />
      </aside>
      <main className={styles.mapArea} aria-label="Map">
        <TripMap bounds={bounds} />
      </main>
    </div>
  )
}
