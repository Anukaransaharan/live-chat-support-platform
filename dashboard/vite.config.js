import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const { API_HOST } = loadEnv(mode, '..', 'API_HOST')
  const { API_PROXY_TARGET, VITE_API_BASE_URL } = loadEnv(mode, process.cwd(), ['API_', 'VITE_API_'])
  const target = API_PROXY_TARGET || API_HOST || 'http://localhost:8080'
  return {
    plugins: [react()],
    define: mode === 'development' && !VITE_API_BASE_URL ? {
      'import.meta.env.VITE_API_BASE_URL': JSON.stringify(target),
    } : {},
    server: {
      proxy: {
        '/api': { target, ws: true },
      },
    },
  }
})
