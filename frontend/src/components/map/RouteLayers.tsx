import type { ExpressionSpecification } from 'maplibre-gl'
import { memo, useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { RouteDto } from '../../api/types.ts'
import { KNOWN_RISK_LEVELS, RISK_META } from '../../domain/risk.ts'
import { riskSegmentsGeoJson, routeLinesGeoJson } from '../../domain/routeGeojson.ts'
import { ALTERNATE_ROUTE_COLOR, LAYER_IDS, SOURCE_IDS } from './mapStyle.ts'

const RISK_LINE_COLOR = [
  'match',
  ['get', 'level'],
  ...KNOWN_RISK_LEVELS.flatMap((level) => [level, RISK_META[level].color]),
  RISK_META.unknown.color,
] as unknown as ExpressionSpecification

const LINE_LAYOUT = { 'line-cap': 'round', 'line-join': 'round' } as const

interface RouteLayersProps {
  routes: readonly RouteDto[]
  selectedId: string | null
  beforeId: string | undefined
}

export const RouteLayers = memo(function RouteLayers({
  routes,
  selectedId,
  beforeId,
}: RouteLayersProps) {
  const lines = useMemo(() => routeLinesGeoJson(routes, selectedId), [routes, selectedId])
  const segments = useMemo(
    () => riskSegmentsGeoJson(routes.find((route) => route.id === selectedId)),
    [routes, selectedId],
  )

  return (
    <>
      <Source id={SOURCE_IDS.routes} type="geojson" data={lines}>
        <Layer
          id={LAYER_IDS.alternatesCasing}
          type="line"
          beforeId={beforeId}
          filter={['==', ['get', 'selected'], false]}
          layout={LINE_LAYOUT}
          paint={{ 'line-color': '#ffffff', 'line-width': 9 }}
        />
        <Layer
          id={LAYER_IDS.alternates}
          type="line"
          beforeId={beforeId}
          filter={['==', ['get', 'selected'], false]}
          layout={LINE_LAYOUT}
          paint={{ 'line-color': ALTERNATE_ROUTE_COLOR, 'line-width': 5 }}
        />
        <Layer
          id={LAYER_IDS.selectedCasing}
          type="line"
          beforeId={beforeId}
          filter={['==', ['get', 'selected'], true]}
          layout={LINE_LAYOUT}
          paint={{ 'line-color': '#ffffff', 'line-width': 11 }}
        />
      </Source>
      <Source id={SOURCE_IDS.riskSegments} type="geojson" data={segments}>
        <Layer
          id={LAYER_IDS.riskSegments}
          type="line"
          beforeId={beforeId}
          layout={LINE_LAYOUT}
          paint={{ 'line-color': RISK_LINE_COLOR, 'line-width': 6 }}
        />
      </Source>
    </>
  )
})
