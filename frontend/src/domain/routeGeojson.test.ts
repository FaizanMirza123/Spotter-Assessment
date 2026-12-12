import { describe, expect, it } from 'vitest'
import { planFixture } from '../test/fixtures/index.ts'
import {
  checkpointsGeoJson,
  riskSegmentsGeoJson,
  routeBounds,
  routeLinesGeoJson,
} from './routeGeojson.ts'

const routes = planFixture.routes
const selected = routes[1]

describe('route GeoJSON', () => {
  it('creates one line per route flagged with its id and selection', () => {
    const features = routeLinesGeoJson(routes, selected.id).features

    expect(features.map((feature) => feature.properties)).toEqual(
      routes.map((route) => ({ route_id: route.id, selected: route.id === selected.id })),
    )
  })

  it('creates one risk segment feature per segment of the selected route', () => {
    const features = riskSegmentsGeoJson(selected).features

    expect(features).toHaveLength(selected.risk_segments.length)
    expect(features.map((feature) => feature.properties.level)).toEqual(
      selected.risk_segments.map((segment) => segment.level),
    )
  })

  it('creates one checkpoint feature per checkpoint of the selected route', () => {
    const features = checkpointsGeoJson(selected).features

    expect(features).toHaveLength(selected.checkpoints.length)
    expect(features[0].properties).toEqual({
      index: selected.checkpoints[0].index,
      risk_level: selected.checkpoints[0].risk_level,
    })
  })

  it('computes bounds containing every route coordinate', () => {
    const [[west, south], [east, north]] = routeBounds(routes)

    for (const route of routes) {
      for (const [lng, lat] of route.geometry.coordinates) {
        expect(lng).toBeGreaterThanOrEqual(west)
        expect(lng).toBeLessThanOrEqual(east)
        expect(lat).toBeGreaterThanOrEqual(south)
        expect(lat).toBeLessThanOrEqual(north)
      }
    }
  })
})
