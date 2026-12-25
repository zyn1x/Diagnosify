import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 150000,
  expect: { timeout: 15000 },
  use: {
    actionTimeout: 14000,
    baseURL: "http://127.0.0.1:5173",
    channel: process.env.PW_CHANNEL || undefined,
    viewport: { width: 1360, height: 900 },
  },
});
