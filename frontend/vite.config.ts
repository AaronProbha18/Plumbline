import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'
import proxied from './dev-proxy.json' with { type: 'json' }

// Dev only: forward API calls to the backend (prefixes: dev-proxy.json, checked against the routes by a backend test). In production FastAPI serves this UI.
const backend = process.env.VITE_BACKEND ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.join(import.meta.dirname, 'src') } },
  // fixed cap: on high-core machines the default worker count starved each test body (11 workers on 12 cores timed out under load; see #151)
  test: { maxWorkers: 4 },
  server: { proxy: Object.fromEntries(proxied.map((prefix) => [prefix, backend])) },
})
