import { memo } from 'react'
import { Marker } from 'react-map-gl/maplibre'
import type { LngLat } from '../../api/types.ts'
import { DestinationPinIcon } from '../icons/Icons.tsx'
import styles from './EndpointMarkers.module.css'

interface EndpointMarkersProps {
  origin: LngLat
  destination: LngLat
}

export const EndpointMarkers = memo(function EndpointMarkers({
  origin,
  destination,
}: EndpointMarkersProps) {
  return (
    <>
      <Marker longitude={origin[0]} latitude={origin[1]} anchor="center">
        <span className={styles.origin} role="img" aria-label="Origin" />
      </Marker>
      <Marker longitude={destination[0]} latitude={destination[1]} anchor="bottom">
        <span role="img" aria-label="Destination">
          <DestinationPinIcon className={styles.destination} />
        </span>
      </Marker>
    </>
  )
})
