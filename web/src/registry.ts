// Datasource Registry — Dashboard LOCAL state in localStorage under
// 'argus.datasources' (integration-contract §3; NOT a backend endpoint).
// ping() NEVER throws: failure returns {ok:false, error} so the UI can show
// an honest offline state (Review Focus 5).

import type { DataSourceEntry, InstanceInfo } from "./api";

export const STORAGE_KEY = "argus.datasources";
export const PING_TIMEOUT_MS = 5000;

export interface PingResult {
  ok: boolean;
  info?: InstanceInfo;
  error?: string;
}

interface StorageLike {
  getItem(k: string): string | null;
  setItem(k: string, v: string): void;
}

const memoryFallback = (() => {
  const m = new Map<string, string>();
  return {
    getItem: (k: string) => (m.has(k) ? m.get(k)! : null),
    setItem: (k: string, v: string) => { m.set(k, v); },
  };
})();

const store = (s?: StorageLike): StorageLike =>
  s ?? (typeof globalThis.localStorage !== "undefined" ? globalThis.localStorage : memoryFallback);

// Task-6 review fix: a hand-corrupted array ('[null]', '[42]') used to parse
// fine and then crash render on e.target.name access. Guard every element;
// if the array had members but NONE survive, storage is corrupt -> defaults.
// Audit E: 'connection_type' must NOT disqualify an entry — the structural
// guard below replaced the old strict-http isEntry() (dead export removed in
// the Task 5 cleanup, ledger m1); non-http survives loadEntries pinned offline.
interface LooseEntry extends Omit<DataSourceEntry, "connection_type"> {
  connection_type: string;
}

function isStructuralEntry(v: unknown): v is LooseEntry {
  return (
    typeof v === "object" && v !== null && !Array.isArray(v) &&
    typeof (v as Record<string, unknown>).name === "string" &&
    typeof (v as Record<string, unknown>).endpoint === "string" &&
    typeof (v as Record<string, unknown>).connection_type === "string"
  );
}

// Normalize one stored element: valid entry -> itself; non-http -> kept with
// offline + reason (observability, never a silently missing row); anything
// else -> null (malformed, same corruption guard as before).
export function normalizeEntry(v: unknown): DataSourceEntry | null {
  if (!isStructuralEntry(v)) return null;
  if (v.connection_type === "http") {
    // connection_type checked at runtime; literal-type of DataSourceEntry
    // can't be narrowed from a `string`-typed property, so assert the shape.
    return v as unknown as DataSourceEntry;
  }
  return {
    ...v,
    status: "offline",
    last_error: "unsupported connection_type",
  } as DataSourceEntry;
}

export function loadEntries(s?: StorageLike): DataSourceEntry[] {
  const raw = store(s).getItem(STORAGE_KEY);
  if (!raw) return defaultEntries();
  try {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return defaultEntries();
    const good = parsed
      .map(normalizeEntry)
      .filter((e): e is DataSourceEntry => e !== null);
    if (good.length === 0 && parsed.length > 0) return defaultEntries();
    return good;
  } catch {
    return defaultEntries(); // corrupt storage degrades honestly, never crashes
  }
}

export function saveEntries(entries: DataSourceEntry[], s?: StorageLike): void {
  store(s).setItem(STORAGE_KEY, JSON.stringify(entries));
  // CT3 (blade-7 review w2): same-tab registry changes are invisible to the
  // 'storage' event (cross-tab only) — announce them so App can rebind the
  // SSE client to the new active datasource.
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(REGISTRY_EVENT));
  }
}

export const REGISTRY_EVENT = "argus:registry-changed";

// First run seeds one same-origin datasource: '' resolves through the vite
// dev proxy to localhost:8230 and is same-origin against the served build.
function defaultEntries(): DataSourceEntry[] {
  return [
    {
      name: "Local Argus",
      endpoint: "",
      connection_type: "http",
      auth: null,
      status: "unknown",
      last_checked: null,
    },
  ];
}

export function addEntry(entries: DataSourceEntry[], entry: DataSourceEntry): DataSourceEntry[] {
  return [...entries, entry];
}

export function updateEntry(
  entries: DataSourceEntry[],
  name: string,
  patch: Partial<DataSourceEntry>,
): DataSourceEntry[] {
  return entries.map((e) => (e.name === name ? { ...e, ...patch } : e));
}

export function removeEntry(entries: DataSourceEntry[], name: string): DataSourceEntry[] {
  return entries.filter((e) => e.name !== name);
}

// v0.0.6.1 decision 1: the ACTIVE datasource is index 0 (App.tsx syncs
// loadEntries()[0]?.endpoint). setActive is the pure reorder behind the
// shell quick-switcher and the Datasources "Set current" button: the target
// moves to the front, EVERY OTHER ENTRY KEEPS ITS RELATIVE ORDER (stability
// is pinned by tests — a sort would silently reshuffle untouched rows).
// Unknown name -> the list unchanged, never a fabricated entry.
export function setActive(entries: DataSourceEntry[], name: string): DataSourceEntry[] {
  const i = entries.findIndex((e) => e.name === name);
  if (i <= 0) return entries.map((e) => ({ ...e })); // not found (-1) or already front (0)
  return [entries[i], ...entries.slice(0, i), ...entries.slice(i + 1)];
}

// The active entry (== entries[0]); undefined on an empty registry —
// callers present that as honest absence, never a default datasource.
export function activeEntry(entries: DataSourceEntry[]): DataSourceEntry | undefined {
  return entries[0];
}

export interface PingOptions {
  timeoutMs?: number;
  fetchImpl?: typeof fetch;
}

export async function ping(endpoint: string, opts: PingOptions = {}): Promise<PingResult> {
  const timeoutMs = opts.timeoutMs ?? PING_TIMEOUT_MS;
  const doFetch = opts.fetchImpl ?? fetch;
  const url = endpoint.replace(/\/+$/, "") + "/api/v1/instance";
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await doFetch(url, { signal: ctrl.signal });
    if (!res.ok) {
      let message = `HTTP ${res.status}`;
      try {
        const body = await res.json();
        if (body?.error?.message) message = body.error.message;
      } catch { /* envelope-less failure */ }
      return { ok: false, error: message };
    }
    const info = (await res.json()) as InstanceInfo;
    return { ok: true, info };
  } catch (e) {
    const msg = e instanceof Error && e.name === "AbortError"
      ? `Connection timed out after ${Math.round(timeoutMs / 1000)}s`
      : e instanceof Error ? e.message : String(e);
    return { ok: false, error: msg };
  } finally {
    clearTimeout(timer);
  }
}

// Ping + persist the honest online/offline state on the entry. Never throws.
export async function pingAndMark(
  entries: DataSourceEntry[],
  name: string,
  opts: PingOptions = {},
  s?: StorageLike,
): Promise<{ entries: DataSourceEntry[]; result: PingResult }> {
  const target = entries.find((e) => e.name === name);
  if (!target) throw new Error(`unknown datasource: ${name}`);
  const result = await ping(target.endpoint, opts);
  const next = updateEntry(entries, name, {
    status: result.ok ? "online" : "offline",
    last_checked: new Date().toISOString(),
    last_error: result.ok ? null : result.error ?? "unknown error",
    // Task 5: cache the instance's dataset ids on the entry (dashboard-local
    // state) so the Datasources page can show "this-instance datasets" without
    // a second round-trip. Failure CLEARS the cache — stale ids of a dead
    // connection are never presented as current.
    dataset_ids: result.ok ? result.info?.dataset_ids : undefined,
  });
  saveEntries(next, s);
  return { entries: next, result };
}
