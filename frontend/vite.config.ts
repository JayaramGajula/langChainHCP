import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/interactions": "http://localhost:8090",
      "/chat": "http://localhost:8090",
    },
  },
});
