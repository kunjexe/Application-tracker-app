import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "./", // needed so file:// loading works in the packaged Electron app
  server: { port: 5173 },
});
