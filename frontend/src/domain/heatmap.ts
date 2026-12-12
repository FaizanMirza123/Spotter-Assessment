import type { ExpressionSpecification } from 'maplibre-gl'
import type { Feature, FeatureCollection, Polygon } from 'geojson'
import type { CorridorCellDto } from '../api/types.ts'
import {
  GUST_BOUNDS_MPH,
  KNOWN_RISK_LEVELS,
  RAIN_BOUNDS_IN_HR,
  RISK_META,
  SNOW_BOUNDS_IN_HR,
  type UpperBound,
} from './risk.ts'

export type HeatmapVariable = 'risk' | 'gust' | 'rain' | 'snow'

export type HeatmapProperties = Record<string, string | number | null>

export const TRANSPARENT = 'rgba(0, 0, 0, 0)'

const PROPERTY_PREFIX: Record<HeatmapVariable, string> = {
  risk: 'r',
  gust: 'g',
  rain: 'p',
  snow: 's',
}

const BOUNDS: Record<Exclude<HeatmapVariable, 'risk'>, readonly UpperBound[]> = {
  gust: GUST_BOUNDS_MPH,
  rain: RAIN_BOUNDS_IN_HR,
  snow: SNOW_BOUNDS_IN_HR,
}

function propertyKey(variable: HeatmapVariable, frame: number): string {
  return `${PROPERTY_PREFIX[variable]}${frame}`
}

function flatten(prefix: string, values: ReadonlyArray<string | number | null>): HeatmapProperties {
  return Object.fromEntries(values.map((value, index) => [`${prefix}${index}`, value]))
}

function cellSquare(cell: CorridorCellDto, half: number): Polygon {
  const west = cell.lng - half
  const east = cell.lng + half
  const south = cell.lat - half
  const north = cell.lat + half
  return {
    type: 'Polygon',
    coordinates: [
      [
        [west, south],
        [east, south],
        [east, north],
        [west, north],
        [west, south],
      ],
    ],
  }
}

// MapLibre flattens nested properties into strings, so every frame gets its own scalar key.
export function toHeatmapGeoJson(
  cells: readonly CorridorCellDto[],
  cellSizeDeg: number,
): FeatureCollection<Polygon, HeatmapProperties> {
  const half = cellSizeDeg / 2
  const features: Feature<Polygon, HeatmapProperties>[] = cells.map((cell) => ({
    type: 'Feature',
    geometry: cellSquare(cell, half),
    properties: {
      ...flatten(PROPERTY_PREFIX.risk, cell.risk),
      ...flatten(PROPERTY_PREFIX.gust, cell.gust_mph),
      ...flatten(PROPERTY_PREFIX.rain, cell.rain_in_hr),
      ...flatten(PROPERTY_PREFIX.snow, cell.snow_in_hr),
    },
  }))
  return { type: 'FeatureCollection', features }
}

function riskColor(key: string): ExpressionSpecification {
  const expression = [
    'match',
    ['get', key],
    ...KNOWN_RISK_LEVELS.flatMap((level) => [level, RISK_META[level].color]),
    'unknown',
    RISK_META.unknown.color,
    TRANSPARENT,
  ]
  return expression as unknown as ExpressionSpecification
}

function thresholdColor(key: string, bounds: readonly UpperBound[]): ExpressionSpecification {
  const value = ['to-number', ['get', key]]
  const branches = bounds.flatMap((bound, index) => [
    [bound.inclusive ? '<=' : '<', value, bound.limit],
    RISK_META[KNOWN_RISK_LEVELS[index]].color,
  ])
  const expression = [
    'case',
    ['!=', ['typeof', ['get', key]], 'number'],
    TRANSPARENT,
    ...branches,
    RISK_META.no_travel.color,
  ]
  return expression as unknown as ExpressionSpecification
}

export function heatmapFillColor(variable: HeatmapVariable, frame: number): ExpressionSpecification {
  const key = propertyKey(variable, frame)
  return variable === 'risk' ? riskColor(key) : thresholdColor(key, BOUNDS[variable])
}
