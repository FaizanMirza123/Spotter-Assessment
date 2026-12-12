import 'maplibre-gl/dist/maplibre-gl.css'
import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AttributionControl,
  Map,
  NavigationControl,
  type MapLayerMouseEvent,
  type MapRef,
} from 'react-map-gl/maplibre'
import type { PlanResponse } from '../../api/types.ts'
import type { Bounds } from '../../domain/routeGeojson.ts'
import { EndpointMarkers } from './EndpointMarkers.tsx'
import { loadMapLibrary } from './mapLibrary.ts'
import {
  ATTRIBUTION,
  FIT_PADDING,
  INITIAL_VIEW,
  OPENFREEMAP_STYLE,
  ROUTE_CLICK_LAYERS,
  firstSymbolLayerId,
} from './mapStyle.ts'
import { RouteLayers } from './RouteLayers.tsx'
import styles from './TripMap.module.css'

interface TripMapProps {
  plan: PlanResponse | null
  bounds: Bounds | null
  selectedRouteId: string | null
  onSelectRoute: (routeId: string) => void
}

export function TripMap({ plan, bounds, selectedRouteId, onSelectRoute }: TripMapProps) {
  const mapRef = useRef<MapRef>(null)
  const [loaded, setLoaded] = useState(false)
  const [labelLayerId, setLabelLayerId] = useState<string | undefined>()
  const [hovering, setHovering] = useState(false)

  useEffect(() => {
    if (bounds) {
      mapRef.current?.fitBounds(bounds, { padding: FIT_PADDING, duration: 800 })
    }
  }, [bounds])

  const handleClick = useCallback(
    (event: MapLayerMouseEvent) => {
      const routeId = event.features?.[0]?.properties?.route_id
      if (typeof routeId === 'string') {
        onSelectRoute(routeId)
      }
    },
    [onSelectRoute],
  )

  const firstRoute = plan?.routes[0]
  const coordinates = firstRoute?.geometry.coordinates

  return (
    <div className={styles.container}>
      <Map
        ref={mapRef}
        mapLib={loadMapLibrary}
        initialViewState={INITIAL_VIEW}
        mapStyle={OPENFREEMAP_STYLE}
        attributionControl={false}
        interactiveLayerIds={loaded ? ROUTE_CLICK_LAYERS : undefined}
        cursor={hovering ? 'pointer' : undefined}
        onLoad={(event) => {
          setLabelLayerId(firstSymbolLayerId(event.target))
          setLoaded(true)
        }}
        onClick={handleClick}
        onMouseEnter={() => setHovering(true)}
        onMouseLeave={() => setHovering(false)}
      >
        {loaded && plan && (
          <RouteLayers routes={plan.routes} selectedId={selectedRouteId} beforeId={labelLayerId} />
        )}
        {coordinates && coordinates.length > 0 && (
          <EndpointMarkers origin={coordinates[0]} destination={coordinates[coordinates.length - 1]} />
        )}
        <NavigationControl position="bottom-right" showCompass={false} />
        <AttributionControl position="bottom-right" compact customAttribution={ATTRIBUTION} />
      </Map>
    </div>
  )
}
