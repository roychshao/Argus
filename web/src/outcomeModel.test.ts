// outcomeModel.test.ts — v0.0.7.1 T4 pure guards (node-only vitest; the
// repo's no-jsdom discipline: the badges render EXACTLY what these
// functions return, so the four-badge independence law (Review Focus 5)
// is testable without a DOM.
//
// Pins:
//  * deriveOutcome TRUTH TABLE over verifications[].status (context law):
//    passed>0 & failed==0 & not_observed==0 & partial==0 -> Success with evidence;
//    any failed -> Failed; mixed -> Partially verified; only-not_observed -> Not sufficiently verified;
//    absent/empty -> No verification records observed（缺資料≠通過）.
//  * self-reported rows NEVER push the rollup up: a Claim row is
//    status not_observed (backend law) so a passed+self_reported mix
//    lands Partially verified, never Success with evidence (adversarial nail).
//  * deriveEvidenceCompleteness: high|medium|low + rule-ID list ONLY
//    (R12: no percentages/probability strings anywhere in the output);
//    EC2 (confirmed verification evidence) is REQUIRED for high — an
//    all-inferred strength mix caps at medium.
//  * overviewBadges: FOUR badges, each driven by ONE disjoint source
//    field; mutate any single source -> EXACTLY that badge changes
//    (RF-5 — 互不覆蓋, no single green badge).
import { describe, expect, it } from "vitest";
import {
  OUTCOME_LABELS, COMPLETENESS_RULES, deriveEvidenceCompleteness,
  deriveOutcome, overviewBadges, VERIFICATION_STATUS_ORDER,
  verificationStatusCounts, type BadgeView,
} from "./outcomeModel";
import type {
  RunDetail, VerificationRecord, StepPhase, WorkflowSteps,
} from "./api";

const ev = (over: Partial<VerificationRecord["evidence"][number]> = {}) => ({
  event_id: "0194f1c2-7a3d-7abc-8def-0123456789ab",
  source: "ok" as const, exit_code: null, strength: "confirmed" as const,
  raw_ref: "raw://demo:42/0194f1c2", ts: "2026-12-03T01:00:00+00:00", ...over,
});
const verif = (over: Partial<VerificationRecord> = {}): VerificationRecord => ({
  id: "ver-aaaa0001", check: "test", status: "passed", self_reported: false,
  tool: "terminal", command: "vitest run", basis: null,
  evidence: [ev()], links: { step: null, artifacts: [] },
  tdd: { cycle: "none", red: null, green: null, strength: "confirmed" },
  ...over,
});
const phase = (over: Partial<StepPhase> & { phase: string }): StepPhase => ({
  status: "done", span: null, instances: [], ...over,
});
const steps = (phases: StepPhase[]): WorkflowSteps => ({ phases, order_notes: [] });
const baseDetail = (extra: Partial<RunDetail> = {}): RunDetail => ({
  run_id: "run-root", title: null, started: "2026-12-03T00:00:00+00:00",
  methodology: "superpowers",
  recognition: "recognized",
  stages: [{ name: "s", kind: "other", status: "done", started: null, ended: null, worker: null }],
  steps: steps([phase({ phase: "implement",
    instances: [{ marker: "m", skill: "s", event_id: "0194f1c2-7a3d-7abc-8def-0123456789ab",
      seq: 1, ts: null, worker_id: "run-root", ordinal: 1 }],
    steps: [{ step_id: "s:1", title: "t", status: "done", evidence: ["0194f1c2-7a3d-7abc-8def-0123456789ab"] }] })]),
  verifications: [verif()],
  artifacts: [{ path: "/a/b.ts", kind: "source",
    occurrences: [{ event_id: "0194f1c2-7a3d-7abc-8def-0123456789ab", seq: 2,
      occurred_at: "2026-12-03T01:00:00+00:00", worker_id: "run-root",
      ok: true, call_name: "write_file", stage: null }] }],
  relations: [{ kind: "verified-by", a_type: "verification", a_id: "ver-aaaa0001",
    b_type: "artifact",
    b_id: "0194f1c2-7a3d-7abc-8def-0123456789ab", strength: "confirmed", basis: "x" }],
  ...extra,
});
const badge = (list: BadgeView[], key: string): BadgeView => {
  const b = list.find((x) => x.key === key);
  if (!b) throw new Error(`missing badge ${key}`);
  return b;
};

// ------------------------------------------------------------ outcome rollup
describe("deriveOutcome — truth table (pinned per owner brief §3 / plan Task-4)", () => {
  it("absent / empty verifications -> no-records（缺資料≠通過）", () => {
    for (const v of [undefined, []]) {
      const o = deriveOutcome(v);
      expect(o.state).toBe("no-records");
      expect(o.label).toBe(OUTCOME_LABELS["no-records"]);
      expect(o.tone).toBe("neutral");
    }
  });
  it("passed>0 & failed==0 & not_observed==0 & partial==0 -> evidenced-success", () => {
    expect(deriveOutcome([verif()]).state).toBe("evidenced-success");
    // not_applicable rows are irrelevant to the success condition:
    expect(deriveOutcome([verif(), verif({ id: "v2", status: "not_applicable" })]).state)
      .toBe("evidenced-success");
  });
  it("ANY failed -> Failed (even beside passes)", () => {
    expect(deriveOutcome([verif(), verif({ id: "v2", status: "failed" })]).state)
      .toBe("failed");
    expect(deriveOutcome([verif({ id: "v3", status: "failed" })]).state).toBe("failed");
  });
  it("MIXED passed + (not_observed|partial) -> Partially verified", () => {
    expect(deriveOutcome([verif(), verif({ id: "v2", status: "not_observed" })]).state)
      .toBe("partial");
    expect(deriveOutcome([verif(), verif({ id: "v2", status: "partial" })]).state)
      .toBe("partial");
  });
  it("ONLY not_observed / only partial / only not_applicable -> Not sufficiently verified", () => {
    for (const s of ["not_observed", "partial", "not_applicable"] as const) {
      expect(deriveOutcome([verif({ id: "v1", status: s })]).state).toBe("insufficient");
    }
  });
  it("adversarial nail: self_reported rows NEVER upgrade the rollup", () => {
    // A Claim row ships status not_observed (T2 backend law); passed +
    // self_reported must read Partially verified, never Success with evidence.
    const mix = [verif(), verif({ id: "v2", status: "not_observed", self_reported: true })];
    expect(deriveOutcome(mix).state).toBe("partial");
    // F-T4-R4 SYMMETRIC GUARD (controller ruling, v0.0.7.1 T5) — the
    // former pin here asserted evidenced-success for a wire-LIE
    // (self_reported AND passed); that arm was the finding. Mirroring
    // verificationTiers' tier3 verdictOk refusal, a Claim row is NEVER
    // evidence in any direction: a Claim-only run reads 「ClaimCompleted；
    // Not observed驗證證據」, a Claim mixed with real evidence reads Partially verified.
    const liar = deriveOutcome([verif({ id: "v3", status: "passed", self_reported: true })]);
    expect(liar.state).toBe("claimed");
    expect(liar.label).toBe("Claimed complete; verification evidence not observed");
    expect(liar.tone).toBe("warning");
    expect(deriveOutcome([verif(), verif({ id: "v4", status: "passed",
                                           self_reported: true })]).state)
      .toBe("partial");
    // the guard must not SOFTEN failure either: self_reported carries no
    // verdict — real failure evidence still wins over the claim.
    expect(deriveOutcome([verif({ status: "failed" }),
                          verif({ id: "v5", status: "passed",
                                  self_reported: true })]).state)
      .toBe("failed");
    // mutation knife: if the claimed arm is deleted, the all-Claim run
    // falls to the status rollup -> evidenced-success -> RED here.
  });
  it("outcome strings carry no percentages (R12) and no simplified glyphs", () => {
    for (const v of [undefined, [verif()], [verif({ status: "failed" })]] as const) {
      const o = deriveOutcome(v);
      expect(`${o.label}${o.note}`).not.toMatch(/\d\s*[%％]|機率|概率|probability/i);
      expect(`${o.label}${o.note}`).not.toMatch(/[证观显来录说调运图页线实时为义书传离种强写学审设试读态处员际发变艺独顾预领]/);
    }
  });
  it("strength/links NEVER feed the outcome rollup (source disjointness, RF-5)", () => {
    const a = deriveOutcome([verif()]);
    const b = deriveOutcome([verif({ evidence: [ev({ strength: "inferred" })] })]);
    expect(b).toEqual(a);
  });
});

// ---------------------------------------------------- evidence completeness
describe("deriveEvidenceCompleteness — high|medium|low + rule-ID list (R12)", () => {
  it("every rule absent -> low with an EMPTY basis list（unknown≠0 不套用 here: nothing hit）", () => {
    const c = deriveEvidenceCompleteness(baseDetail({
      steps: undefined, verifications: undefined, artifacts: undefined,
      relations: undefined,
    }), 0);
    expect(c.level).toBe("low");
    expect(c.basis).toEqual([]);
  });
  it("EC2 (confirmed verification evidence) missing caps the level at medium", () => {
    const allInferred = baseDetail({
      verifications: [verif({ evidence: [ev({ strength: "inferred" })] })],
    });
    expect(deriveEvidenceCompleteness(allInferred, 5).level).toBe("medium");
    expect(deriveEvidenceCompleteness(allInferred, 5).basis)
      .not.toContain(COMPLETENESS_RULES.EC2.id);
  });
  it("EC2 + >=3 other hits -> high", () => {
    const c = deriveEvidenceCompleteness(baseDetail(), 3);
    expect(c.level).toBe("high");
    for (const id of ["EC1", "EC2", "EC3", "EC4", "EC5"]) {
      expect(c.basis).toContain((COMPLETENESS_RULES as Record<string, { id: string }>)[id].id);
    }
  });
  it("EC1 ruleHits ABSENT (undefined == not provided) never hits — 不補猜", () => {
    const c = deriveEvidenceCompleteness(baseDetail(), undefined);
    expect(c.basis).not.toContain(COMPLETENESS_RULES.EC1.id);
  });
  it("EC4 requires an OBSERVED step evidence event; empty step rows never hit", () => {
    const c = deriveEvidenceCompleteness(baseDetail({
      steps: steps([phase({ phase: "plan",
        steps: [{ step_id: "p:1", title: "t", status: "unobserved", evidence: [] }] })]),
    }), 3);
    expect(c.basis).not.toContain(COMPLETENESS_RULES.EC4.id);
  });
  it("EC5 requires a CONFIRMED relation edge; inferred-only never hits", () => {
    const c = deriveEvidenceCompleteness(baseDetail({
      relations: [{ kind: "candidate", a_type: "verification", a_id: "v",
        b_type: "artifact", b_id: "a", strength: "inferred",
        // byte-for-byte == backend candidate-edge basis text (F-T4-R2):
        // argus/backend/query.py:935-939 (verification observation within
        // 60s of the artifact occurrence — temporal proximity only, ...)
        basis: "verification observation within 60s of the artifact occurrence — temporal proximity only, candidate relation (anti-temporal-guessing: never confirmed)" }],
    }), 3);
    expect(c.basis).not.toContain(COMPLETENESS_RULES.EC5.id);
  });
  it("outputs are level words + rule IDs — no percentages (R12)", () => {
    const c = deriveEvidenceCompleteness(baseDetail(), 3);
    expect(["high", "medium", "low"]).toContain(c.level);
    for (const id of c.basis) expect(id).toMatch(/^EC[1-5]$/);
  });
});

// --------------------------------------------------- the four badges (RF-5)
describe("overviewBadges — four independent sources; mutate one -> one cell", () => {
  it("shape: exactly four keys, fixed order, each declares its ONE source", () => {
    const bs = overviewBadges(baseDetail(), { ruleHits: 3 });
    expect(bs.map((b) => b.key))
      .toEqual(["run-status", "recognition", "outcome", "completeness"]);
    for (const b of bs) expect(b.source.trim().length).toBeGreaterThan(0);
  });
  it("the four badges never collapse to one green: running+insufficient mix", () => {
    const d = baseDetail({
      stages: [{ name: "s", kind: "other", status: "running", started: null, ended: null, worker: null }],
      recognition: "unrecognized",
      steps: undefined, artifacts: undefined, relations: undefined,
      verifications: [verif({ status: "not_observed", evidence: [] })],
    });
    const bs = overviewBadges(d, { ruleHits: 0 });
    expect(bs.map((b) => b.tone)).toEqual(["running", "neutral", "neutral", "neutral"]);
    expect(bs.some((b) => b.tone === "success")).toBe(false);
  });
  it("mutate stages -> ONLY run-status changes", () => {
    const a = overviewBadges(baseDetail(), { ruleHits: 3 });
    const b = overviewBadges(baseDetail({
      stages: [{ name: "s", kind: "other", status: "failed", started: null, ended: null, worker: null }],
    }), { ruleHits: 3 });
    expect(badge(b, "run-status")).not.toEqual(badge(a, "run-status"));
    for (const k of ["recognition", "outcome", "completeness"]) {
      expect(badge(b, k)).toEqual(badge(a, k));
    }
  });
  it("mutate recognition -> ONLY recognition changes (all five states)", () => {
    for (const r of ["recognized", "insufficient-evidence", "unrecognized", "unknown", "ambiguous"] as const) {
      const b = overviewBadges(baseDetail({ recognition: r }), { ruleHits: 3 });
      expect(badge(b, "recognition").value).toBe(r);
      const a = overviewBadges(baseDetail(), { ruleHits: 3 });
      for (const k of ["run-status", "outcome", "completeness"] as const) {
        expect(badge(b, k)).toEqual(badge(a, k));
      }
    }
  });
  it("mutate verifications[].STATUS -> ONLY outcome changes (strength untouched)", () => {
    const a = overviewBadges(baseDetail(), { ruleHits: 3 });
    const b = overviewBadges(baseDetail({
      verifications: [verif({ status: "not_observed" })],
    }), { ruleHits: 3 });
    expect(badge(b, "outcome")).not.toEqual(badge(a, "outcome"));
    for (const k of ["run-status", "recognition", "completeness"] as const) {
      expect(badge(b, k)).toEqual(badge(a, k));
    }
  });
  it("mutate ruleHits / artifacts / relations strength -> ONLY completeness changes", () => {
    const a = overviewBadges(baseDetail(), { ruleHits: 3 });
    const m1 = overviewBadges(baseDetail(), { ruleHits: 0 });
    const m2 = overviewBadges(baseDetail({ artifacts: undefined }), { ruleHits: 3 });
    const m3 = overviewBadges(baseDetail({
      relations: [{ kind: "verified-by", a_type: "verification", a_id: "v",
        b_type: "artifact", b_id: "x", strength: "inferred", basis: "similar" }],
    }), { ruleHits: 3 });
    for (const m of [m1, m2, m3]) {
      expect(badge(m, "completeness")).not.toEqual(badge(a, "completeness"));
      for (const k of ["run-status", "recognition", "outcome"] as const) {
        expect(badge(m, k)).toEqual(badge(a, k));
      }
    }
  });
  it("verifications evidence strength mix moves completeness WITHOUT moving outcome", () => {
    const a = overviewBadges(baseDetail(), { ruleHits: 3 });
    const m = overviewBadges(baseDetail({
      verifications: [verif({ evidence: [ev({ strength: "inferred" })] })],
    }), { ruleHits: 3 });
    expect(badge(m, "completeness")).not.toEqual(badge(a, "completeness"));
    expect(badge(m, "outcome")).toEqual(badge(a, "outcome"));
  });
  it("old-server degrade: absent recognition key -> honest Not provided by source badge, never blank", () => {
    const d = baseDetail();
    delete (d as { recognition?: string }).recognition;
    const b = badge(overviewBadges(d, {}), "recognition");
    expect(b.value).toBe("Not provided by source");
    expect(b.tone).toBe("neutral");
  });
});

// --------------------------------------------- v0.0.8 R4 zone-6 verification TABLE
describe("verificationStatusCounts — the five-state count rollup (R4 zone 6)", () => {
  it("absent / empty records -> null: the table never renders five zeroes for absence (缺 != 0)", () => {
    expect(verificationStatusCounts(undefined)).toBeNull();
    expect(verificationStatusCounts(null)).toBeNull();
    expect(verificationStatusCounts([])).toBeNull();
  });
  it("counts are exact over the .status field, fixed enum order, self_reported rows ride not_observed", () => {
    const c = verificationStatusCounts([
      verif(), verif({ id: "v2", status: "not_observed", self_reported: true }),
      verif({ id: "v3", status: "failed" }), verif({ id: "v4", status: "not_applicable" }),
    ]);
    expect(c).toEqual({ passed: 1, failed: 1, partial: 0, not_observed: 1, not_applicable: 1 });
    expect(Object.keys(c!)).toEqual([...VERIFICATION_STATUS_ORDER]);
  });
});
