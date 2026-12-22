import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [svelte()],
  server: {
    proxy: Object.fromEntries(
      ["/api", "/mcp", "/.well-known", "/authorize", "/token", "/register", "/revoke"].map((path) => [
        path,
        "http://localhost:8000",
      ]),
    ),
  },
});
