import path from 'path';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, '.', '');
    return {
      define: {
        'process.env.API_KEY': JSON.stringify(env.GEMINI_API_KEY),
        'process.env.GEMINI_API_KEY': JSON.stringify(env.GEMINI_API_KEY)
      },
      resolve: {
        alias: {
          '@': path.resolve(__dirname, '.'),
        }
      },
      server: {
        port: 3000,
        proxy: {
          '/api/guardian-stream': {
            target: 'http://localhost:3001',
            changeOrigin: true,
            ws: true,
            rewrite: (path) => path.replace(/^\\/api/, '')
          },
          '/api/command': {
            target: 'http://localhost:3001',
            changeOrigin: true
          },
          '/api/events': {
            target: 'http://localhost:3001',
            changeOrigin: true,
            ws: true
          }
        }
      }
    };
});
