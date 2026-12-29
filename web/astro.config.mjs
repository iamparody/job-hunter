// @ts-check
import { defineConfig } from 'astro/config';
import { AstroPWAIntegration as AstroPWA } from '@vite-pwa/astro';

export default defineConfig({
  integrations: [
    AstroPWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'Job Hunter',
        short_name: 'JobHunter',
        description: 'Remote jobs, Nairobi meetups and career tools — all in one place.',
        theme_color: '#0F172A',
        background_color: '#0F172A',
        display: 'standalone',
        start_url: '/',
        icons: [
          { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any maskable' },
        ],
      },
      workbox: {
        // network-first for pages and data (always want fresh jobs/events)
        runtimeCaching: [
          {
            urlPattern: /\/(jobs|events|companies|projects|meetups)?$/,
            handler: 'NetworkFirst',
            options: { cacheName: 'pages', networkTimeoutSeconds: 5 },
          },
          {
            urlPattern: /\.json$/,
            handler: 'NetworkFirst',
            options: { cacheName: 'data', networkTimeoutSeconds: 5 },
          },
        ],
        // cache-first for static assets (fonts, css, js)
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
      },
      devOptions: { enabled: false },
    }),
  ],
});
