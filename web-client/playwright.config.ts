import { defineConfig } from '@playwright/test'

/**
 * Browser E2E tests run against the real market/AI services on the test ports.
 * The frontend dev server is started by Playwright and proxies /api to 8081 and
 * /ai-api to 8001.  The system Chrome is used so no browser download is needed.
 */
const channel = process.env.PLAYWRIGHT_CHANNEL ?? (process.env.CI ? undefined : 'chrome')

export default defineConfig({
  testDir: './e2e',
  timeout: 90_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [
    ['list'],
    ['allure-playwright', { outputFolder: 'allure-results', detail: true }],
  ],
  use: {
    baseURL: 'http://127.0.0.1:5173',
    ...(channel ? { channel } : {}),
    headless: true,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173',
    url: 'http://127.0.0.1:5173',
    reuseExistingServer: true,
    timeout: 60_000,
    env: {
      VITE_MARKET_TARGET: 'http://127.0.0.1:8081',
      VITE_AI_TARGET: 'http://127.0.0.1:8001',
    },
  },
})
