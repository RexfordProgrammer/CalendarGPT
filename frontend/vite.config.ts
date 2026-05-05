import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig({
  plugins: [react()],

  resolve: {
    alias: { "@": resolve(__dirname, "src") },
  },

  // IMPORTANT: base stays "/" because we’re putting assets physically under dist/app/assets
  // so URLs become /app/assets/... (not /app/app/assets)
  base: "/",

  build: {
    rollupOptions: {
      input: {
        app: resolve(__dirname, "app/index.html"),
      },
    },
    // IMPORTANT: put assets under dist/app/assets so /app/assets maps correctly
    assetsDir: "app/assets",
    emptyOutDir: true,
  },

  server: { port: 5173 },
});
