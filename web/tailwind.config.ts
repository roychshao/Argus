import type { Config } from "tailwindcss";

// gruvbox-light palette (Global Constraints, verbatim hex)
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#fbf1c7",
        panel: "#f9f5d7",
        ink: "#3c3836",
        accent: "#427b58",
        alert: "#9d0006",
        warn: "#af3a03",
      },
    },
  },
  plugins: [],
} satisfies Config;
