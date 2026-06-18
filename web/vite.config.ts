import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Serves/builds the interactive demo in ./demo.
export default defineConfig({
  root: "demo",
  plugins: [react()],
  build: { outDir: "../dist-demo", emptyOutDir: true },
});
