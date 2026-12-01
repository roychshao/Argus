// Shared presentational bits for the run views (v0.0.3.1 blade 3 palette).
// Contrast rules (Global Constraints, Roy-revised):
//  * body text = ink #262522, secondary = ink-soft #6f6e6a (both >=4.5:1);
//  * status/methodology HUES appear only as dot / border / badge-background
//    behind ink or panel text — never as bare text color — EXCEPT error/info
//    which pass 4.5:1 and may be text;
//  * every state is color + text dual-coded; radii <=6px; white panels with
//    1px --color-line borders.
import { useEffect, useRef, useState } from "react";
import type { RunStatus } from "../api";
import { methodologyState, methodologyTone, UNRECOGNIZED } from "../runRow";

const STATUS_STYLE: Record<RunStatus, { dot: string; label: string }> = {
  done: { dot: "bg-success", label: "完成" },
  failed: { dot: "bg-error", label: "失敗" },
  running: { dot: "bg-warning animate-pulse", label: "進行中" },
  unknown: { dot: "bg-neutral", label: "未知" },
};

// chip shell: white-alt panel, 1px line border, ink text; hue lives in the dot.
const CHIP =
  "inline-flex items-center gap-1.5 rounded border border-line bg-panel-alt px-2 py-0.5 text-xs text-ink";

export function StatusChip({ status }: { status: RunStatus }) {
  const s = STATUS_STYLE[status] ?? STATUS_STYLE.unknown;
  return (
    <span className={CHIP} title={`status: ${status}`}>
      <span aria-hidden className={`w-2 h-2 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  );
}

// Tone comes from the SOLE mapping table (tokens.css header) via runRow.ts —
// views must not hand-pick hues.
const TONE_DOT: Record<"success" | "info" | "neutral", string> = {
  success: "bg-success",
  info: "bg-info",
  neutral: "bg-neutral",
};

export function MethodologyBadge({ methodology }: { methodology: string }) {
  const state = methodologyState(methodology);
  const tone = methodologyTone(methodology);
  return (
    <span className={CHIP} title={`methodology: ${methodology || UNRECOGNIZED}`}>
      <span aria-hidden className={`w-2 h-2 rounded-full ${TONE_DOT[tone]}`} />
      <span className="font-mono">{state === "recognized" ? methodology : "未識別"}</span>
    </span>
  );
}

// dev_activity === false -> honest chip (warning hue as dot/border only);
// null/absent/true -> show nothing (not asserted == not claimed).
export function NoDevActivityChip({ devActivity }: { devActivity?: boolean | null }) {
  if (devActivity !== false) return null;
  return (
    <span className={`${CHIP} border-warning/50`} title="dev_activity: false">
      <span aria-hidden className="w-2 h-2 rounded-full bg-warning" />
      未觀察到開發活動
    </span>
  );
}

export function fmtTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  // v0.0.3.1 Task 5 (Roy 12/01 steer): FOLLOW THE USER'S SYSTEM LOCALE —
  // undefined locale = browser default; fixed dateStyle/timeStyle keep the
  // shape stable everywhere. Replaces bare toLocaleString()'s implicit
  // en-US-in-chromium behavior (blade-4 F6) without pinning zh-TW.
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "medium",
  }).format(d);
}

// RunSummary.runtime chip (contract amendment 2026-12-01): renders the
// verbatim id list FIRST on line 2 — category hue (muted-purple) as a dot
// only, ids in ink monospace (m2 contrast rule). Empty list never reaches
// here: runRowModel maps absent/null/empty to null -> no chip at all.
export function RuntimeChip({ ids }: { ids: string[] }) {
  return (
    <span className={CHIP} title={`runtime: ${ids.join(",")}`}>
      <span aria-hidden className="w-2 h-2 rounded-full bg-muted-purple" />
      <span className="font-mono">{ids.join(", ")}</span>
    </span>
  );
}

export function ErrorPanel({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="bg-panel border border-line border-l-4 border-l-error rounded-md p-4" role="alert">
      {/* error hue passes 4.5:1 — allowed as text */}
      <p className="font-semibold text-error">連線失敗</p>
      <p className="text-sm mt-1 text-ink break-all">{message}</p>
      <button
        onClick={onRetry}
        className="mt-3 min-h-[40px] px-4 py-2 rounded-md bg-primary text-panel text-sm font-semibold hover:bg-primary-hover"
      >
        重試
      </button>
    </div>
  );
}

// run_id copy: navigator.clipboard with an execCommand fallback; state is
// text-dual-coded (複製 / 已複製 / 複製失敗), never color-only.
export function CopyButton({ text }: { text: string }) {
  const [state, setState] = useState<"idle" | "ok" | "fail">("idle");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  const flash = (s: "ok" | "fail") => {
    setState(s);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setState("idle"), 2000);
  };

  const copy = async () => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
        flash("ok");
        return;
      }
      throw new Error("clipboard unavailable");
    } catch {
      try {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        const done = document.execCommand("copy");
        document.body.removeChild(ta);
        flash(done ? "ok" : "fail");
      } catch {
        flash("fail");
      }
    }
  };

  const dot =
    state === "ok" ? "bg-success" : state === "fail" ? "bg-error" : "bg-neutral";
  const label = state === "ok" ? "已複製" : state === "fail" ? "複製失敗" : "複製";
  return (
    <button
      type="button"
      aria-label={`複製 run ID ${text}`}
      onClick={copy}
      className="inline-flex min-h-[40px] min-w-[40px] items-center gap-1.5 rounded-md border border-line bg-panel px-2 text-xs text-ink hover:border-primary"
    >
      <span aria-hidden className={`w-2 h-2 rounded-full ${dot}`} />
      {label}
    </button>
  );
}
