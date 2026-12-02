import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      // свой service worker (src/sw.ts): кэш интерфейса + Web Push
      strategies: 'injectManifest',
      srcDir: 'src',
      filename: 'sw.ts',
      registerType: 'autoUpdate',
      injectRegister: 'auto',
      includeAssets: ['icon.svg', 'apple-touch-icon.png', 'badge-96.png'],
      injectManifest: {
        globPatterns: ['**/*.{js,css,html,svg,png,webp,woff2}'],
      },
      manifest: {
        name: 'Штаб СО КубГАУ',
        short_name: 'Штаб СО',
        description: 'Мероприятия, отряды, отчётность и бойцовка Штаба студенческих отрядов КубГАУ',
        lang: 'ru',
        theme_color: '#b91c1c',
        background_color: '#ffffff',
        display: 'standalone',
        orientation: 'portrait',
        start_url: '/',
        scope: '/',
        icons: [
          { src: 'pwa-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'pwa-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'pwa-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
          { src: 'icon.svg', sizes: 'any', type: 'image/svg+xml' },
        ],
        shortcuts: [
          { name: 'Мероприятия', url: '/events', icons: [{ src: 'pwa-192.png', sizes: '192x192' }] },
          { name: 'Моя бойцовка', url: '/profile', icons: [{ src: 'pwa-192.png', sizes: '192x192' }] },
        ],
      },
      devOptions: {
        // в режиме разработки service worker тоже работает - для проверки push
        enabled: true,
        type: 'module',
      },
    }),
  ],
  server: {
    // Запросы к API и админке проксируются на Django (manage.py runserver)
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/media': 'http://127.0.0.1:8000',
      '/admin': 'http://127.0.0.1:8000',
      '/static': 'http://127.0.0.1:8000',
    },
  },
})
