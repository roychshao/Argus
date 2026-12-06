// v0.0.4.1 T1 — truncate system guards (Roy typography ruling).
//  * MODEL cases: the full-value title contract (empty/short/long).
//    RTL-safe: N/A by design — identifiers are ASCII ids and the ellipsis
//    side is browser-resolved under unicode-bidi; nothing here to pin.
//  * STATIC SCAN: identifier containers must never carry break-words/all;
//    every surviving break-* occurrence is a CONTENT site on the explicit
//    allowlist below (a reintroduced break on a chip/title/endpoint span
//    matches nothing -> RED; deleting a content site leaves its pattern
//    unused -> RED, so the classification itself is pinned).
//  * THEME: .truncate-1 / .clamp-2 exist in theme.css with the required
//    declarations (nowrap+ellipsis; line-clamp:2).
// No jsdom in this workspace (vitest env=node) — same dynamic-import grep
// style as the redact.test.ts T3-7 audit.
import { describe, expect, it } from "vitest";
import { CLAMP_CLASS, TRUNCATE_CLASS, fullValueTitle } from "./truncate";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
  readdirSync(dir: URL): string[];
  statSync(path: URL): { isDirectory(): boolean };
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
function listTsx(dirRel: string): string[] {
  const dirUrl = new URL(dirRel, import.meta.url);
  const out: string[] = [];
  for (const name of fs.readdirSync(dirUrl)) {
    const rel = `${dirRel}${name}`;
    if (fs.statSync(new URL(rel, import.meta.url)).isDirectory()) {
      out.push(...listTsx(`${rel}/`));
    } else if (name.endsWith(".tsx")) {
      out.push(rel);
    }
  }
  return out;
}

// ------------------------------------------------------------- model cases
describe("fullValueTitle — clipped renders keep the full value", () => {
  const LONG = "superpowers:subagent-driven-development-plus-annotation";
  const cases: Array<{ name: string; input: string | null | undefined; out: string | undefined }> = [
    { name: "empty", input: "", out: undefined },
    { name: "whitespace-only claims nothing", input: "   ", out: undefined },
    { name: "null", input: null, out: undefined },
    { name: "undefined", input: undefined, out: undefined },
    { name: "short", input: "hermes", out: "hermes" },
    { name: "long verbatim (length irrelevant — the WHOLE value rides title)", input: LONG, out: LONG },
    { name: "padded stays verbatim (never trimmed away from the real value)", input: ` ${LONG} `, out: ` ${LONG} ` },
  ];
  for (const c of cases) {
    it(c.name, () => {
      expect(fullValueTitle(c.input)).toBe(c.out);
    });
  }
});

it("class literals match the theme utilities", () => {
  expect(TRUNCATE_CLASS).toBe("truncate-1");
  expect(CLAMP_CLASS).toBe("clamp-2");
});

// ------------------------------------------------------------- theme pins
const themeCss = readSrc("./theme.css");

it(".truncate-1 = nowrap + ellipsis + overflow hidden + min-width 0", () => {
  const block = themeCss.match(/\.truncate-1\s*{([^}]*)}/);
  expect(block, ".truncate-1 missing from theme.css").toBeTruthy();
  const body = block![1];
  expect(body).toMatch(/white-space:\s*nowrap/);
  expect(body).toMatch(/text-overflow:\s*ellipsis/);
  expect(body).toMatch(/overflow:\s*hidden/);
  expect(body).toMatch(/min-width:\s*0/);
});

it(".clamp-2 = two-line line-clamp + overflow hidden", () => {
  const block = themeCss.match(/\.clamp-2\s*{([^}]*)}/);
  expect(block, ".clamp-2 missing from theme.css").toBeTruthy();
  const body = block![1];
  expect(body).toMatch(/(webkit-)?line-clamp:\s*2/);
  expect(body).toMatch(/overflow:\s*hidden/);
});

// ------------------------------------------------------------- static scan
// CONTENT sites: the ONLY places break-words/break-all may survive
// (payload/evidence blocks, error text, goal excerpts, card numbers —
// v0.0.4.1 rule: wrapping is a content privilege, never an identifier
// default). Keys are paths relative to src/.
const CONTENT_ALLOWLIST: Array<{ file: string; re: RegExp; why: string }> = [
  { file: "views/RunDetail.tsx", re: /whitespace-pre-wrap break-all[^"]*">\{red\.text\}/, why: "args pre block" },
  { file: "views/RunDetail.tsx", re: /text-xs text-ink-soft break-words min-w-0/, why: "stage Start/End fixed-label line" },
  { file: "views/RunDetail.tsx", re: /whitespace-pre-wrap break-all band-muted[^>]*>\{prev\.maskedText\}<\/pre>/, why: "v0.0.6 events page payload pre (masked-only sink)" },
  { file: "views/InterpretationPanel.tsx", re: /whitespace-pre-wrap break-all band-muted/, why: "payload pre block" },
  { file: "views/Datasources.tsx", re: /text-xs text-error break-all">Connection failed/, why: "connection error message" },
  { file: "views/StatsCards.tsx", re: /className="font-mono break-all">/, why: "synthetic banner dataset list (expanded content)" },
  // v0.0.8 R2 dashboard rebuild: the card grid became the four zones — the
  // old "card numeric value" break site is gone; CONTENT wrapping now
  // lives on the band note (may carry the tokens absent sentence) and the
  // flow-metrics row value (server-declared reason text).
  { file: "views/StatsCards.tsx", re: /ds-kpi-note mt-1 break-words/, why: "R2 band note — content sentence face" },
  { file: "views/StatsCards.tsx", re: /text-ink font-semibold break-words/, why: "R2 flow-metrics row value — server reason text (content value)" },
  { file: "views/shared.tsx", re: /text-sm mt-1 text-ink break-all">\{message\}/, why: "ErrorPanel message text" },
  { file: "views/VerificationPanel.tsx", re: /font-mono text-ink break-all/, why: "v0.0.7.1 verification command text (content value, full on title)" },
  // v0.0.9 H2 task hierarchy: task titles are SOURCE PROSE (goal_excerpt/
  // stage_name) — §2.3 "long task names wrap safely" is the content
  // privilege; identities stay truncate-1 on the same rows.
  { file: "views/TaskHierarchy.tsx", re: /th-title[^"]*break-words/, why: "H2 task title (tree row + list table) — source prose" },
  { file: "views/TaskHierarchy.tsx", re: /block min-w-0 break-words/, why: "H2 containment value sentence — wraps in the stacked mobile list face" },
  { file: "views/TaskHierarchy.tsx", re: /text-ink-soft break-words min-w-0/, why: "H2 edge basis / anomaly detail / timing line — server-stated sentences" },
];

it("zero break-* outside the CONTENT allowlist (identifier containers clean)", () => {
  const offenders: string[] = [];
  const used = new Map<number, number>();
  for (const rel of [...listTsx("./"), ...listTsx("./views/")]) {
    const clean = rel.replace(/^\.\//, "");
    readSrc(rel).split("\n").forEach((line: string, i: number) => {
      if (!/break-(words|all)/.test(line)) return;
      const hit = CONTENT_ALLOWLIST.findIndex((a) => a.file === clean && a.re.test(line));
      if (hit === -1) offenders.push(`${clean}:${i + 1}: ${line.trim().slice(0, 90)}`);
      else used.set(hit, (used.get(hit) ?? 0) + 1);
    });
  }
  expect(offenders, `break-* on non-allowlisted lines: ${offenders.join(" | ")}`).toEqual([]);
  for (const [idx, a] of CONTENT_ALLOWLIST.entries()) {
    expect(used.get(idx) ?? 0, `allowlist entry (${a.why}) matches nothing — stale?`).toBeGreaterThan(0);
  }
});

it("identifier chip spans in shared.tsx carry truncate-1 and no break rule", () => {
  const shared = readSrc("./views/shared.tsx");
  for (const [name, re] of [
    ["MethodologyBadge", /MethodologyBadge[\s\S]*?className="font-mono truncate-1"[^>]*>/],
    ["RuntimeChip", /RuntimeChip[\s\S]*?className="font-mono truncate-1"[^>]*>/],
  ] as const) {
    const m = shared.match(re);
    expect(m, `${name} span must render through .truncate-1`).toBeTruthy();
    expect(m![0]).not.toMatch(/break-(words|all)/);
  }
});

it("run titles render through .clamp-2 (two lines max, title keeps full)", () => {
  const list = readSrc("./views/RunsList.tsx");
  const detail = readSrc("./views/RunDetail.tsx");
  expect(list).toMatch(/className="font-semibold text-ink clamp-2"/);
  expect(list).toMatch(/fullValueTitle\(m\.hasTitle \? r\.title : null\)/);
  // v0.0.8 R4 zone-1 (DOM-shape pin refresh, ledger-recorded): the Run
  // Detail title moves from the two-line clamp face to the anchor's ONE
  // truncated line — brief §6: truncate-1 + full value on title, the
  // max-width rides the anchor h1 inline 560px. The LIST rows keep clamp-2.
  expect(detail).toMatch(/truncate-1 max-w-\[560px\]/);
});

// F-T4-R1 (v0.0.7.1 T5) — 截斷只准一層: a .chip CLIPS (theme.css: nowrap +
// overflow hidden) but renders NO ellipsis; an identifier value dropped
// DIRECTLY into the chip hard-clips mid-glyph (the 360px instance-marker
// finding). The single allowed shape: the chip wraps a .truncate-1 child
// that owns the ellipsis. STATIC SCAN: any shipped .tsx line whose span
// carries the chip class, interpolates an expression DIRECTLY as its
// text child, and closes on the same line, must carry truncate-1 — a
// reintroduced bare overflow chip matches nothing else and reddens here.
it("zero bare overflow chips (chip + direct expression child needs truncate-1)", () => {
  const offenders: string[] = [];
  for (const rel of [...listTsx("./"), ...listTsx("./views/")]) {
    const clean = rel.replace(/^\.\//, "");
    readSrc(rel).split("\n").forEach((line: string, i: number) => {
      if (!/className="[^"]*\bchip\b[^"]*"/.test(line)) return;
      // chip open ... {expr}</span> on the SAME line == bare identifier drop
      if (!/\{[^{}]*\}<\/span>\s*$/.test(line.trimEnd())) return;
      if (/truncate-1/.test(line)) return;
      offenders.push(`${clean}:${i + 1}: ${line.trim().slice(0, 90)}`);
    });
  }
  expect(offenders, `bare overflow chips: ${offenders.join(" | ")}`).toEqual([]);
});

// ---------------- v0.0.8 R3 — the V3 chip word-wrap law (re-pinned) --------
// Review V3: the 'No development activity observed' chip carried
// `whitespace-normal` and wrapped to 4-5 LINES inside narrow table columns
// (measured 87x78px box, 151px row) — chrome is not a content area:
// word-wrap is a content privilege, chips stay SINGLE-LINE (.truncate-1 +
// the full value on title). No jsdom in this env, so the RENDERED-LINES
// probe rides the CSS face: .chip declares nowrap+clip (line count 1 is
// forced by the cascade), and the component ships a .truncate-1 child.
it("V3 law: .chip is single-line BY CSS (nowrap + clip — the height floor)", () => {
  const block = themeCss.match(/\.chip\s*{([^}]*)}/);
  expect(block, ".chip missing from theme.css").toBeTruthy();
  expect(block![1]).toMatch(/white-space:\s*nowrap/);
  expect(block![1]).toMatch(/overflow:\s*hidden/);
});

it("V3 law: NoDevActivityChip renders truncate-1, no whitespace/break escape", () => {
  const shared = readSrc("./views/shared.tsx");
  const fn = shared.match(/export function NoDevActivityChip[\s\S]*?\n}/);
  expect(fn, "NoDevActivityChip missing from shared.tsx").toBeTruthy();
  expect(fn![0]).toMatch(/min-w-0 truncate-1/);
  expect(fn![0], "chip text must never re-wrap (whitespace-normal/break-* is the V3 defect)").not.toMatch(
    /whitespace-normal|break-(words|all)/,
  );
  // single-line clipping keeps the FULL sentence reachable on the title
  expect(fn![0]).toMatch(/title="No development activity observed - dev_activity: false"/);
});

it("R3 Duration cell: the em-dash is the absent face; title only without a carrier (R3b ruling B)", () => {
  const list = readSrc("./views/RunsList.tsx");
  expect(list).toMatch(/data-label="Duration" title=\{m\.durationText \? undefined : DURATION_CELL_TITLE\}/);
  expect(list).toMatch(/\{durationCellText\(m\.durationText\)\}/);
});
