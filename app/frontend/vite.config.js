import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// The build output goes straight into the FastAPI static folder so the API and
// SPA are served by a single Azure App Service ("the web app").
export default defineConfig({
  plugins: [vue()],
  build: {
    outDir: '../backend/app/static',
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    // During local dev, proxy API calls to the FastAPI dev server.
    proxy: {
      '/api': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
    },
  },
})
