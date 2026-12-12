import styles from './App.module.css'

export function App() {
  return (
    <div className={styles.layout}>
      <aside className={styles.panel} aria-label="Trip planner">
        <header className={styles.header}>
          <h1 className={styles.title}>Truck Route Safety Planner</h1>
        </header>
      </aside>
      <main className={styles.mapArea} aria-label="Map" />
    </div>
  )
}
