// v0.0.4.1 T1 — truncate model (Roy typography ruling). The CSS utilities
// .truncate-1 / .clamp-2 (theme.css) do the clipping; this module pins the
// ONE contract the components share: whenever a value is rendered clipped,
// the FULL value must still be reachable — via the `title` attribute (or the
// run_id CopyButton). Empty/whitespace values carry NO title attribute (an
// absent fact is never claimed, iron law 2).
// RTL note: ellipsis placement is browser-owned (unicode-bidi); Argus
// identifiers are ASCII ids, so no explicit RTL handling is modelled.

/** The class names are strings here so tests assert the same literal the
 *  views ship (static scan test cross-checks the files). */
export const TRUNCATE_CLASS = "truncate-1";
export const CLAMP_CLASS = "clamp-2";

/** title-attr value for a clipped render: the verbatim string when it has
 *  content; undefined (attribute dropped) for null/empty/whitespace-only —
 *  never a blank hoverbox, never a "—" claiming a value exists. */
export function fullValueTitle(value: string | null | undefined): string | undefined {
  return value && value.trim() ? value : undefined;
}
