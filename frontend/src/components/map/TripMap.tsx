import 'maplibre-gl/dist/maplibre-gl.css'
import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AttributionControl,
  Map,
  NavigationControl,
  type MapLayerMouseEvent,
  type MapRef,
} from 'react-map-gl/maplibre'
import type { CorridorResponse, PlanResponse } from '../../api/types.ts'
import type { HeatmapVariable } from '../../domain/heatmap.ts'
import type { Bounds } from '../../domain/routeGeojson.ts'
import { useFeatureHover } from '../../hooks/useFeatureHover.ts'
import { CheckpointLayer } from './CheckpointLayer.tsx'
import { CheckpointPopup } from './CheckpointPopup.tsx'
import { EndpointMarkers } from './EndpointMarkers.tsx'
import { HeatmapLayer } from './HeatmapLayer.tsx'
import { loadMapLibrary } from './mapLibrary.ts'
import {
  ATTRIBUTION,
  FIT_PADDING,
  INITIAL_VIEW,
  INTERACTIVE_LAYERS,
  LAYER_IDS,
  OPENFREEMAP_STYLE,
  firstSymbolLayerId,
} from './mapStyle.ts'
import { RouteLayers } from './RouteLayers.tsx'
import { TruckLayer } from './TruckLayer.tsx'
import styles from './TripMap.module.css'

interface TripMapProps {
  plan: PlanResponse | null
  bounds: Bounds | null
  selectedRouteId: string | null
  onSelectRoute: (routeId: string) => void
  corridor: CorridorResponse | undefined
  heatmapVariable: HeatmapVariable
  frame: number
  offsetHours: number
}

interface OpenCheckpoint {
  plan: PlanResponse
  routeId: string
  index: number
}

export function TripMap({
  plan,
  bounds,
  selectedRouteId,
  onSelectRoute,
  corridor,
  heatmapVariable,
  frame,
  offsetHours,
}: TripMapProps) {
  const mapRef = useRef<MapRef>(null)
  const [loaded, setLoaded] = useState(false)
  const [labelLayerId, setLabelLayerId] = useState<string | undefined>()
  const [hovering, setHovering] = useState(false)
  const [openCheckpoint, setOpenCheckpoint] = useState<OpenCheckpoint | null>(null)
  const checkpointHover = useFeatureHover(mapRef, LAYER_IDS.checkpoints)

  const selectedRoute = plan?.routes.find((route) => route.id === selectedRouteId)
  const popupCheckpoint =
    openCheckpoint?.plan === plan && openCheckpoint?.routeId === selectedRouteId
      ? selectedRoute?.checkpoints.find((checkpoint) => checkpoint.index === openCheckpoint.index)
      : undefined

  useEffect(() => {
    if (bounds) {
      mapRef.current?.fitBounds(bounds, { padding: FIT_PADDING, duration: 800 })
    }
  }, [bounds])

  const handleClick = useCallback(
    (event: MapLayerMouseEvent) => {
      const feature = event.features?.[0]
      if (!feature || !plan || !selectedRouteId) {
        return
      }
      if (feature.layer.id === LAYER_IDS.checkpoints && typeof feature.id === 'number') {
        setOpenCheckpoint({ plan, routeId: selectedRouteId, index: feature.id })
        return
      }
      const routeId = feature.properties?.route_id
      if (typeof routeId === 'string') {
        onSelectRoute(routeId)
      }
    },
    [onSelectRoute, plan, selectedRouteId],
  )

  const coordinates = plan?.routes[0]?.geometry.coordinates

  return (
    <div className={styles.container}>
      <Map
        ref={mapRef}
        mapLib={loadMapLibrary}
        initialViewState={INITIAL_VIEW}
        mapStyle={OPENFREEMAP_STYLE}
        attributionControl={false}
        interactiveLayerIds={loaded ? INTERACTIVE_LAYERS : undefined}
        cursor={hovering ? 'pointer' : undefined}
        onLoad={(event) => {
          setLabelLayerId(firstSymbolLayerId(event.target))
          setLoaded(true)
        }}
        onClick={handleClick}
        onMouseMove={checkpointHover.update}
        onMouseEnter={() => setHovering(true)}
        onMouseLeave={() => {
          setHovering(false)
          checkpointHover.clear()
        }}
      >
        {loaded && plan && (
          <>
            <RouteLayers routes={plan.routes} selectedId={selectedRouteId} beforeId={labelLayerId} />
            <CheckpointLayer route={selectedRoute} beforeId={labelLayerId} />
            {corridor && (
              <HeatmapLayer
                corridor={corridor}
                cellSizeDeg={plan.corridor.cell_size_deg}
                variable={heatmapVariable}
                frame={frame}
              />
            )}
            <TruckLayer routes={plan.routes} selectedId={selectedRouteId} offsetHours={offsetHours} />
          </>
        )}
        {coordinates && coordinates.length > 0 && (
          <EndpointMarkers origin={coordinates[0]} destination={coordinates[coordinates.length - 1]} />
        )}
        {popupCheckpoint && (
          <CheckpointPopup checkpoint={popupCheckpoint} onClose={() => setOpenCheckpoint(null)} />
        )}
        <NavigationControl position="bottom-right" showCompass={false} />
        <AttributionControl position="bottom-right" compact customAttribution={ATTRIBUTION} />
      </Map>
    </div>
  )
}
