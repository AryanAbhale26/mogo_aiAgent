/// <reference types="vitest/config" />
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The dev server forwards /api, /health and /ready to FastAPI, so the browser
// only talks to one address and no API keys ever reach frontend code.
const backend = process.env.BACKEND_URL ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': backend,
      '/health': backend,
      '/ready': backend,
    },
  },
  test: {
    environment: 'jsdom',
    globals: true, // lets Testing Library clean up the page after every test by itself
    // Running test files in parallel workers is flaky on Windows ("failed to find the runner").
    fileParallelism: false,
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
