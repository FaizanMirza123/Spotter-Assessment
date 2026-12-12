import { describe, expect, it } from 'vitest'
import { planFixture } from '../test/fixtures/index.ts'
import {
  checkpointsGeoJson,
  riskSegmentsGeoJson,
  routeBounds,
  routeLinesGeoJson,
  trucksGeoJson,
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

describe('trucksGeoJson', () => {
  it('places one truck per route and flags selection and arrival', () => {
    const arrivalSeconds = Math.max(...routes.map((route) => route.duration_s))
    const startFeatures = trucksGeoJson(routes, selected.id, 0).features
    const endFeatures = trucksGeoJson(routes, selected.id, arrivalSeconds + 60).features

    expect(startFeatures.map((feature) => feature.geometry.coordinates)).toEqual(
      routes.map((route) => [route.position_samples[0][1], route.position_samples[0][2]]),
    )
    expect(startFeatures.map((feature) => feature.properties.selected)).toEqual(
      routes.map((route) => route.id === selected.id),
    )
    expect(startFeatures.every((feature) => !feature.properties.arrived)).toBe(true)
    expect(endFeatures.every((feature) => feature.properties.arrived)).toBe(true)
  })
})

