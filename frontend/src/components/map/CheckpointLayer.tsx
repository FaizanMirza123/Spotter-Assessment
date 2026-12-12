import type { ExpressionSpecification } from 'maplibre-gl'
import { memo, useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { RouteDto } from '../../api/types.ts'
import { KNOWN_RISK_LEVELS, RISK_META } from '../../domain/risk.ts'
import { checkpointsGeoJson } from '../../domain/routeGeojson.ts'
import { LAYER_IDS, SOURCE_IDS } from './mapStyle.ts'

const CHECKPOINT_COLOR = [
  'match',
  ['get', 'risk_level'],
  ...KNOWN_RISK_LEVELS.flatMap((level) => [level, RISK_META[level].color]),
  RISK_META.unknown.color,
] as unknown as ExpressionSpecification

const CHECKPOINT_RADIUS: ExpressionSpecification = [
  'case',
  ['boolean', ['feature-state', 'hover'], false],
  7,
  5,
]

interface CheckpointLayerProps {
  route: RouteDto | undefined
  beforeId: string | undefined
}

export const CheckpointLayer = memo(function CheckpointLayer({
  route,
  beforeId,
}: CheckpointLayerProps) {
  const data = useMemo(() => checkpointsGeoJson(route), [route])

  return (
    <Source id={SOURCE_IDS.checkpoints} type="geojson" data={data} promoteId="index">
      <Layer
        id={LAYER_IDS.checkpoints}
        type="circle"
        beforeId={beforeId}
        paint={{
          'circle-radius': CHECKPOINT_RADIUS,
          'circle-color': CHECKPOINT_COLOR,
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 2,
        }}
      />
    </Source>
  )
})
