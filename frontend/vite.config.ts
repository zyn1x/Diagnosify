import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwind from "@tailwindcss/vite";
const target = process.env.API_TARGET || "http://127.0.0.1:8000";
export default defineConfig({
  plugins: [react(), tailwind()],
  server: {
    proxy: {
      "/api": { target, changeOrigin: false },
      "/admin": { target, changeOrigin: false },
      "/static": { target, changeOrigin: false },
    },
  },
  test: { environment: "jsdom", include: ["src/**/*.test.tsx"] },
});
