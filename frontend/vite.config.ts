import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  devtools: {
    apply: 'serve',
  },
  plugins: [react()],
  build: {
    // maplibre-gl alone is ~1.1 MB minified; it is lazy-loaded into its own chunk.
    chunkSizeWarningLimit: 1200,
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
    env: { TZ: 'America/Chicago' },
    restoreMocks: true,
    unstubGlobals: true,
    unstubEnvs: true,
  },
})
