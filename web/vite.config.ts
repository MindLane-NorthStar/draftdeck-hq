import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Proxy API calls so the front-end speaks same-origin in dev, mirroring the
    // private single-origin deploy (Phase 7).
    proxy: {
      "/v2": "http://127.0.0.1:8000",
    },
  },
});
