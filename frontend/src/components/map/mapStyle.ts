import type { Map as MapLibreMap } from 'maplibre-gl'

export const OPENFREEMAP_STYLE = 'https://tiles.openfreemap.org/styles/positron'

export const INITIAL_VIEW = { longitude: -98.58, latitude: 39.83, zoom: 3.6 }

export const ATTRIBUTION = 'Weather data by Open-Meteo.com (CC BY 4.0) · Routing © HERE'

export const FIT_PADDING = { top: 60, right: 72, bottom: 140, left: 60 }

export const SOURCE_IDS = {
  heatmap: 'corridor-heatmap',
  routes: 'routes',
  riskSegments: 'risk-segments',
  checkpoints: 'checkpoints',
  trucks: 'trucks',
} as const

export const LAYER_IDS = {
  heatmap: 'corridor-heatmap',
  alternatesCasing: 'route-alternates-casing',
  alternates: 'route-alternates',
  selectedCasing: 'route-selected-casing',
  riskSegments: 'route-risk-segments',
  checkpoints: 'checkpoints',
  trucks: 'trucks',
  truckLabels: 'truck-labels',
} as const

export const INTERACTIVE_LAYERS = [
  LAYER_IDS.checkpoints,
  LAYER_IDS.alternatesCasing,
  LAYER_IDS.alternates,
]

export const ALTERNATE_ROUTE_COLOR = '#9aa0a6'

export const TRUCK_COLOR = '#1a73e8'

export function firstSymbolLayerId(map: MapLibreMap): string | undefined {
  return map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
}
