import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

// Vite does not bundle MapLibre's worker automatically (OpenFreeMap's Vite instructions);
// loading the library lazily keeps it out of the initial bundle.
export const loadMapLibrary = import('maplibre-gl').then((maplibre) => {
  maplibre.setWorkerUrl(workerUrl)
  return maplibre
})
