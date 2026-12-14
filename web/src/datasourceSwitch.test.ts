// v0.0.6.1 Task 1 — datasource quick-switch pins (node env, DOM-free:
// repo convention, no jsdom). Three layers:
//   1. useDatasourceEntries: REAL behavior unit over a minimal hook runtime
//      shim (react mocked) — endpoint prop change -> registry snapshot
//      reload happens EXACTLY on change (loadEntries call counter == the
//      refetch source every view fetch goes through). Dropping the endpoint
//      from the sync effect's deps goes RED here (mutation gate ii).
//   2. switcherStatus: pure dot-class map (dot+word dual coding, no color-
//      only state, tokens only).
//   3. source greps: the SAME <DatasourceSwitcher /> is mounted in BOTH
//      shell modes; App threads datasourceEndpoint into RunsList/RunDetail
//      (the views' own refetch chain); Datasources row carries "Set current"
//      with the "current" mark on the active row.
import { describe, expect, it, vi } from "vitest";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const read = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");

// ---------- minimal hook runtime (render loop for ONE hook) ---------------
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

let registryRows: unknown[] = [{ name: "A", endpoint: "http://a" }];
const loadEntriesMock = vi.fn(() => registryRows.map((e) => ({ ...(e as object) })) as never);
vi.mock("./registry", () => ({
  loadEntries: loadEntriesMock,
  // the switcher module shares the registry import surface — stub the rest
  // so importing it under the mocked react shim never explodes.
  saveEntries: vi.fn(),
  setActive: (entries: unknown[]) => entries,
  activeEntry: (entries: unknown[]) => entries[0],
  REGISTRY_EVENT: "argus:registry-changed",
}));

const { useDatasourceEntries } = await import("./endpointSync");
const { switcherStatus } = await import("./DatasourceSwitcher");

function render(hook: (ep?: string) => unknown, ep: string) {
  let out: unknown;
  for (let i = 0; i < 10; i++) {
    rt.reset();
    out = hook(ep);
    rt.flush();
    if (!rt.isDirty()) return out;
  }
  throw new Error("render loop did not settle — hook state thrash");
}

describe("useDatasourceEntries — endpoint-change invalidation (decision 3)", () => {
  it("mounts with the current registry snapshot (one load at init)", () => {
    registryRows = [{ name: "A", endpoint: "http://a" }, { name: "B", endpoint: "http://b" }];
    loadEntriesMock.mockClear();
    const entries = render(useDatasourceEntries as never, "http://a") as Array<{ name: string }>;
    expect(entries.map((e) => e.name)).toEqual(["A", "B"]);
    expect(loadEntriesMock).toHaveBeenCalledTimes(1);
  });

  it("endpoint prop change -> reloads the snapshot (refetch path fires)", () => {
    // the shell switcher reordered the registry first, then App re-synced
    // the endpoint string (REGISTRY_EVENT chain, App.tsx:119).
    registryRows = [{ name: "B", endpoint: "http://b" }, { name: "A", endpoint: "http://a" }];
    loadEntriesMock.mockClear();
    const entries = render(useDatasourceEntries as never, "http://b") as Array<{ name: string }>;
    expect(entries.map((e) => e.name)).toEqual(["B", "A"]);
    expect(loadEntriesMock).toHaveBeenCalledTimes(1); // exactly the switch reload
  });

  it("same endpoint prop -> no pointless reload", () => {
    loadEntriesMock.mockClear();
    render(useDatasourceEntries as never, "http://b");
    const again = render(useDatasourceEntries as never, "http://b");
    expect((again as Array<{ name: string }>).map((e) => e.name)).toEqual(["B", "A"]);
    expect(loadEntriesMock).toHaveBeenCalledTimes(0); // the unchanged ref
    // short-circuits the sync effect — no pointless reload churn.
  });
});

describe("switcherStatus — dot+word dual coding (design-system §status)", () => {
  it("online: success dot + the datasourceView word (Online)", () => {
    const s = switcherStatus("online");
    expect(s.dotClass).toBe("bg-success");
    expect(s.word).toBe("Online");
  });
  it("offline: neutral dot + Offline", () => {
    const s = switcherStatus("offline");
    expect(s.dotClass).toBe("bg-neutral");
    expect(s.word).toBe("Offline");
  });
  it("unknown: neutral dot + Not tested (never color-only, never a fake claim)", () => {
    const s = switcherStatus("unknown");
    expect(s.dotClass).toBe("bg-neutral");
    expect(s.word).toBe("Not tested");
  });
});

describe("shell mounting (decision 2: one component, both modes)", () => {
  const app = read("./App.tsx");
  // The two return branches: sidebar block starts at the mode test, the
  // topnav block at its banner comment (App.tsx tail).
  const at = app.indexOf('if (mode === "sidebar")');
  const top = app.indexOf("// <1024px");
  it("imports the single DatasourceSwitcher component", () => {
    expect(/import\s+DatasourceSwitcher\s+from\s+"\.\/DatasourceSwitcher"/.test(app)).toBe(true);
  });
  it("mounted in the SIDEBAR branch (brand below)", () => {
    expect(at).toBeGreaterThan(0);
    expect(app.slice(at, top).match(/<DatasourceSwitcher\s*\/>/g)?.length ?? 0)
      .toBeGreaterThanOrEqual(1);
  });
  it("mounted in the TOPNAV branch (top-bar right side)", () => {
    expect(top).toBeGreaterThan(at);
    expect(app.slice(top).match(/<DatasourceSwitcher\s*\/>/g)?.length ?? 0)
      .toBeGreaterThanOrEqual(1);
  });
  it("endpoint prop is threaded into both data views", () => {
    expect(app).toMatch(/<RunsList[^>]*datasourceEndpoint=/);
    expect(app).toMatch(/<RunDetail[^>]*datasourceEndpoint=/);
  });
});

describe("view wiring (decision 3 in each view)", () => {
  for (const f of ["views/RunsList.tsx", "views/RunDetail.tsx"]) {
    it(`${f} reads entries through useDatasourceEntries(datasourceEndpoint)`, () => {
      const src = read(f);
      expect(src).toMatch(/datasourceEndpoint\??\s*:\s*string/);
      expect(src).toMatch(/useDatasourceEntries\((datasourceEndpoint|endpoint)\)/);
    });
  }
  it("App threads the endpoint into the RunDetail route page (standalone run detail)", () => {
    expect(read("App.tsx")).toMatch(/<RunDetail[^>]*datasourceEndpoint=/);
  });
});

describe("Datasources page set-active UI (decision 4)", () => {
  const src = read("views/Datasources.tsx");
  it("uses the registry setActive/activeEntry helpers", () => {
    expect(src).toMatch(/import\s*\{[^}]*\bsetActive\b[^}]*\bactiveEntry\b[^}]*\}\s*from\s*"\.\.\/registry"/);
  });
  it("every row carries the Set current action", () => {
    expect(src).toContain("Set current");
  });
  it("the active row is marked current and its button disabled", () => {
    expect(src).toContain("current");
    expect(src).toMatch(/disabled=\{[^}]*===\s*currentName|currentName[^}]*\}/);
  });
});
