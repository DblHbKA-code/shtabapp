import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg'],
      manifest: {
        name: 'Штаб СО КубГАУ',
        short_name: 'Штаб СО',
        description: 'Мероприятия, отряды, отчётность и бойцовка Штаба студенческих отрядов КубГАУ',
        lang: 'ru',
        theme_color: '#b91c1c',
        background_color: '#ffffff',
        display: 'standalone',
        start_url: '/',
        icons: [
          { src: 'icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any maskable' },
        ],
      },
      workbox: {
        // API не кэшируем, чтобы не показывать устаревшие данные
        navigateFallbackDenylist: [/^\/api/, /^\/admin/, /^\/media/],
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
