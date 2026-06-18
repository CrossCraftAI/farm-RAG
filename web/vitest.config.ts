import { defineConfig } from "vitest/config";

// Kept separate from vite.config.ts (which roots at ./demo) so the engine tests
// resolve from the package root.
export default defineConfig({
  test: {
    root: ".",
    include: ["src/**/*.test.ts"],
  },
});
