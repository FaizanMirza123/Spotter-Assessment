import { useCallback, useRef, type RefObject } from 'react'
import type { MapLayerMouseEvent, MapRef } from 'react-map-gl/maplibre'

interface HoveredFeature {
  source: string
  id: string | number
}

export function useFeatureHover(mapRef: RefObject<MapRef | null>, layerId: string) {
  const hovered = useRef<HoveredFeature | null>(null)

  const clear = useCallback(() => {
    const map = mapRef.current?.getMap()
    if (map && hovered.current && map.getSource(hovered.current.source)) {
      map.setFeatureState(hovered.current, { hover: false })
    }
    hovered.current = null
  }, [mapRef])

  const update = useCallback(
    (event: MapLayerMouseEvent) => {
      const feature = event.features?.find((candidate) => candidate.layer.id === layerId)
      if (hovered.current && feature?.id === hovered.current.id) {
        return
      }
      clear()
      if (feature?.id !== undefined) {
        hovered.current = { source: feature.source, id: feature.id }
        mapRef.current?.getMap().setFeatureState(hovered.current, { hover: true })
      }
    },
    [clear, layerId, mapRef],
  )

  return { update, clear }
}
