import styles from './MapStatus.module.css'

interface MapStatusProps {
  message: string
  tone: 'info' | 'error'
}

export function MapStatus({ message, tone }: MapStatusProps) {
  return (
    <p className={styles.status} data-tone={tone} role="status" aria-live="polite">
      {tone === 'info' && <span className={styles.spinner} aria-hidden="true" />}
      {message}
    </p>
  )
}
