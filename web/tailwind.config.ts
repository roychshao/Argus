import type { Config } from "tailwindcss";

// v0.0.3.1 design tokens (Global Constraints color table, REVISED per Roy
// live feedback + docs/evidence/v003-ui-style-ref.png pixel analysis):
// near-neutral warm-white bg, charcoal ink, GRAPHITE primary (no orange
// fields; #af5f2e is warning-adjacent accent only).
// All hexes live in src/tokens.css; tailwind references the channel-triplet
// vars via <alpha-value> so opacity modifiers (text-ink/60 etc.) keep working.
// Legacy names (accent/alert/warn) alias onto the NEW palette values, so
// un-migrated views follow the warm-white direction immediately; they are
// removed in Task 5 after the view migration.
const token = (name: string): string =>
  `rgb(var(--color-${name}-rgb) / <alpha-value>)`;

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // semantic names (Task 3-5 migrate components onto these)
        bg: token("bg"),
        panel: token("panel"),
        "panel-alt": token("panel-alt"),
        ink: token("ink"),
        "ink-soft": token("ink-soft"),
        line: token("line"),
        primary: token("primary"),
        "primary-hover": token("primary-hover"),
        success: token("success"),
        warning: token("warning"),
        error: token("error"),
        info: token("info"),
        neutral: token("neutral"),
        "muted-purple": token("muted-purple"),
        "orange-accent": token("orange-accent"),
        // legacy aliases — dual naming until Task 5 (same values as above)
        accent: token("primary"),
        alert: token("error"),
        warn: token("warning"),
      },
    },
  },
  plugins: [],
} satisfies Config;
