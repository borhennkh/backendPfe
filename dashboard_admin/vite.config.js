import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Route through the API gateway (HTTPS), which forwards /admin/* to the
      // core service. secure:false accepts the gateway's self-signed dev cert.
      '/admin': {
        target: 'https://localhost',
        changeOrigin: true,
        secure: false,
      }
    }
  }
})
