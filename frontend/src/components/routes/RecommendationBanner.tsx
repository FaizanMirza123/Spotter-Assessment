import { memo } from 'react'
import { InfoIcon } from '../icons/Icons.tsx'
import styles from './RecommendationBanner.module.css'

interface RecommendationBannerProps {
  routeLabel: string
  reason: string
  notices: readonly string[]
}

export const RecommendationBanner = memo(function RecommendationBanner({
  routeLabel,
  reason,
  notices,
}: RecommendationBannerProps) {
  return (
    <section className={styles.banner} aria-label="Recommendation">
      <p className={styles.title}>
        Recommended: <strong>{routeLabel}</strong>
      </p>
      <p className={styles.reason}>{reason}</p>
      {notices.length > 0 && (
        <ul className={styles.notices}>
          {notices.map((notice) => (
            <li key={notice} className={styles.notice}>
              <InfoIcon className={styles.noticeIcon} />
              <span>{notice}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
})
