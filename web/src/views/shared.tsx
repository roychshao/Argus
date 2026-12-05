// Shared presentational + control bits for the run views (v0.0.3.2 T4).
// Contrast rules (Global Constraints, Roy-revised):
//  * body text = ink, secondary = ink-soft (both >=4.5:1, tokens.css);
//  * C-T4.1 chip recipe (docs/design-system.md §2): background = soft
//    (surface-muted via .chip), text = INK, the hue lives in the 8px dot.
//    A hue may carry TEXT only for the exempted success/error/info trio on
//    canvas/surface — running/warning are dot/rail hues, never text;
//  * C-T4.2: 進行中 / SSE-連線中 use the RUNNING hue (.dot-running), no
//    longer the old warning slot; C-T4.3: the running dot carries a 1px
//    darkened ring so the 3:1 non-text floor holds (see theme.css);
//  * every state is color + text dual-coded; radii <=6px; colors ONLY via
//    tokens.css, referenced through theme.css utilities or real-token
//    tailwind classes (the v0.0.3.1 transitional alias block was retired in
//    T5 — an alias-class name here would render nothing).
import {
  useEffect, useRef, useState,
  type ButtonHTMLAttributes, type InputHTMLAttributes,
  type ReactNode, type SelectHTMLAttributes,
} from "react";
import type { RunStatus } from "../api";
import { methodologyState, methodologyTone, UNRECOGNIZED } from "../runRow";

// Viewport width (resize-tracked) — the pure breakpoint MAPS live in App
// (shellMode) and RunsList (runsLayout); this is only the measurement.
export function useViewportWidth(): number {
  const [width, setWidth] = useState(() => window.innerWidth);
  useEffect(() => {
    const onResize = () => setWidth(window.innerWidth);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  return width;
}

// ------------------------------------------------------------- Badge/chips
export type BadgeTone =
  | "success" | "error" | "running" | "neutral" | "info" | "warning" | "muted-purple";

// running -> .dot-running (hue + contrast ring, C-T4.2/C-T4.3); every other
// tone is a real-token tailwind class (never an alias).
const TONE_DOT: Record<BadgeTone, string> = {
  success: "bg-success",
  error: "bg-error",
  running: "dot-running",
  neutral: "bg-neutral",
  info: "bg-info",
  warning: "bg-warning",
  "muted-purple": "bg-muted-purple",
};

export function Badge({
  tone, pulse, title, className = "", children,
}: {
  tone: BadgeTone; pulse?: boolean; title?: string; className?: string; children: ReactNode;
}) {
  return (
    // max-w-full (CF-6.1, task-5 review): .chip is inline-flex with
    // white-space:nowrap — unconstrained it grew past narrow table columns.
    // v0.0.4.1 T1 (Roy typography ruling): long identifier VALUES no longer
    // opt into wrapping — their span carries .truncate-1 (nowrap + ellipsis,
    // min-width:0), the dot stays OUTSIDE the truncating span and never
    // shrinks, and Badge.title carries the full value.
    <span className={`chip max-w-full ${className}`} title={title}>
      <span
        aria-hidden
        className={`w-2 h-2 shrink-0 rounded-full ${TONE_DOT[tone]}${pulse ? " animate-pulse" : ""}`}
      />
      {children}
    </span>
  );
}

// Status is never color-only: dot + label (v0.0.3.1 doctrine, unchanged).
const STATUS_STYLE: Record<RunStatus, { tone: BadgeTone; label: string; pulse?: boolean }> = {
  done: { tone: "success", label: "Completed" },
  failed: { tone: "error", label: "Failed" },
  running: { tone: "running", label: "Running", pulse: true }, // C-T4.2: running hue replaces warning
  unknown: { tone: "neutral", label: "Unknown" },
};

export function StatusChip({ status }: { status: RunStatus }) {
  const s = STATUS_STYLE[status] ?? STATUS_STYLE.unknown;
  return (
    <Badge tone={s.tone} pulse={s.pulse} title={`status: ${status}`}>
      {s.label}
    </Badge>
  );
}

// Tone comes from the SOLE mapping table (tokens.css header) via runRow.ts —
// views must not hand-pick hues.
export function MethodologyBadge({ methodology }: { methodology: string }) {
  const state = methodologyState(methodology);
  const tone = methodologyTone(methodology);
  return (
    <Badge tone={tone} title={`methodology: ${methodology || UNRECOGNIZED}`}>
      <span className="font-mono truncate-1">{state === "recognized" ? methodology : "unrecognized"}</span>
    </Badge>
  );
}

// dev_activity === false -> honest chip (warning hue as dot/border only);
// null/absent/true -> show nothing (not asserted == not claimed).
// v0.0.8 R3 (review V3): the chip is SHELL CHROME, not a content area —
// the old `whitespace-normal` let it wrap to 4-5 lines inside narrow table
// columns (87x78px box, 151px row). Word-wrap is a content privilege; this
// renders through .truncate-1 (single line + ellipsis, .chip already clips)
// and the full sentence rides the title.
export function NoDevActivityChip({ devActivity }: { devActivity?: boolean | null }) {
  if (devActivity !== false) return null;
  return (
    <Badge tone="warning" title="No development activity observed - dev_activity: false"
           className="border-warning/50">
      <span className="min-w-0 truncate-1">No development activity observed</span>
    </Badge>
  );
}

// RunSummary.runtime chip (contract amendment 2026-12-01): renders the
// verbatim id list — category hue (muted-purple) as a dot only, ids in ink
// monospace. Empty list never reaches here: runRowModel maps absent/null/
// empty to null -> no chip at all.
export function RuntimeChip({ ids }: { ids: string[] }) {
  return (
    <Badge tone="muted-purple" title={`runtime: ${ids.join(",")}`}>
      <span className="font-mono truncate-1">{ids.join(", ")}</span>
    </Badge>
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

// ------------------------------------------------------------- controls
type ButtonVariant = "primary" | "secondary" | "destructive" | "ghost";

export function Button({
  variant = "secondary", className = "", type = "button", ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return <button type={type} className={`btn btn-${variant} ${className}`} {...rest} />;
}

export function Input({ className = "", ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`field ${className}`} {...rest} />;
}

export function Select({ className = "", children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={`field ${className}`} {...rest}>{children}</select>;
}

// Tabs — the datasource switcher (role=tablist; the controlled panel is the
// runs table, linked via aria-controls by the caller when it has an id).
export function Tabs({
  items, active, onChange, ariaLabel, controlsId,
}: {
  items: string[]; active: number; onChange: (i: number) => void;
  ariaLabel?: string; controlsId?: string;
}) {
  return (
    <div role="tablist" aria-label={ariaLabel} className="flex flex-wrap gap-2">
      {items.map((name, i) => (
        <button
          key={name}
          type="button"
          role="tab"
          aria-selected={i === active}
          aria-controls={controlsId}
          title={name}
          onClick={() => onChange(i)}
          className={`btn btn-secondary max-w-full${i === active ? " tab-active" : ""}`}
        >
          {/* v0.0.4.1 T1: datasource names are identifiers — one line,
              ellipsis, full value on title (above). */}
          <span className="truncate-1">{name}</span>
        </button>
      ))}
    </div>
  );
}

// ------------------------------------------------------------- panels
/** V4b state audit: an EMPTY registry is a stated absence, never a
 *  spinner-forever or a silently Not-available dashboard (shared by the
 *  Dashboard and RunDetail no-datasource guards). */
export const NO_DATASOURCE_TEXT = "No datasource configured — add one on the Datasources page.";

export function ErrorPanel({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="card rail-error p-4" role="alert">
      {/* error hue passes 4.5:1 — allowed as text */}
      <p className="font-semibold text-error">Connection failed</p>
      <p className="text-sm mt-1 text-ink break-all">{message}</p>
      <Button variant="secondary" className="mt-3 px-4" onClick={onRetry}>
        Retry
      </Button>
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
  const label = state === "ok" ? "Copied" : state === "fail" ? "Copy failed" : "Copy";
  return (
    <Button
      variant="secondary"
      aria-label={`Copy run ID ${text}`}
      onClick={copy}
      // shrink-0 (v0.0.4.1 T1): beside a .truncate-1 run_id the button must
      // never squeeze — it is the 40px touch target, not the flex victim.
      className="min-w-[40px] shrink-0 px-2 text-xs whitespace-nowrap"
    >
      <span aria-hidden className={`w-2 h-2 rounded-full ${dot}`} />
      {label}
    </Button>
  );
}
