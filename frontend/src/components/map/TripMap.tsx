import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef, useState } from 'react'
import { AttributionControl, Map, NavigationControl, type MapRef } from 'react-map-gl/maplibre'
import type { Bounds } from '../../domain/routeGeojson.ts'
import { loadMapLibrary } from './mapLibrary.ts'
import {
  ATTRIBUTION,
  FIT_PADDING,
  INITIAL_VIEW,
  OPENFREEMAP_STYLE,
  firstSymbolLayerId,
} from './mapStyle.ts'
import styles from './TripMap.module.css'

interface TripMapProps {
  bounds: Bounds | null
}

export function TripMap({ bounds }: TripMapProps) {
  const mapRef = useRef<MapRef>(null)
  const [, setLabelLayerId] = useState<string | undefined>()

  useEffect(() => {
    if (bounds) {
      mapRef.current?.fitBounds(bounds, { padding: FIT_PADDING, duration: 800 })
    }
  }, [bounds])

  return (
    <div className={styles.container}>
      <Map
        ref={mapRef}
        mapLib={loadMapLibrary}
        initialViewState={INITIAL_VIEW}
        mapStyle={OPENFREEMAP_STYLE}
        attributionControl={false}
        onLoad={(event) => setLabelLayerId(firstSymbolLayerId(event.target))}
      >
        <NavigationControl position="bottom-right" showCompass={false} />
        <AttributionControl position="bottom-right" compact customAttribution={ATTRIBUTION} />
      </Map>
    </div>
  )
}
