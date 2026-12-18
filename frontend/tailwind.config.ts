import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: "#0e0f11", 900: "#15171a", 800: "#1d2024", 700: "#2a2e33", 600: "#3a3f46", 400: "#8b929b", 200: "#c9cdd2", 100: "#e8eaed" },
        amber: { signal: "#ffb020", dim: "#b97d0a" },
        ok: "#5ec98a",
        bad: "#ff6b5e",
      },
      fontFamily: {
        display: ['"Iowan Old Style"', '"Palatino Linotype"', "Palatino", "Georgia", "serif"],
        sans: ['"Avenir Next"', "Avenir", '"Segoe UI"', "system-ui", "sans-serif"],
        mono: ["ui-monospace", '"SF Mono"', "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
