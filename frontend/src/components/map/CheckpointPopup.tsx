import { Popup } from 'react-map-gl/maplibre'
import type { CheckpointDto } from '../../api/types.ts'
import { CheckpointDetails } from './CheckpointDetails.tsx'
import styles from './CheckpointPopup.module.css'

interface CheckpointPopupProps {
  checkpoint: CheckpointDto
  onClose: () => void
}

export function CheckpointPopup({ checkpoint, onClose }: CheckpointPopupProps) {
  return (
    <Popup
      longitude={checkpoint.lng}
      latitude={checkpoint.lat}
      anchor="bottom"
      offset={12}
      maxWidth="320px"
      closeOnClick={false}
      className={styles.popup}
      onClose={onClose}
    >
      <CheckpointDetails checkpoint={checkpoint} />
    </Popup>
  )
}
