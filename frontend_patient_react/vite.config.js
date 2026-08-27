import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/patients': 'http://localhost:8000',
      '/vitals': 'http://localhost:8000',
      '/symptoms': 'http://localhost:8000',
      '/triage': 'http://localhost:8000',
      '/reports': 'http://localhost:8000',
      '/telemedicine': 'http://localhost:8000',
      '/voice': 'http://localhost:8000'
    }
  }
})
