import styles from './LoadingOverlay.module.css'

interface LoadingOverlayProps {
  message: string
}

export function LoadingOverlay({ message }: LoadingOverlayProps) {
  return (
    <div className={styles.overlay} role="status" aria-live="polite">
      <div className={styles.track} aria-hidden="true">
        <span className={styles.bar} />
      </div>
      <p className={styles.message}>{message}</p>
    </div>
  )
}
