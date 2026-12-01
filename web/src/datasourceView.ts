// datasourceView — the PURE display model behind the Datasources page
// (v0.0.3.1 Task 5, plan Step 1). The view renders exactly what this
// returns, so the honesty semantics are testable without a DOM.
//
// Honesty rules baked in (Global Constraints / audit E):
//  * Status is color + TEXT dual-coded: statusTone picks the dot hue,
//    statusLabel carries the word — never color-only.
//  * No new API fields: the registry entry is the sole input. '本 instance
//    datasets' comes from dataset_ids cached on the entry by a SUCCESSFUL
//    ping (registry.pingAndMark); never pinged -> honest Not available,
//    empty list -> a DIFFERENT honest message (a fact, not a missing value).
//  * 最近接收時間 is ALWAYS 「Not available（API 未提供）」— no endpoint
//    exposes a per-datasource last-received timestamp (Review Focus 5).
//  * Non-http entries stay observable: the registry (audit E) already
//    keeps them pinned offline with a reason; this view CONSUMES
//    connection_type verbatim instead of re-parsing storage.

import type { DataSourceEntry } from "./api";

// The page-level fixed lines (verbatim — brief's Interfaces wording):
export const LAST_RECEIVED_TEXT = "Not available（API 未提供）";
export const ISOLATION_NOTE =
  "多來源隔離：跨 instance＝真隔離；同 instance 以 dataset 區分。";

const STATUS_TEXT: Record<string, { label: string; tone: "success" | "error" | "neutral" }> = {
  online: { label: "上線", tone: "success" },
  offline: { label: "離線", tone: "error" },
  unknown: { label: "未測試", tone: "neutral" },
};

export interface DatasourceViewModel {
  name: string;
  /** endpoint verbatim, or the same-origin label when empty. */
  endpointLabel: string;
  statusLabel: string;
  /** dot hue only (m2 contrast rule: hue never as bare text color). */
  statusTone: "success" | "error" | "neutral";
  /** connection_type verbatim for non-http entries (observability);
   *  null for plain http — http needs no kind badge. */
  kindLabel: string | null;
  /** raw ISO passthrough — formatting is the view's job (fmtTime). */
  lastChecked: string | null;
  /** verbatim failure reason when present. */
  lastError: string | null;
  /** the 「本 instance datasets: …」 value (ids joined, or honest text). */
  datasetsText: string;
  /** 「最近接收時間」 value — structurally constant, never derived. */
  lastReceivedText: string;
}

export function datasourceView(e: DataSourceEntry): DatasourceViewModel {
  // connection_type is a runtime string (audit E widened the literal);
  // read it defensively so an old strict-typed object still renders.
  const kind = typeof e.connection_type === "string" ? e.connection_type : "http";
  const s = STATUS_TEXT[e.status] ?? STATUS_TEXT.unknown;
  let datasetsText: string;
  if (Array.isArray(e.dataset_ids)) {
    datasetsText = e.dataset_ids.length
      ? e.dataset_ids.join("、")
      : "（此 instance 無 dataset）";
  } else {
    datasetsText = "Not available（尚未成功測試連線）";
  }
  return {
    name: e.name,
    endpointLabel: e.endpoint || "（同來源）",
    statusLabel: s.label,
    statusTone: s.tone,
    kindLabel: kind === "http" ? null : kind,
    lastChecked: e.last_checked ?? null,
    lastError: e.last_error ?? null,
    datasetsText,
    lastReceivedText: LAST_RECEIVED_TEXT,
  };
}
