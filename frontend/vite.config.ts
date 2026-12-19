import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // Sellers open Vendor at /vendor on the personal site, which forwards to this Vercel project
  // without the /vendor part (decision 032). So the screens load their files and call the API
  // under /vendor.
  base: "/vendor/",
  plugins: [react(), tailwindcss()],
  server: {
    // While developing, do what the personal site does: send /vendor/api to the Gabox API, run
    // on this PC from the gabox-api repo. The path stays as it is: that API serves /vendor/api.
    proxy: {
      "/vendor/api": { target: "http://localhost:8000" },
    },
  },
  test: {
    environment: "jsdom",
    // Vitest serves from "/" by default; test with the base path the real screens use.
    env: { BASE_URL: "/vendor/" },
    include: ["src/**/*.test.tsx", "src/**/*.test.ts"],
  },
});
