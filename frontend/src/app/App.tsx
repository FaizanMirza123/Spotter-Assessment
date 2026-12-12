import { usePlanTrip } from '../hooks/usePlanTrip.ts'
import { TripForm } from '../components/trip-form/TripForm.tsx'
import styles from './App.module.css'

export function App() {
  const planMutation = usePlanTrip()

  return (
    <div className={styles.layout}>
      <aside className={styles.panel} aria-label="Trip planner">
        <header className={styles.header}>
          <h1 className={styles.title}>Truck Route Safety Planner</h1>
        </header>
        <TripForm pending={planMutation.isPending} onSubmit={planMutation.mutate} />
      </aside>
      <main className={styles.mapArea} aria-label="Map" />
    </div>
  )
}
