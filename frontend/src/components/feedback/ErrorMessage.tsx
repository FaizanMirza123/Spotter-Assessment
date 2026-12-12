import { describeApiError } from '../../domain/apiErrorText.ts'
import { InfoIcon } from '../icons/Icons.tsx'
import styles from './ErrorMessage.module.css'

interface ErrorMessageProps {
  error: unknown
}

export function ErrorMessage({ error }: ErrorMessageProps) {
  const { title, details } = describeApiError(error)

  return (
    <div className={styles.error} role="status" aria-live="polite">
      <InfoIcon className={styles.icon} />
      <div className={styles.body}>
        <p className={styles.title}>{title}</p>
        {details.length > 0 && (
          <ul className={styles.details}>
            {details.map((detail) => (
              <li key={detail}>{detail}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
