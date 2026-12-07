import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'
import proxied from './dev-proxy.json' with { type: 'json' }

// Dev only: forward API calls to the backend (prefixes: dev-proxy.json, checked against the routes by a backend test). In production FastAPI serves this UI.
const backend = process.env.VITE_BACKEND ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.join(import.meta.dirname, 'src') } },
  server: { proxy: Object.fromEntries(proxied.map((prefix) => [prefix, backend])) },
})
