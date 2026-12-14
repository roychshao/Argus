// v0.0.6.1 Micro-fix F-61-A — RunsList datasource tab reset pins (node env,
// DOM-free: repo convention, no jsdom; same minimal hook-runtime shim as
// datasourceSwitch.test.ts, kept local so the two files' module mocks never
// share cell state).
//   1. useDatasourceTab REAL behavior: the tab index is the user's until the
//      ACTIVE endpoint identity changes — same endpoint (mount, unrelated
//      re-renders) PRESERVES the chosen tab; a quick-switch RESETS it to 0
//      (the new "current" entry sits at index 0 by setActive's move-to-front).
//      Deleting the reset goes RED here (mutation gate).
//   2. source greps: RunsList wires useDatasourceTab(datasourceEndpoint) and
//      keeps the refetch/pagination machine untouched ([fetchPage, active]
//      deps, fetchPage(false) cursor-reset semantics).
import { describe, expect, it, vi } from "vitest";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const read = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");

// ---------- minimal hook runtime (identical shim to datasourceSwitch) ------
type Cell =
  | { kind: "state"; value: unknown }
  | { kind: "ref"; current: unknown }
  | { kind: "effect"; deps?: unknown[] };

function makeShim() {
  const cells: Cell[] = [];
  let pos = 0;
  let dirty = false;
  let pending: Array<() => void | (() => void)> = [];

  const shim = {
    useState(init: unknown) {
      const i = pos++;
      if (!cells[i]) {
        cells[i] = { kind: "state", value: typeof init === "function" ? (init as () => unknown)() : init };
      }
      const c = cells[i] as { kind: "state"; value: unknown };
      return [c.value, (v: unknown) => {
        c.value = typeof v === "function" ? (v as (p: unknown) => unknown)(c.value) : v;
        dirty = true;
      }] as const;
    },
    useRef(init: unknown) {
      const i = pos++;
      if (!cells[i]) cells[i] = { kind: "ref", current: init };
      return cells[i] as { kind: "ref"; current: unknown };
    },
    useEffect(fn: () => void | (() => void), deps?: unknown[]) {
      const i = pos++;
      if (!cells[i]) cells[i] = { kind: "effect" };
      const c = cells[i] as { kind: "effect"; deps?: unknown[] };
      const changed =
        c.deps === undefined || deps === undefined ||
        deps.some((d, k) => !Object.is(d, c.deps![k]));
      c.deps = deps;
      if (changed) pending.push(fn);
    },
    useMemo: <T,>(f: () => T) => f(),
    useCallback: <T,>(f: T) => f,
  };
  const reset = () => { pos = 0; dirty = false; pending = []; };
  const flush = () => pending.splice(0).forEach((fn) => fn());
  return { shim, reset, flush, isDirty: () => dirty };
}

const rt = makeShim();
vi.mock("react", () => rt.shim);

const { useDatasourceTab } = await import("./endpointSync");

// Render to a stable value: returns the current [tab] tuple after effects.
function renderTab(ep: string): number {
  let out: [number, (index: number) => void] = [0, () => {}];
  for (let i = 0; i < 10; i++) {
    rt.reset();
    out = useDatasourceTab(ep);
    rt.flush();
    if (!rt.isDirty()) return out[0];
  }
  throw new Error("render loop did not settle — hook state thrash");
}

// The setTab handle from the LAST render — how the user's click moves tabs.
function pickTab(ep: string, index: number): number {
  rt.reset();
  const [, setTab] = useDatasourceTab(ep);
  rt.flush();
  setTab(index);
  return renderTab(ep);
}

describe("useDatasourceTab — F-61-A endpoint-identity tab reset", () => {
  it("mounts at tab 0", () => {
    expect(renderTab("http://a")).toBe(0);
  });

  it("chosen tab survives re-renders on the SAME endpoint (preserved, not churned)", () => {
    expect(pickTab("http://a", 2)).toBe(2);
    expect(renderTab("http://a")).toBe(2); // unrelated stable re-render
    expect(renderTab("http://a")).toBe(2); // still nobody touched the endpoint
  });

  it("ACTIVE endpoint change -> tab resets to 0 (the new \"current\" row)", () => {
    expect(pickTab("http://a", 2)).toBe(2); // user sat on the 3rd tab of A
    expect(renderTab("http://b")).toBe(0); // quick-switch: must NOT keep index 2
  });

  it("reset is one-shot: after landing on 0, the user can re-pick and keep it", () => {
    expect(renderTab("http://b")).toBe(0); // (continues the switch above)
    expect(pickTab("http://b", 1)).toBe(1);
    expect(renderTab("http://b")).toBe(1); // same endpoint -> preserved again
  });
});

describe("RunsList wiring (grep pins)", () => {
  const src = read("views/RunsList.tsx");
  it("the tab state rides the endpoint-aware hook, not a bare useState(0)", () => {
    expect(src).toMatch(/const \[active, setActive\] = useDatasourceTab\(datasourceEndpoint\)/);
  });
  it("pagination/cursor machine is untouched (F-61-R3 semantics)", () => {
    expect(src).toMatch(/\[fetchPage, active\]/); // refetch effect deps kept
    expect(src).toMatch(/void fetchPage\(false\);/); // switch/filter reset path kept
  });
});
