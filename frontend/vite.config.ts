import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Mirror production, where CloudFront routes /api/* to the Lambda:
    // the SPA always calls same-origin /api, so there's no CORS anywhere.
    proxy: {
      // Docker Compose points this at the api service.
      '/api': process.env.API_PROXY_TARGET ?? 'http://localhost:8000',
    },
  },
})
