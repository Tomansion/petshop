import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Local dev: proxy /api (REST + WebSocket) to the FastAPI backend.
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 8011,
    proxy: { '/api': { target: 'http://127.0.0.1:8010', changeOrigin: true, ws: true } },
  },
})
