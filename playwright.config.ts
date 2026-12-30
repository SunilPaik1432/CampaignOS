import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 75000,
  use: {
    baseURL: "http://127.0.0.1:3100",
    channel: process.env.BROWSER_CHANNEL || undefined,
  },
  webServer: [
    {
      command:
        (process.platform === "win32"
          ? ".venv\\Scripts\\python.exe"
          : "python") + " -m uvicorn main:app --port 18763",
      url: "http://127.0.0.1:18763/api/health",
      env: {
        DATABASE_URL: "sqlite:///e2e.db",
        MARKETING_PASSWORD: "Marketing-Test-42",
        ADVISOR_PASSWORD: "Advisor-Test-42",
        SECURE_COOKIE: "false",
        LLM_URL: "",
      },
    },
    {
      command: "node node_modules/next/dist/bin/next start -p 3100",
      url: "http://127.0.0.1:3100",
    },
  ],
});
