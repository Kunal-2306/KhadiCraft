// vite.config.js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],

  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        // Django routes have no trailing slash — strip it before forwarding
        rewrite: (path) => path.replace(/\/$/, ''),
      },
      '/media': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },

  build: {
    outDir: 'dist',
    sourcemap: false, // disable sourcemaps in production (reduces bundle size ~70%)
    rollupOptions: {
      output: {
        // Split large vendor chunks for better caching
        manualChunks: {
          'vendor-react':    ['react', 'react-dom', 'react-router-dom'],
          'vendor-ui':       ['react-hot-toast', 'react-hook-form', 'react-helmet-async'],
          'vendor-query':    ['@tanstack/react-query'],
          'vendor-charts':   ['recharts'],
          'vendor-utils':    ['axios', 'zustand', 'date-fns'],
          'vendor-pdf':      ['jspdf', 'html2canvas'],
          'vendor-carousel': ['react-slick', 'slick-carousel'],
        },
      },
    },
    // Raise the warning threshold to 600kB (individual chunks after splitting)
    chunkSizeWarningLimit: 600,
  },
})
