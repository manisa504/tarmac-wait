import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests/browser", timeout: 60000, use: { channel: process.env.CI ? undefined : "chrome" },
  webServer: [
    { command: "python3 -m http.server 8785 --bind 127.0.0.1 --directory web", url: "http://127.0.0.1:8785", reuseExistingServer: false },
    { command: "python3 -m http.server 8787 --bind 127.0.0.1 --directory site", url: "http://127.0.0.1:8787", reuseExistingServer: false },
  ],
});
