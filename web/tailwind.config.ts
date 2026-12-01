import type { Config } from "tailwindcss";

// v0.0.3.1 design tokens (Global Constraints color table, REVISED per Roy
// live feedback + docs/evidence/v003-ui-style-ref.png pixel analysis):
// near-neutral warm-white bg, charcoal ink, GRAPHITE primary (no orange
// fields; #af5f2e is warning-adjacent accent only).
// All hexes live in src/tokens.css; tailwind references the channel-triplet
// vars via <alpha-value> so opacity modifiers (text-ink/60 etc.) keep working.
const token = (name: string): string =>
  `rgb(var(--color-${name}-rgb) / <alpha-value>)`;

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // semantic names in USE by the v0.0.3.2 views (grep-verified class
        // usage: ink/ink-soft via text-*, hues via bg-*/border-*).
        ink: token("ink"),
        "ink-soft": token("ink-soft"),
        success: token("success"),
        warning: token("warning"),
        error: token("error"),
        info: token("info"),
        neutral: token("neutral"),
        "muted-purple": token("muted-purple"),
        // CF-6.3 (T6 config diet): the seven dead v0.0.3.1-era entries
        // (bg/panel/panel-alt/line/primary/primary-hover/orange-accent) are
        // REMOVED — zero class references anywhere in content globs since
        // the T5 alias retirement (viewsMigration.test.ts pins the ban),
        // and their --color-*-rgb vars no longer even exist in tokens.css.
      },
    },
  },
  plugins: [],
} satisfies Config;
