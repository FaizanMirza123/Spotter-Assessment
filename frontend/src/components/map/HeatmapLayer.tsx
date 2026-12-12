import { memo, useMemo } from 'react'
import { Layer, Source } from 'react-map-gl/maplibre'
import type { CorridorResponse } from '../../api/types.ts'
import { heatmapFillColor, toHeatmapGeoJson, type HeatmapVariable } from '../../domain/heatmap.ts'
import { LAYER_IDS, SOURCE_IDS } from './mapStyle.ts'

interface HeatmapLayerProps {
  corridor: CorridorResponse
  cellSizeDeg: number
  variable: HeatmapVariable
  frame: number
}

export const HeatmapLayer = memo(function HeatmapLayer({
  corridor,
  cellSizeDeg,
  variable,
  frame,
}: HeatmapLayerProps) {
  const data = useMemo(
    () => toHeatmapGeoJson(corridor.cells, cellSizeDeg),
    [corridor, cellSizeDeg],
  )
  const fillColor = useMemo(() => heatmapFillColor(variable, frame), [variable, frame])

  return (
    <Source id={SOURCE_IDS.heatmap} type="geojson" data={data}>
      <Layer
        id={LAYER_IDS.heatmap}
        type="fill"
        beforeId={LAYER_IDS.alternatesCasing}
        paint={{ 'fill-color': fillColor, 'fill-opacity': 0.45, 'fill-antialias': false }}
      />
    </Source>
  )
})
