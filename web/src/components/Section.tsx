// Section — shared primitive: the anchor caps-label + hairline
// rule (docs/evidence/v008-redesign/mock-*.html L23-L24, codified as
// .ds-sect in theme.css). Views are NOT migrated yet — this file exists
// so the remaining zones have one Section to move onto.
// Pins: components/components.test.ts (label + rule must always ship).
import type { ReactNode } from "react";

export function Section({
  label,
  children,
  id,
}: {
  label: string;
  children?: ReactNode;
  id?: string;
}) {
  return (
    <section className="ds-section" aria-labelledby={id}>
      <h2 className="ds-sect" id={id}>
        {label}
      </h2>
      {children}
    </section>
  );
}
