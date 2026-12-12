import { memo, useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { RouteDto } from '../../api/types.ts'
import { trucksGeoJson } from '../../domain/routeGeojson.ts'
import { HOUR_MS } from '../../domain/timeline.ts'
import { ALTERNATE_ROUTE_COLOR, LAYER_IDS, SOURCE_IDS, TRUCK_COLOR } from './mapStyle.ts'

interface TruckLayerProps {
  routes: readonly RouteDto[]
  selectedId: string | null
  offsetHours: number
}

export const TruckLayer = memo(function TruckLayer({
  routes,
  selectedId,
  offsetHours,
}: TruckLayerProps) {
  const data = useMemo(
    () => trucksGeoJson(routes, selectedId, (offsetHours * HOUR_MS) / 1000),
    [routes, selectedId, offsetHours],
  )

  return (
    <Source id={SOURCE_IDS.trucks} type="geojson" data={data}>
      <Layer
        id={LAYER_IDS.trucks}
        type="circle"
        paint={{
          'circle-radius': ['case', ['get', 'selected'], 8, 6],
          'circle-color': ['case', ['get', 'selected'], TRUCK_COLOR, ALTERNATE_ROUTE_COLOR],
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 3,
        }}
      />
      <Layer
        id={LAYER_IDS.truckLabels}
        type="symbol"
        filter={['all', ['get', 'arrived'], ['get', 'selected']]}
        layout={{
          'text-field': 'Arrived',
          'text-font': ['Noto Sans Regular'],
          'text-size': 12,
          'text-offset': [0, -1.6],
          'text-allow-overlap': true,
        }}
        paint={{
          'text-color': '#202124',
          'text-halo-color': '#ffffff',
          'text-halo-width': 1.5,
        }}
      />
    </Source>
  )
})
