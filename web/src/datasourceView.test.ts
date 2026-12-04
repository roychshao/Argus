// vitest: datasourceView — the pure display model behind the v0.0.3.1
// Datasources page (Task 5 Step 1, red-first). Honesty rules (Global
// Constraints / audit E): every status is color + text dual-coded; missing
// values say so (Not available), never fake data; non-http registry entries
// stay observable via the kind the registry already exposes — the view
// consumes it, it does not re-parse storage.

import { describe, it, expect } from "vitest";
import {
  datasourceView, ISOLATION_NOTE, LAST_RECEIVED_TEXT,
} from "./datasourceView";
import type { DataSourceEntry } from "./api";
import { fmtTime } from "./views/shared";

const entry = (over: Partial<DataSourceEntry> = {}): DataSourceEntry => ({
  name: "Local Argus",
  endpoint: "",
  connection_type: "http",
  auth: null,
  status: "unknown",
  last_checked: null,
  ...over,
});

describe("datasourceView — http entries", () => {
  it("online + datasets: success tone, verbatim ids, same-origin label", () => {
    const v = datasourceView(entry({
      status: "online",
      last_checked: "2026-12-01T02:00:00Z",
      dataset_ids: ["live", "snap"],
    }));
    expect(v.name).toBe("Local Argus");
    expect(v.endpointLabel).toBe("Same origin");
    expect(v.statusLabel).toBe("Online");
    expect(v.statusTone).toBe("success");
    expect(v.kindLabel).toBeNull(); // http needs no kind badge — verbatim elsewhere
    expect(v.lastError).toBeNull();
    expect(v.datasetsText).toContain("live");
    expect(v.datasetsText).toContain("snap");
    expect(v.lastReceivedText).toBe(LAST_RECEIVED_TEXT);
    // raw ISO passthrough — formatting stays the view's job (fmtTime)
    expect(v.lastChecked).toBe("2026-12-01T02:00:00Z");
  });

  it("a set endpoint renders verbatim", () => {
    const v = datasourceView(entry({ endpoint: "http://192.168.1.10:8230" }));
    expect(v.endpointLabel).toBe("http://192.168.1.10:8230");
  });

  it("offline: Offline + error tone + verbatim last_error line", () => {
    const v = datasourceView(entry({
      status: "offline",
      last_error: "Connection timed out after 5s",
      last_checked: "2026-12-01T02:00:00Z",
    }));
    expect(v.statusLabel).toBe("Offline");
    expect(v.statusTone).toBe("error");
    expect(v.lastError).toBe("Connection timed out after 5s");
  });

  it("unknown status: Not tested + neutral — never guessed", () => {
    const v = datasourceView(entry());
    expect(v.statusLabel).toBe("Not tested");
    expect(v.statusTone).toBe("neutral");
    expect(v.lastChecked).toBeNull();
  });

  it("never pinged -> datasets Not available — connection never tested successfully, not a dash", () => {
    const v = datasourceView(entry({ status: "online" })); // online but no cached ids
    expect(v.datasetsText).toContain("Not available");
    expect(v.datasetsText).toContain("connection never tested successfully");
  });

  it("an EMPTY dataset list says no datasets, distinct from untested", () => {
    const v = datasourceView(entry({ dataset_ids: [] }));
    expect(v.datasetsText).toContain("No datasets in this instance");
    expect(v.datasetsText).not.toContain("Not available");
  });
});

describe("datasourceView — non-http entries stay observable (audit E)", () => {
  it("registry-kept 'file' entry: kind verbatim + offline tone + reason", () => {
    // the registry keeps non-http entries with their runtime string
    // (normalizeEntry); the type literal is widened away, same as storage.
    const fileish = {
      ...entry({ name: "files", status: "offline", last_error: "unsupported connection_type" }),
      connection_type: "file",
    } as unknown as DataSourceEntry;
    const v = datasourceView(fileish);
    expect(v.kindLabel).toBe("file");
    expect(v.statusTone).toBe("error");
    expect(v.lastError).toBe("unsupported connection_type");
    expect(v.datasetsText).toContain("Not available");
  });
});

describe("page-level honesty lines", () => {
  it("last-received is ALWAYS Not available — the API exposes no last-received field", () => {
    expect(LAST_RECEIVED_TEXT).toBe("Not available — the API exposes no last-received field");
    for (const st of ["online", "offline", "unknown"] as const) {
      expect(datasourceView(entry({ status: st })).lastReceivedText)
        .toBe("Not available — the API exposes no last-received field");
    }
  });

  it("isolation note covers both clauses in one line", () => {
    expect(ISOLATION_NOTE).toContain("across instances");
    expect(ISOLATION_NOTE).toContain("true isolation");
    expect(ISOLATION_NOTE).toContain("dataset");
    expect(ISOLATION_NOTE).not.toContain("\n");
  });
});

describe("fmtTime — system-locale formatting (Roy 12/01 steer)", () => {
  // Deliberately STRUCTURAL assertions: the formatter follows the host
  // browser's locale (Intl with undefined locale), so a locale-specific
  // string would go red in another CI. Year digits + no NaN hold anywhere.
  it("formats a valid ISO via the system locale without NaN", () => {
    const out = fmtTime("2026-12-01T02:00:00Z");
    expect(out).toContain("2026");
    expect(out).not.toContain("NaN");
    expect(out).not.toBe("2026-12-01T02:00:00Z"); // actually formatted
  });

  it("null -> dash; unparseable -> raw ISO passthrough", () => {
    expect(fmtTime(null)).toBe("—");
    expect(fmtTime("not-a-date")).toBe("not-a-date");
  });
});
