import { fileURLToPath, URL } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const showcase = env.VITE_SHOWCASE === '1'
  const marketTarget = env.VITE_MARKET_TARGET || 'http://127.0.0.1:8080'
  const aiTarget = env.VITE_AI_TARGET || 'http://127.0.0.1:8000'
  const proxy = {
    '/api': {
      target: marketTarget,
      changeOrigin: true,
    },
    '/ai-api': {
      target: aiTarget,
      changeOrigin: true,
      rewrite: (path: string) => path.replace(/^\/ai-api/, '/api'),
    },
    '/ai-health': {
      target: aiTarget,
      changeOrigin: true,
      rewrite: () => '/health',
    },
  }

  return {
    plugins: [vue()],
    base: env.VITE_BASE || (showcase ? '/campus-secondhand-ai-platform/' : '/'),
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      port: 5173,
      strictPort: true,
      proxy,
    },
    preview: {
      port: 4173,
      proxy,
    },
  }
})
