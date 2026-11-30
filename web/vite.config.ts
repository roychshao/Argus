import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev-only proxy: '/api' -> local Argus backend (task-6 pin). Production
// build is same-origin (backend serves web/dist), no proxy involved.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": { target: "http://localhost:8230", changeOrigin: true },
    },
  },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
} as Parameters<typeof defineConfig>[0]);
