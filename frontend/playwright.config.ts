import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 180_000,
  expect: {
    timeout: 15_000,
  },
  retries: 0,
  use: {
    baseURL: 'http://127.0.0.1:5173',
    channel: 'msedge',
    headless: true,
    actionTimeout: 15_000,
    launchOptions: {
      args: ['--use-gl=angle', '--use-angle=swiftshader', '--no-proxy-server'],
    },
  },
})
