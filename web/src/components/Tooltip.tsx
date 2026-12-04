// Tooltip — v0.0.8 R1 shared primitive: title-attribute passthrough
// (no new lib per the brief; a styled layer can replace the internals
// later WITHOUT changing this call surface). The wrapped content stays
// the accessible value carrier — the tooltip only mirrors it.
import type { ReactNode } from "react";

export function Tooltip({ text, children }: { text: string; children?: ReactNode }) {
  return (
    <span className="ds-tooltip" title={text}>
      {children}
    </span>
  );
}
