import {
  Color,
  createExpression,
  type StylePropertySpecification,
} from '@maplibre/maplibre-gl-style-spec'
import { describe, expect, it } from 'vitest'
import type { CorridorCellDto, RiskLevelName } from '../api/types.ts'
import { heatmapFillColor, toHeatmapGeoJson, type HeatmapVariable } from './heatmap.ts'
import { RISK_META } from './risk.ts'

const FILL_COLOR_SPEC: StylePropertySpecification = {
  type: 'color',
  'property-type': 'data-driven',
  expression: { interpolated: false, parameters: ['zoom', 'feature'] },
  transition: false,
  overridable: false,
}

function colorFor(
  variable: HeatmapVariable,
  frame: number,
  properties: Record<string, unknown>,
): Color {
  const parsed = createExpression(heatmapFillColor(variable, frame), 'fill-color', FILL_COLOR_SPEC)
  if (parsed.result !== 'success') {
    throw new Error(JSON.stringify(parsed.value))
  }
  return parsed.value.evaluate({ zoom: 0 }, { type: 'Polygon', properties }) as Color
}

function levelColor(level: RiskLevelName): Color | undefined {
  return Color.parse(RISK_META[level].color)
}

const CELL: CorridorCellDto = {
  lng: -100.125,
  lat: 40.125,
  risk: ['low', 'unknown'],
  gust_mph: [12.5, null],
  rain_in_hr: [0, null],
  snow_in_hr: [0.2, null],
}

describe('toHeatmapGeoJson', () => {
  it('builds one closed square per cell', () => {
    const [feature] = toHeatmapGeoJson([CELL], 0.25).features
    const ring = feature.geometry.coordinates[0]

    expect(ring).toHaveLength(5)
    expect(ring[0]).toEqual(ring[4])
    expect(ring.slice(0, 4)).toEqual([
      [-100.25, 40],
      [-100, 40],
      [-100, 40.25],
      [-100.25, 40.25],
    ])
  })

  it('flattens frame arrays into scalar keys and keeps nulls', () => {
    const [feature] = toHeatmapGeoJson([CELL], 0.25).features

    expect(feature.properties).toEqual({
      r0: 'low',
      r1: 'unknown',
      g0: 12.5,
      g1: null,
      p0: 0,
      p1: null,
      s0: 0.2,
      s1: null,
    })
  })
})

describe('heatmapFillColor', () => {
  it.each([
    [24.99, 'low'],
    [25, 'moderate'],
    [55, 'no_travel'],
  ] as const)('colours a %d mph gust as %s', (gust, level) => {
    expect(colorFor('gust', 0, { g0: gust })).toEqual(levelColor(level))
  })

  it.each([
    [0.25, 'high'],
    [1.0, 'severe'],
    [1.0001, 'no_travel'],
  ] as const)('colours %d in/hr of rain as %s', (rain, level) => {
    expect(colorFor('rain', 0, { p0: rain })).toEqual(levelColor(level))
  })

  it.each([
    [3.0, 'severe'],
    [3.01, 'no_travel'],
  ] as const)('colours %d in/hr of snow as %s', (snow, level) => {
    expect(colorFor('snow', 0, { s0: snow })).toEqual(levelColor(level))
  })

  it.each([
    ['severe', 'severe'],
    ['unknown', 'unknown'],
  ] as const)('colours the %s risk level', (risk, level) => {
    expect(colorFor('risk', 0, { r0: risk })).toEqual(levelColor(level))
  })

  it('leaves missing values transparent', () => {
    expect(colorFor('gust', 0, { g0: null })).toEqual(Color.transparent)
  })

  it('reads the requested frame', () => {
    expect(colorFor('gust', 3, { g2: 60, g3: 10 })).toEqual(levelColor('low'))
  })
})
