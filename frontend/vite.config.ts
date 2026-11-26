import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/auth': 'http://127.0.0.1:8000',
      '/users': 'http://127.0.0.1:8000',
      '/orders': 'http://127.0.0.1:8000',
      '/tickets': 'http://127.0.0.1:8000',
      '/refunds': 'http://127.0.0.1:8000',
      '/escalations': 'http://127.0.0.1:8000',
    }
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/setupTests.ts',
  },
})
