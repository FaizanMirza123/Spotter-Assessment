import type { FeatureCollection, LineString, Point } from 'geojson'
import type { LngLat, RiskLevelName, RouteDto } from '../api/types.ts'

export interface RouteLineProperties {
  route_id: string
  selected: boolean
}

export interface RiskSegmentProperties {
  level: RiskLevelName
}

export interface CheckpointProperties {
  index: number
  risk_level: RiskLevelName
}

export type Bounds = [LngLat, LngLat]

export function routeLinesGeoJson(
  routes: readonly RouteDto[],
  selectedId: string | null,
): FeatureCollection<LineString, RouteLineProperties> {
  return {
    type: 'FeatureCollection',
    features: routes.map((route) => ({
      type: 'Feature',
      geometry: route.geometry,
      properties: { route_id: route.id, selected: route.id === selectedId },
    })),
  }
}

export function riskSegmentsGeoJson(
  route: RouteDto | undefined,
): FeatureCollection<LineString, RiskSegmentProperties> {
  return {
    type: 'FeatureCollection',
    features: (route?.risk_segments ?? []).map((segment) => ({
      type: 'Feature',
      geometry: { type: 'LineString', coordinates: segment.coordinates },
      properties: { level: segment.level },
    })),
  }
}

export function checkpointsGeoJson(
  route: RouteDto | undefined,
): FeatureCollection<Point, CheckpointProperties> {
  return {
    type: 'FeatureCollection',
    features: (route?.checkpoints ?? []).map((checkpoint) => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [checkpoint.lng, checkpoint.lat] },
      properties: { index: checkpoint.index, risk_level: checkpoint.risk_level },
    })),
  }
}

export function routeBounds(routes: readonly RouteDto[]): Bounds {
  let west = Infinity
  let south = Infinity
  let east = -Infinity
  let north = -Infinity
  for (const route of routes) {
    for (const [lng, lat] of route.geometry.coordinates) {
      west = Math.min(west, lng)
      east = Math.max(east, lng)
      south = Math.min(south, lat)
      north = Math.max(north, lat)
    }
  }
  return [
    [west, south],
    [east, north],
  ]
}
