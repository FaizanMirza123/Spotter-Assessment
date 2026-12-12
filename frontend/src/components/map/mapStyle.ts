import type { Map as MapLibreMap } from 'maplibre-gl'

export const OPENFREEMAP_STYLE = 'https://tiles.openfreemap.org/styles/positron'

export const INITIAL_VIEW = { longitude: -98.58, latitude: 39.83, zoom: 3.6 }

export const ATTRIBUTION = 'Weather data by Open-Meteo.com (CC BY 4.0) · Routing © HERE'

export const FIT_PADDING = { top: 60, right: 72, bottom: 140, left: 60 }

export function firstSymbolLayerId(map: MapLibreMap): string | undefined {
  return map.getStyle().layers.find((layer) => layer.type === 'symbol')?.id
}
