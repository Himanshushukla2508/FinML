import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// While developing (npm run dev), any request starting with /api is passed on to the backend.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": "http://localhost:4000" } },
});
