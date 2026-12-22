import { defineConfig } from "vite"

export default defineConfig({
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/ws/alerts": { target: "ws://127.0.0.1:8000", ws: true },
      "/api": "http://127.0.0.1:8000"
    }
  }
})
