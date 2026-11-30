// Shared presentational bits for the run views (gruvbox-light chips).
import type { RunStatus } from "../api";

const STATUS_STYLE: Record<RunStatus, string> = {
  done: "bg-accent/15 text-accent",
  failed: "bg-alert/15 text-alert",
  running: "bg-warn/15 text-warn",
  unknown: "bg-ink/10 text-ink/70",
};

export function StatusChip({ status }: { status: RunStatus }) {
  const label: Record<RunStatus, string> = {
    done: "完成", failed: "失敗", running: "進行中", unknown: "未知",
  };
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs ${STATUS_STYLE[status] ?? STATUS_STYLE.unknown}`}>
      {label[status] ?? status}
    </span>
  );
}

export function MethodologyBadge({ methodology }: { methodology: string }) {
  const known = methodology === "superpowers";
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-mono ${known ? "bg-accent/15 text-accent" : "bg-ink/10 text-ink/70"}`}>
      {methodology}
    </span>
  );
}

// dev_activity === false -> honest chip; null/absent -> show nothing.
export function NoDevActivityChip({ devActivity }: { devActivity?: boolean | null }) {
  if (devActivity !== false) return null;
  return (
    <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-warn/15 text-warn">
      未觀察到開發活動
    </span>
  );
}

export function fmtTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
}

export function ErrorPanel({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="bg-alert/10 border border-alert/30 rounded-lg p-4 text-alert" role="alert">
      <p className="font-semibold">連線失敗</p>
      <p className="text-sm mt-1 break-all">{message}</p>
      <button
        onClick={onRetry}
        className="mt-3 min-h-[40px] px-4 py-2 rounded bg-alert text-panel text-sm font-semibold"
      >
        重試
      </button>
    </div>
  );
}
