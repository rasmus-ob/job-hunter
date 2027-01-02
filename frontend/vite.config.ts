import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    // Only this computer can open the page
    host: "127.0.0.1",
    // The browser talks to one address, and Vite passes /api on to Python
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
});
