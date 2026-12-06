// StatusChip — v0.0.8 R1 shared primitive: the DUAL-CODED status chip
// (dot + text — the v0.0.3.1 rule carries over UNCHANGED: a chip never
// ships a hue without its word; anchor geometry L35 via .ds-chip).
// Sizes: md = the anchor 11px, sm = the 10.5px scale step (theme.css).
// Views are NOT migrated in R1; components/components.test.ts pins that
// removing the text branch makes the build RED.
export type ChipTone =
  | "success"
  | "error"
  | "running"
  | "info"
  | "neutral"
  | "warning";
export type ChipSize = "sm" | "md";

// Full literal class names (tailwind purge reads the content face —
// never build these by concatenation).
const TONE_DOT: Record<ChipTone, string> = {
  success: "ds-dot ds-dot-success",
  error: "ds-dot ds-dot-error",
  running: "ds-dot ds-dot-running",
  info: "ds-dot ds-dot-info",
  neutral: "ds-dot ds-dot-neutral",
  warning: "ds-dot ds-dot-warning",
};
const SIZE_CLASS: Record<ChipSize, string> = {
  sm: "ds-chip-sm",
  md: "ds-chip-md",
};

export function StatusChip({
  tone,
  label,
  size = "md",
  disabled = false,
  title,
}: {
  tone: ChipTone;
  label: string;
  size?: ChipSize;
  disabled?: boolean;
  title?: string;
}) {
  return (
    <span
      className={`ds-chip ${SIZE_CLASS[size]}${disabled ? " ds-disabled" : ""}`}
      aria-disabled={disabled || undefined}
      title={title}
    >
      <span className={TONE_DOT[tone]} aria-hidden="true" />
      {/* F-FIN-B1 (v0.0.9 N1): the former `ds-chip-label` class was a
          ghost — JSX emitted it, zero CSS declared it. Truncation law
          rides .truncate-1 alone (theme.css utilities; one layer owns the
          ellipsis; truncate.test.ts scans this line). */}
      <span className="truncate-1">{label}</span>
    </span>
  );
}
