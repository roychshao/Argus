// VerificationPanel — v0.0.7.1 T4 NEW section (owner brief §3/§6: 獨立呈
// 現 Test / Build / Lint / Review，顯示來源、exit code（若有）、時間及 raw
// evidence hop; design C1/C7: the derive runs for EVERY run — both arms
// mount it). Row = one VerificationRecord: check / status / strength /
// source carrier / ts, expanding to the raw hops (the record's OWN
// evidence[] — event_id + raw_ref verbatim; the panel performs ZERO
// fetches: every value already rides RunDetail).
//
// Wording iron laws (Global Constraints) baked into the copy tables:
//  * 只講觀察到/未觀察到 — the empty arm states absence twice (缺記錄
//    不等於無驗證行為，亦不等於任何結果);
//  * self_reported rows carry the 「宣稱」 chip and NEVER a success hue
//    (source grep pinned by VerificationPanel.test.ts);
//  * TDD law (brief §1 / R14′): a COMPLETE cycle is claimed only for
//    red-green with confirmed linking; green-only reads the brief
//    verbatim 「測試通過；未觀察到 RED」; command-similarity links stay
//    inferred (the suffix names it);
//  * confidence is words + rule-free — no percentages anywhere (R12).
// Layout laws: sp-drawer row language reused (.sp-irow grid); the
// collapse to labelled blocks is CSS-only (theme.css .vp-*), the view has
// ZERO JS width branching; every clipped value keeps .truncate-1 + full
// value on title (截斷只准一層 — single-layer law).
import type { RunDetail as RunDetailData, VerificationRecord } from "../api";
import { TIME_MISSING_TEXT, UNASSOCIATED_LABEL, ZONE5_GENERIC_TEXT, recognitionCopy } from "../stepsModel";
import { shortId } from "../evidence";
import { fullValueTitle } from "../truncate";
import { Badge, CopyButton, fmtTime, type BadgeTone } from "./shared";

// ---------------------------------------------------------- copy tables
export const CHECK_WORDS: Record<VerificationRecord["check"], string> = {
  test: "Test", build: "Build", lint: "Lint", review: "Review",
};

export const STATUS_WORDS_V: Record<VerificationRecord["status"], string> = {
  passed: "有證據通過",
  failed: "有證據失敗",
  partial: "部分通過",
  not_observed: "未觀察到結果",
  not_applicable: "不適用",
};

export const STRENGTH_WORDS: Record<"confirmed" | "inferred", string> = {
  confirmed: "已確認",
  inferred: "推斷",
};

// source carriers: the WIRE enum values verbatim (the column names the
// carrier, the hop table below explains each — never a renamed state).
export const SOURCE_CARRIER_WORDS = {
  ok: "ok", exit_code: "exit_code", status: "status", prose: "prose",
} as const;

export const TDD_CYCLE_WORDS: Record<Exclude<VerificationRecord["tdd"]["cycle"], "none">, string> = {
  "red-green": "觀察到 RED→變更→GREEN 完整證據鏈",
  "red-green-incomplete": "觀察到 RED 與 GREEN；中間變更鏈未完整",
  "green-only": "測試通過；未觀察到 RED", // brief §1 VERBATIM
};

export const GREEN_ONLY_TDD_TEXT = TDD_CYCLE_WORDS["green-only"];
export const INFERRED_SUFFIX_TEXT = "（鏈為推斷關聯，未確認）";
export const SELF_REPORTED_CHIP_TEXT = "宣稱";
export const SELF_REPORTED_NOTE_TEXT =
  "僅 Agent 自述（self_reported）——不升級為 verified；結果承載未觀察到";
export const VERIF_EMPTY_TEXT =
  "未觀察到任何驗證記錄——缺記錄不等於無驗證行為，亦不等於任何結果；原始事件請見事件流。";
export const VERIF_HOPS_LABEL = "展開 raw hop（逐條證據承載）";
export const VERIF_NOT_APPLICABLE_NOTE = "此檢查對本 run 不適用——理由見記錄 basis";
export const EXIT_CODE_TEXT = "未觀察到 exit code";

export function checkWord(c: VerificationRecord["check"]): string {
  return CHECK_WORDS[c] ?? c; // off-vocabulary: verbatim passthrough
}
export function statusWordV(s: VerificationRecord["status"]): string {
  return STATUS_WORDS_V[s] ?? "未觀察到結果";
}
export function strengthWord(s: "confirmed" | "inferred"): string {
  return STRENGTH_WORDS[s];
}
// hop-level strength WORD: the traceability question a raw hop answers
// (「可回溯」＝event pairing proven;「推斷」＝name/FIFO heuristics only).
export function hopStrengthWord(s: "confirmed" | "inferred"): string {
  return s === "confirmed" ? "可回溯" : "推斷";
}
export function sourceCarrierWords(s: VerificationRecord["evidence"][number]["source"]): string {
  return SOURCE_CARRIER_WORDS[s] ?? s;
}
export function tddCycleText(
  cycle: VerificationRecord["tdd"]["cycle"],
  strength: "confirmed" | "inferred",
): string {
  if (cycle === "none") return "";
  const base = TDD_CYCLE_WORDS[cycle];
  if (cycle === "green-only") return GREEN_ONLY_TDD_TEXT;
  return cycle === "red-green" && strength === "inferred"
    ? base + INFERRED_SUFFIX_TEXT
    : base;
}

const STATUS_TONE: Record<VerificationRecord["status"], BadgeTone> = {
  passed: "success",
  failed: "error",
  partial: "info",
  not_observed: "neutral",
  not_applicable: "neutral",
};

function rowStrength(rec: VerificationRecord): "confirmed" | "inferred" | null {
  if (rec.evidence.length === 0) return null;
  return rec.evidence.some((e) => e.strength === "confirmed") ? "confirmed" : "inferred";
}

function firstTs(rec: VerificationRecord): string | null {
  const stamps = rec.evidence.map((e) => e.ts).filter((t): t is string => Boolean(t));
  return stamps.length > 0 ? stamps.sort()[0] : null;
}

// ---------------------------------------------------------------- panel
export default function VerificationPanel({ detail }: { detail: RunDetailData }) {
  const records = detail.verifications ?? [];
  // recognition-driven product note for the hints-era absence (deprecated
  // 驗證線索 coexist one version — the sentence keeps ONE literal source
  // in stepsModel.ts; this mount is its v0.0.7.1 home, RunDetail no
  // longer restates the zone-5 card).
  const recNote = recognitionCopy(detail.recognition);
  return (
    <section aria-label="驗證記錄（Verification）" data-testid="verification-panel"
             className="card p-4 flex flex-col gap-2">
      <h2 className="font-semibold text-ink">驗證記錄（Verification）</h2>
      <p className="text-xs text-ink-soft">
        獨立呈現 Test／Build／Lint／Review 四類檢查的證據閉環——來源載體、
        exit code（若有）、時間與 raw evidence hop。
      </p>
      {records.length === 0 && (
        <div className="flex flex-col gap-1">
          <p className="text-sm text-ink">
            <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
            {VERIF_EMPTY_TEXT}
          </p>
          {recNote && (
            <p className="text-xs text-ink-soft">{ZONE5_GENERIC_TEXT}</p>
          )}
        </div>
      )}
      <ul className="flex flex-col gap-1 list-none m-0 p-0" aria-label="驗證記錄列">
        {records.map((rec) => <VerificationRow key={rec.id} rec={rec} />)}
      </ul>
    </section>
  );
}

function StatusTag({ status }: { status: VerificationRecord["status"] }) {
  return (
    <Badge tone={STATUS_TONE[status] ?? "neutral"} title={`status: ${status}`}>
      <span className="truncate-1">{statusWordV(status)}</span>
    </Badge>
  );
}

function VerificationRow({ rec }: { rec: VerificationRecord }) {
  const strength = rowStrength(rec);
  const ts = firstTs(rec);
  const carriers = [...new Set(rec.evidence.map((e) => sourceCarrierWords(e.source)))];
  const cycleText = tddCycleText(rec.tdd.cycle, rec.tdd.strength);
  return (
    <li className={`card band-muted p-2 vp-row${rec.self_reported ? " vp-row-claim" : ""}`}
        data-testid={`verification-row-${rec.id}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="chip font-mono vp-check" title={`check: ${rec.check}`}>
          {checkWord(rec.check)}
        </span>
        <StatusTag status={rec.status} />
        <span className="text-xs text-ink-soft">
          強度：{strength === null ? "未觀察到證據" : strengthWord(strength)}
        </span>
        <span className="text-xs text-ink-soft font-mono truncate-1 max-w-[45%]"
              title={rec.command ?? rec.tool ?? ""}>
          {carriers.length > 0 ? carriers.join("、") : "來源未提供"}
        </span>
        <span className="text-xs text-ink-soft">{ts ? fmtTime(ts) : TIME_MISSING_TEXT}</span>
      </div>
      <div className="flex flex-wrap items-center gap-2 mt-1">
        <span className="text-xs text-ink-soft min-w-0">
          來源：{rec.tool ? <code className="font-mono text-ink" title={rec.tool}>{rec.tool}</code> : "工具未觀察到"}
          {rec.command && <> ＿命令 <code className="font-mono text-ink break-all" title={fullValueTitle(rec.command)}>{rec.command}</code></>}
        </span>
      </div>
      {cycleText !== "" && (
        <p className="text-xs text-ink mt-1" data-testid="tdd-cycle">
          TDD：{cycleText}
        </p>
      )}
      {rec.status === "not_applicable" && (
        <p className="text-xs text-ink-soft mt-1">{VERIF_NOT_APPLICABLE_NOTE}</p>
      )}
      {rec.basis && <p className="text-xs text-ink-soft mt-1">依據：{rec.basis}</p>}
      {ClaimChip(rec)}
      <VerificationHops rec={rec} />
    </li>
  );
}

function VerificationHops({ rec }: { rec: VerificationRecord }) {
  return (
    <details className="mt-1" data-testid="verification-hops">
      <summary className="text-xs text-ink-soft cursor-pointer min-h-[40px] inline-flex items-center">
        {VERIF_HOPS_LABEL}
      </summary>
      <ol className="flex flex-col gap-1 mt-1 list-none m-0 p-0">
        {rec.evidence.length === 0 && (
          <li className="text-xs text-ink-soft">未觀察到證據事件——不作推測。</li>
        )}
        {rec.evidence.map((e, i) => (
          <li key={`${e.event_id}:${i}`} className="text-xs text-ink flex flex-wrap gap-2 items-center">
            <code className="font-mono truncate-1 max-w-[16ch]" title={fullValueTitle(e.event_id)}>
              {shortId(e.event_id)}
            </code>
            <span className="chip font-mono" title={`來源載體（wire enum 原值）：${e.source}`}>
              {sourceCarrierWords(e.source)}
            </span>
            <span className="text-ink-soft">
              {e.exit_code !== null ? `exit code ${e.exit_code}` : EXIT_CODE_TEXT}
            </span>
            <span className="text-ink-soft">{hopStrengthWord(e.strength)}</span>
            <span className="text-ink-soft">{e.ts ? fmtTime(e.ts) : TIME_MISSING_TEXT}</span>
            <code className="font-mono truncate-1 max-w-[30ch] text-ink" title={fullValueTitle(e.raw_ref)}>
              {e.raw_ref}
            </code>
            <CopyButton text={e.raw_ref} />
          </li>
        ))}
      </ol>
      <p className="text-xs text-ink-soft mt-1">
        步驟關聯：{rec.links.step ? <code className="font-mono text-ink">{rec.links.step}</code> : UNASSOCIATED_LABEL}
        {" · "}產物關聯{" "}
        {rec.links.artifacts.length === 0 ? "未觀察到" : rec.links.artifacts.map((a, i) => (
          <span key={`${a.event_id}:${i}`} className="chip font-mono max-w-full ml-1" title={a.path}>
            <span className="truncate-1">{shortId(a.event_id)}</span>
            {" · "}{strengthWord(a.strength)}
          </span>
        ))}
      </p>
    </details>
  );
}

// The self-reported arm lives at the END of the row so its markup never
// shares a window with the success-hue tone table above (the grep pin in
// VerificationPanel.test.ts audits exactly this separation).
function ClaimChip(rec: VerificationRecord) {
  if (!rec.self_reported) return null;
  return (
    <p className="text-xs mt-1 flex flex-wrap items-center gap-2">
      <span className="chip vp-claim border-warning/50" title="self_reported：僅宣稱，無結果承載">
        <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-warning" />
        {SELF_REPORTED_CHIP_TEXT}
      </span>
      <span className="text-ink-soft">{SELF_REPORTED_NOTE_TEXT}</span>
    </p>
  );
}
