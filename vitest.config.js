// Tests del frontend (T12, D120): jsdom, sin red; viven en tests/frontend/, fuera de frontend/,
// porque /static sirve esa carpeta tal cual.
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["tests/frontend/**/*.test.js"],
    restoreMocks: true,
    unstubGlobals: true,
  },
});
