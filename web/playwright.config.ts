import { defineConfig } from "@playwright/test";

/** Tests the running website: BASE_URL=http://localhost:4180 npm run e2e. Needs the server, both workers and the stand-in AI. */
export default defineConfig({
  testDir: "tests/e2e",
  outputDir: "test-results",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  forbidOnly: !!process.env.CI,
  reporter: "list",
  workers: 2,
  use: {
    actionTimeout: 10_000,
    baseURL: process.env.BASE_URL ?? "http://localhost:4180",
    ignoreHTTPSErrors: process.env.BASE_URL?.startsWith("https://localhost"), // Caddy made this certificate itself
    // The Edge that Windows brings along. In CI, the Chromium that Playwright installs.
    channel: process.env.CI ? undefined : "msedge",
    viewport: { width: 1280, height: 860 },
    colorScheme: "light",
    reducedMotion: "reduce",
    screenshot: "only-on-failure",
  } as never,
});
