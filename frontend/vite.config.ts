import { defineConfig } from 'vitest/config';
export default defineConfig({
  base: process.env.BASE_PATH || '/',
  test: { environment: 'jsdom', globals: true },
  server: { proxy: { '/api': 'http://127.0.0.1:8088', '/health': 'http://127.0.0.1:8088' } },
});
