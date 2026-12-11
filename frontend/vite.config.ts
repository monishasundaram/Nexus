import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // NEXUS_API_URL lets the end-to-end tests point the dev server at a backend on another port.
  server: { proxy: { '/api': process.env.NEXUS_API_URL ?? 'http://localhost:8000' } },
})