// vitest: registry CRUD + honest ping failure states (task-6 Step 2).

import { describe, it, expect, vi } from "vitest";
import {
  STORAGE_KEY, loadEntries, saveEntries, addEntry, removeEntry,
  updateEntry, ping, pingAndMark,
} from "./registry";
import type { DataSourceEntry } from "./api";

function memStorage() {
  const m = new Map<string, string>();
  return {
    getItem: (k: string) => (m.has(k) ? m.get(k)! : null),
    setItem: (k: string, v: string) => { m.set(k, v); },
  };
}

const entry = (over: Partial<DataSourceEntry> = {}): DataSourceEntry => ({
  name: "ds",
  endpoint: "http://x",
  connection_type: "http",
  auth: null,
  status: "unknown",
  last_checked: null,
  ...over,
});

const okResponse = (body: unknown): Response =>
  ({ ok: true, status: 200, json: async () => body }) as Response;

describe("datasource registry (localStorage 'argus.datasources')", () => {
  it("seeds a same-origin default entry on empty storage", () => {
    const es = loadEntries(memStorage());
    expect(es).toHaveLength(1);
    expect(es[0].endpoint).toBe("");
    expect(es[0].status).toBe("unknown");
  });

  it("round-trips entries through the storage key", () => {
    const s = memStorage();
    saveEntries([entry({ name: "a" }), entry({ name: "b" })], s);
    expect(JSON.parse(s.getItem(STORAGE_KEY)!).map((e: DataSourceEntry) => e.name)).toEqual(["a", "b"]);
    const es = loadEntries(s);
    expect(es.map((e) => e.name)).toEqual(["a", "b"]);
  });

  it("degrades corrupt storage to defaults instead of crashing", () => {
    const s = memStorage();
    s.setItem(STORAGE_KEY, "{not json");
    expect(loadEntries(s)).toHaveLength(1);
  });

  it("CRUD: add / update / remove", () => {
    let es = loadEntries(memStorage());
    es = addEntry(es, entry({ name: "second", endpoint: "http://y" }));
    expect(es.map((e) => e.name)).toEqual(["本機 Argus", "second"]);
    es = updateEntry(es, "second", { status: "online" });
    expect(es.find((e) => e.name === "second")!.status).toBe("online");
    es = removeEntry(es, "second");
    expect(es).toHaveLength(1);
  });

  it("ping success returns typed InstanceInfo", async () => {
    const info = {
      name: "argus", version: "0.0.3", api_version: "v1",
      dataset_ids: ["live"], capabilities: { live_stream: true, contract_version: "0.0.3" },
    };
    const fetchImpl = vi.fn(async (..._args: unknown[]) => okResponse(info));
    const r = await ping("http://h:8230/", { fetchImpl: fetchImpl as unknown as typeof fetch });
    expect(r.ok).toBe(true);
    expect(r.info!.capabilities.live_stream).toBe(true);
    expect(fetchImpl.mock.calls[0][0]).toBe("http://h:8230/api/v1/instance");
  });

  it("ping network failure -> {ok:false,error}, never throws", async () => {
    const fetchImpl = vi.fn(async () => { throw new TypeError("Failed to fetch"); });
    const r = await ping("http://down", { fetchImpl: fetchImpl as unknown as typeof fetch });
    expect(r.ok).toBe(false);
    expect(r.error).toMatch(/Failed to fetch/);
  });

  it("ping HTTP error envelope -> ok:false with envelope message", async () => {
    const fetchImpl = vi.fn(async () =>
      ({ ok: false, status: 500, json: async () => ({ error: { code: "internal-error", message: "boom" } }) }));
    const r = await ping("http://x", { fetchImpl: fetchImpl as unknown as typeof fetch });
    expect(r).toEqual({ ok: false, error: "boom" });
  });

  it("ping timeout aborts the request (honest 逾時 error)", async () => {
    const fetchImpl = (_url: string, init?: { signal?: AbortSignal }) =>
      new Promise<Response>((_res, rej) => {
        init?.signal?.addEventListener("abort", () => {
          const err = new Error("aborted");
          err.name = "AbortError";
          rej(err);
        });
      });
    const r = await ping("http://slow", { timeoutMs: 30, fetchImpl: fetchImpl as unknown as typeof fetch });
    expect(r.ok).toBe(false);
    expect(r.error).toMatch(/逾時/);
  });

  it("pingAndMark persists offline status + error line on failure", async () => {
    const s = memStorage();
    const es = [entry({ name: "dead" })];
    saveEntries(es, s);
    const fetchImpl = vi.fn(async () => { throw new TypeError("nope"); });
    const { entries: next, result } = await pingAndMark(es, "dead",
      { fetchImpl: fetchImpl as unknown as typeof fetch }, s);
    expect(result.ok).toBe(false);
    expect(next[0].status).toBe("offline");
    expect(next[0].last_error).toMatch(/nope/);
    expect(next[0].last_checked).not.toBeNull();
    expect(loadEntries(s)[0].status).toBe("offline"); // persisted
  });

  it("pingAndMark marks online on success", async () => {
    const s = memStorage();
    const info = { name: "a", version: "0.0.3", api_version: "v1", dataset_ids: [], capabilities: { live_stream: false } };
    const fetchImpl = vi.fn(async (..._args: unknown[]) => okResponse(info));
    const { entries: next } = await pingAndMark([entry({ name: "up" })], "up",
      { fetchImpl: fetchImpl as unknown as typeof fetch }, s);
    expect(next[0].status).toBe("online");
    expect(next[0].last_error ?? null).toBeNull();
  });

  it("keeps non-http entries visible: offline + 'unsupported connection_type' (audit E)", () => {
    const s = memStorage();
    const fileish = { ...entry({ name: "files" }), connection_type: "file" };
    s.setItem(STORAGE_KEY, JSON.stringify([entry({ name: "web" }), fileish]));
    const es = loadEntries(s);
    expect(es.map((e) => e.name)).toEqual(["web", "files"]); // never silently dropped
    const f = es.find((e) => e.name === "files")!;
    expect(f.status).toBe("offline");
    expect(f.last_error).toBe("unsupported connection_type");
    expect((f.connection_type as string)).toBe("file"); // stored value preserved
  });

  it("a non-http entry alone counts as surviving data, not corruption", () => {
    const s = memStorage();
    s.setItem(STORAGE_KEY, JSON.stringify([
      null,
      { name: "ftp", endpoint: "ftp://x", connection_type: "ftp" },
    ]));
    const es = loadEntries(s);
    expect(es).toHaveLength(1);
    expect(es[0].name).toBe("ftp");
    expect(es[0].status).toBe("offline");
    expect(es[0].last_error).toBe("unsupported connection_type");
  });

  it("entries missing connection_type (or non-string) stay malformed", () => {
    const s = memStorage();
    s.setItem(STORAGE_KEY, JSON.stringify([
      { name: "weird", endpoint: "x", connection_type: 42 },
    ]));
    expect(loadEntries(s)[0].name).toBe("本機 Argus"); // all-malformed -> defaults
  });

  it("drops malformed elements ('[null]' used to parse and crash render)", () => {
    const s = memStorage();
    s.setItem(STORAGE_KEY, "[null]");
    expect(loadEntries(s)).toHaveLength(1); // all-malformed -> honest defaults
    expect(loadEntries(s)[0].name).toBe("本機 Argus");

    s.setItem(STORAGE_KEY, JSON.stringify([null, 42, entry({ name: "kept" })]));
    const mixed = loadEntries(s);
    expect(mixed.map((e) => e.name)).toEqual(["kept"]);

    s.setItem(STORAGE_KEY, '[{"name":"no-endpoint"}]'); // endpoint missing -> malformed
    expect(loadEntries(s)[0].name).toBe("本機 Argus");

    s.setItem(STORAGE_KEY, "[]"); // legitimately emptied by the user -> stays empty
    expect(loadEntries(s)).toEqual([]);
  });
});
