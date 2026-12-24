import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    coverage: {
      // Without a pattern, a file that no test imports is left out of the report.
      include: ["src/**/*.{ts,tsx}"],
      thresholds: { 100: true },
      reportOnFailure: true,
      // The file is what CI adds to the job's summary.
      reporter: ["text", ["text", { file: "report.txt" }]],
    },
  },
});
