import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    port: process.env.VITE_PORT || 3000,
    strictPort: false,
    open: false // We handle browser opening in PowerShell
  }
})
