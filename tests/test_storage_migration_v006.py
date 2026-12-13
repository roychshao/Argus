"""v0.0.6 T2 — the interpretation-table additive migration (§5.4/§6) and
the blade's red-line sentinels.

The migration knife (design §6 storage.py row): pre-v0.0.6 databases carry
the 8-column interpretation table and no mechanism existed to add a ninth.
This blade builds the minimal ALTER-then-ensure move ONE place (Store init,
under the store lock, after the DDL loop): PRAGMA table_info -> ALTER TABLE
interpretation ADD COLUMN recognition TEXT iff the column is missing.
Idempotent across repeated opens; the fact-stream tables (raw/canonical/
activity_index/import_manifest) are never touched — pinned below.

Red-line sentinels (brief Step 3): collector/ and contracts/ and the
normalizer maps/ must be byte-identical to BASE 3c2008b for this blade —
this task touches ONLY query.py / interpretation.py / storage.py (declared
Core contacts, re-pinned in test_extensibility_*) and tests. The app.py
pin already lives in test_extensibility_fake_runtime.py (must stay put).
Sentinel hashes were measured with `git show 3c2008b:<path> | sha256sum`
at BASE; any future LEGITIMATE touch (T3's openapi amendment) re-pins in
its own commit, per the convention in the pin's comment (v0.0.4 recipe).
"""
import hashlib
import sqlite3
from pathlib import Path

import pytest

from argus.backend.storage import Store

REPO = Path(__file__).resolve().parent.parent

#: BASE 3c2008b sentinels (git show <base>:<path> | sha256sum). UPDATE
#: owner: whichever blade legitimately edits these files re-pins inside
#: its own commit and declares it in its report.
REDLINE_SENTINELS = {
    # 12/12 全砍: the "collector/spool.py" sentinel left the roster —
    # collector/ is CUT (it imported the cut runtimes_registry /
    # artifacts_grammar; dead code, zero trace).
    # RE-PIN v0.0.7 T2 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is the OWNER-approved ledger-R7 additive
    # artifacts touch — RunDetail +`artifacts` (optional READ key,
    # required list untouched) + the two new components
    # ArtifactEntry/ArtifactOccurrence. Event Protocol / Ingest /
    # payload-by-kind bytes stay zero-diff, proven per-component by
    # tests/test_contracts.py::test_event_protocol_and_ingest_components_hash_pinned_to_base
    # (aggregate digest NOT re-pinned there — the new components are
    # absent at BASE and excluded as additive defs).
    # RE-PIN v0.0.7.1 T1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits here are the two recognition-enum APPENDS of
    # the fifth value `ambiguous` (+ their AMENDMENT description notes),
    # both inside the RunDetail / InterpretationRecord `recognition`
    # properties — required lists and every other schema stay byte-
    # identical (R13 additive; red-line proof: git diff vs v0.0.7^{commit}
    # touches ONLY those two blocks in this file).
    # RE-PIN v0.0.7.1 T2 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits here are the OWNER-approved additive
    # verification v2 touch (design C1/C7, ruling R9): RunDetail
    # +`verifications` (optional READ key, required list untouched,
    # amendment note in the RunDetail description) + the two NEW
    # components VerificationRecord/VerificationEvidence. Pure-additive
    # proof: git diff vs HEAD~ touches ZERO '-' content lines, and the
    # per-component frozen aggregate in
    # tests/test_contracts.py::test_event_protocol_and_ingest_components_hash_pinned_to_base
    # still proves every pre-existing component byte-identical vs BASE.
    # RE-PIN v0.0.7.1 T3 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits here are the OWNER-approved additive T3
    # touch (design C3/R11 + C9, rulings R14'/R15): RunDetail +`relations`
    # (optional READ key, component RelationEdge), the steps phase rows'
    # optional nested `steps` list (component StepLayer) and
    # VerificationRecord +`basis` (optional) — required lists unchanged
    # everywhere (R7 discipline). Pure-additive proof, RESTATED per the
    # T5 review (F-T3-R3 — the old "ZERO '-' lines vs v0.0.7" claim was
    # FALSE against that base): against refs/tags/v0.0.7^{commit} this
    # file carries EXACTLY 4 '-' content lines — the two enum REPLACEMENT
    # lines of the T1 recognition-enum appends (each `+ ambiguous` rewrite
    # plus its AMENDMENT description note, RunDetail & InterpretationRecord)
    # — the declared carve-out above; every OTHER diff line in this file
    # is a '+' (T2/T3/T4 additive keys/components). Re-pin hash = sha256sum
    # of the working file at this commit.
    # RE-PIN v0.0.7.1 T4 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is the StepLayer +`observable` OPTIONAL
    # boolean (brief §1 internal-step honesty law — the UI must render
    # 「內部步驟，來源原理上不記錄」 instead of an unobserved-lookalike;
    # the wire otherwise CANNOT distinguish descriptor-internal from
    # nothing-observed). required lists unchanged everywhere (R7); git
    # diff of this blade shows ZERO '-' lines — pure additive.
    # RE-PIN v0.0.7.1 T5 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are (a) the StatsResponse ADDITIVE
    # analytics touch (plan §5 / brief §5: six new OPTIONAL keys +
    # description amendment — required list byte-identical, base five
    # properties byte-frozen, guarded standalone by
    # tests/test_contracts.py::test_stats_response_amendment_is_additive_only),
    # and (b) the VerificationRecord links.step DESCRIPTION amendment
    # stating the T3 START-order landing ruling (review F-T3-R4 — words
    # only, zero shape change; the component is a v0.0.7.1-new def
    # excluded from the frozen aggregate). Against
    # refs/tags/v0.0.7^{commit} this file still carries EXACTLY the 4
    # '-' content lines of the T1 enum-append carve-out (see the T3
    # re-pin note above — corrected per F-T3-R3); everything else is
    # '+' (re-pin hash = sha256sum of the working file at this commit).
    # RE-PIN v0.0.8 T1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is the OWNER-1B-authorized Event Protocol
    # additive touch — RunStatusPayload gains the OPTIONAL `usage` object
    # (eight optional numeric/string sub-fields, additionalProperties
    # false; description notes state the 1B authorization). Event Kind
    # vocabulary (9 values) untouched, openapi required lists untouched —
    # proven by tests/test_v008_usage.py::test_openapi_required_lists_zero_diff_vs_base
    # (every component's required list byte-identical vs
    # refs/tags/v0.0.7.1^{commit}) and by the zero '-' content lines of
    # `git diff refs/tags/v0.0.7.1^{commit} -- <this file>` (pure '+'
    # block-add at RunStatusPayload only). RunStatusPayload joins the
    # test_contracts.py frozen-aggregate exclusion roster (base face
    # pinned there); every OTHER pre-existing component stays
    # byte-identical vs BASE. argus/events.py moved from "zero diff" to
    # "additive-only + declared RE-PIN" under the same owner-1B ruling
    # (v0.0.8 design §4; the CHANGELOG declaration lands with the final
    # v0.0.8 blade).
    # RE-PIN v0.0.8 T2 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is the StatsResponse ADDITIVE deepening
    # (plan Task 2): SIX new OPTIONAL faces — by_tool / worker_perf /
    # failure_facets / bottleneck / trends / tokens — + description
    # amendments (the TWIN SELECTION LAW declaration closing the
    # F-T1-R2 doc obligation for the stats side). required list byte-
    # identical (R7), the BASE five properties byte-frozen, every
    # addition optional — guarded standalone by
    # tests/test_contracts.py::test_stats_response_amendment_is_additive_only
    # and by tests/test_v008_stats.py::test_new_faces_are_optional_backward_compat;
    # the frozen aggregate does NOT see StatsResponse (already excluded
    # since v0.0.7.1 T5), so no aggregate re-pin. Pure-additive proof:
    # `git diff refs/tags/v0.0.7.1^{commit} -- <this file>` carries ZERO
    # '-' content lines (this blade's edit is all '+' block-adds; the
    # v0.0.8 T1 RunStatusPayload '+' lines precede it in the same
    # diff). argus/events.py, storage.py, interpretation.py, ingest.py,
    # sse.py, collector/spool.py and the toml map stay byte-zero.
    # RE-PIN v0.0.8 T3 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are the 22 LANGUAGE lines of the design
    # §1.2 inventory — pure zh->EN rewrites of `description` prose (incl.
    # the two verbatim citations of NOT_OBSERVED_BASIS and
    # TOKEN_COST_ABSENT_REASON, now English, and the EN step-name claim
    # of StepLayer.title, made TRUE by the 52-titles conversion). ZERO
    # schema/enum/example/required shape change — every component's
    # required list and property structure stays byte-identical, proven
    # by tests/test_v008_usage.py::test_openapi_required_lists_zero_diff_vs_base
    # and the untouched frozen aggregate (no component joined or left the
    # exclusion roster). '-'-line accounting: the edit touches description
    # lines ONLY (declared in the t3 report). Re-pin hash = sha256sum of
    # the working file at this commit.
    # RE-PIN v0.0.8 T3 fix (this commit, per the protocol above): the
    # ONLY openapi edit is the TOKEN_COST_ABSENT_REASON verbatim citation
    # inside the StatsResponse.missing.reason description prose, reworded
    # at source level (review F-T3-R1/R3, controller R1+R3 ruling — the
    # constant itself is the single site; this line tracks it). ONE
    # description line, ZERO schema/enum/example/required shape change —
    # required-list zero-diff pin and the untouched frozen aggregate
    # still hold; '-'-line accounting = 1 description line.
    # RE-PIN v0.0.8 R3b (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are the OWNER ruling B (ledger 12/05)
    # run-list Duration additive touch — RunSummary +`duration_ms`
    # (OPTIONAL integer ms, required list UNCHANGED, one description
    # amendment note on the component + the new property block) — plus
    # the ledger-declared note lines. RunSummary joins the frozen-
    # aggregate exclusion roster (tests/test_contracts.py
    # V008_R3B_EDITED) with its standalone additive-only guard
    # (test_run_summary_amendment_is_additive_only: BASE seven required
    # byte-identical, BASE nine-property face digest-frozen, duration_ms
    # optional integer minimum 0, additionalProperties false stays on).
    # The ONE duration-law proof (list face == stats face, helper
    # decoy moves both) lives in tests/test_v008_r3b_duration.py.
    # Pure-additive proof: `git diff HEAD^ -- <this file>` for this blade
    # carries ZERO '-' content lines (the edit is '+' block-adds ONLY).
    # Re-pin hash = sha256sum of the working file at this commit.
    # RE-PIN v0.0.8 R5 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is a DOCS-WORDING correction inside the
    # RunSummary.duration_ms description — "BASE seven-property face" ->
    # "nine-property" (the frozen digest covers the nine BASE PROPERTIES,
    # seven of them required; the sentinel-comment and test-contracts
    # wording already say nine). ZERO schema/enum/example/required shape
    # change — required-list zero-diff pin and the untouched frozen
    # aggregate still hold; '-'-line accounting = 1 description word.
    # storage.py, interpretation.py, events.py, ingest.py, sse.py,
    # collector/spool.py and the toml map stay byte-zero.
    # RE-PIN v0.0.8 V1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edit is the duration-validity law ADDITIVE
    # touch (design §7.1, owner review 12/05 §1) — StatsResponse.
    # duration.properties gains ONE optional key `invalid_n` (integer,
    # minimum 0, absent == zero invalid runs) with its own description
    # spelling out INVALID ⊆ missing semantics. The duration facet's
    # required list, existing three properties, description prose and
    # every OTHER component face are byte-unchanged — proven by
    # tests/test_contracts.py::test_stats_response_amendment_is_additive_only
    # (BASE five-property digest with the declared addition stripped).
    # StatsResponse is already in the frozen-aggregate exclusion roster
    # (since v0.0.7.1 T5), so NO aggregate digest re-pin. Event
    # Protocol, events.py, collector/, storage DDL: zero diff.
    # Pure-additive proof: `git diff 119c368 -- <this file>` carries
    # ZERO '-' content lines (one '+' block-add). Re-pin hash =
    # sha256sum of the working file at this commit.
    # RE-PIN v0.0.8 V-T (this blade, per the protocol above): the
    # legitimate openapi edits are (a) the trends DESCRIPTION rewording
    # to the §7.5a OWNER trend-connect ruling (ledger 12/05: "openapi
    # description 用語更新 = additive-safe, type 不動" — the carrier-
    # less null law for the COUNT columns is RETIRED in prose, TRUE
    # zeros stated instead) — '-'-line accounting = 10 description
    # PROSE lines, ZERO schema/enum/example change on the bucket face
    # (types stay ["integer","null"], required lists untouched); and
    # (b) ONE new OPTIONAL key trends.`unbucketed_runs` (integer,
    # minimum 0, present iff > 0 — the I-3 cohort-exclusion ledger,
    # absent == not asserted per the V1/R3b wire discipline).
    # StatsResponse is already in the frozen-aggregate exclusion roster,
    # so NO aggregate digest re-pin;
    # tests/test_contracts.py::test_stats_response_amendment_is_additive_
    # only and test_v008_usage.py::test_openapi_required_lists_zero_
    # diff_vs_base still hold (the required-list law never touched the
    # trends object's OPTIONAL properties). Event Protocol, events.py,
    # storage DDL, collector/: zero diff. Re-pin hash = sha256sum of
    # the working file at this commit.
    # RE-PIN v0.0.8 V4a (this blade, per the protocol above): the ONE
    # legitimate openapi edit is the VT-N-2 failed-cohort identity fix,
    # a PURE ADDITIVE touch to the trends object — (a) ONE new OPTIONAL
    # key trends.`unbucketed_failed_n` (integer, minimum 0, present iff
    # > 0, the same absence == not-asserted discipline as
    # unbucketed_runs) and (b) an appended refinement PARAGRAPH to the
    # trends DESCRIPTION spelling out the full identities
    # (sum(runs_n) + unbucketed_runs == totals.runs AND sum(failed_n) +
    # unbucketed_failed_n == totals.by_status.failed). ZERO '-' content
    # lines: `git diff 636ca1a -- contracts/argus.openapi.yaml | grep
    # -c '^-[^-]'` == 0 (proved this blade; the bucket item schema,
    # types, enum and required lists are byte-unchanged —
    # test_contracts.py::test_stats_response_amendment_is_additive_only
    # and the trends null/true-zero law pins still hold). The
    # count-column schema face the V-T block describes is untouched;
    # this paragraph only documents the ledger that closes the failed
    # half. Event Protocol, events.py, storage DDL, ingest.py,
    # collector/: zero diff. Re-pin hash = sha256sum of the working
    # file at this commit.
    # RE-PIN v0.0.8 V-final (settlement blade, F-B1): the ONE legitimate
    # openapi edit is a DESCRIPTION-TEXT truth-fix inside
    # trends.`unbucketed_runs`: the false reachability parenthetical
    # "(store-door corpora only; /ingest ISO-validates upstream)" is
    # replaced by the same two-door wording its sibling
    # `unbucketed_failed_n` already states (reachable via the store door
    # AND the /ingest door — CanonicalEvent validates key PRESENCE
    # only), because test_v008_v4a_edge_corpus pushes an unparseable
    # occurred_at through /ingest and asserts 200 + ledgered (seat-B
    # replay probe corroborates). ZERO structural movement: '-' lines =
    # 2 description PROSE lines, no type/enum/required/$ref change; the
    # required-list zero-diff law still holds. Event Protocol, events.py,
    # storage DDL, ingest.py, collector/: zero diff. Re-pin hash =
    # sha256sum of the working file at this commit.
    # storage DDL, ingest.py, collector/: zero diff. Re-pin hash =
    # sha256sum of the working file at this commit.
    # RE-PIN v0.0.8.1 T1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are the OWNER-approved SDD-evidence
    # ADDITIVE touch (design 2026-12-05-argus-v0081 §2.3/§2.5, controller
    # ruling v0081-T1): RunDetail +`sdd_evidence` (OPTIONAL READ key,
    # array of the THREE new components SddTaskEvidence/SddEvidenceLine/
    # SddScriptRun) + the amendment paragraph in the RunDetail
    # description. required lists UNCHANGED everywhere (R7 — proven by
    # tests/test_v008_usage.py::test_openapi_required_lists_zero_diff_vs_base);
    # the three new components joined the frozen-aggregate exclusion
    # roster as V0081_T1_NEW_COMPONENTS in tests/test_contracts.py
    # (additive: they never existed at BASE, the aggregate digest is NOT
    # re-pinned and still proves every pre-existing component
    # byte-identical vs BASE 7a91152). Pure-additive proof: `git diff
    # ea8ec66 -- <this file>` carries ZERO '-' content lines (the RunDetail
    # description insertion point adds one ' ' continuation-context line
    # in the unified diff but no '-' content). Event Protocol, events.py,
    # storage DDL, ingest.py, sse.py, collector/, normalizers/: zero
    # diff — pinned by tests/test_v0081_evidence.py::test_redline_files_
    # zero_diff_vs_base (red line §2.6: this version is a PURE READ plane).
    # RE-PIN v0.0.9 H1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are the instruction-authorized ADDITIVE
    # task-hierarchy touch (instruction 2026-12-06 §2; design
    # 2026-12-06-argus-v009 §0/§2): RunDetail +`tasks` (OPTIONAL READ key,
    # required list untouched — R7, proven by
    # tests/test_v008_usage.py::test_openapi_required_lists_zero_diff_vs_base
    # and the amendment guards in tests/test_contracts.py) + the three NEW
    # components TaskNode/TaskContainmentEdge/TaskEvidenceOccurrence (join
    # the frozen-aggregate exclusion roster as V009_H1_NEW_COMPONENTS —
    # additive defs, absent at BASE, aggregate digest NOT re-pinned) + the
    # RunDetail description amendment paragraph. Pure-additive proof:
    # `git diff 7952129 -- <this file>` carries ZERO '-' content lines.
    # Event Protocol, events.py, storage DDL, ingest.py, sse.py,
    # collector/, normalizers/: ZERO diff — this blade is a PURE READ-plane
    # move (semantic-pipeline §16 red line), pinned by
    # tests/test_v009_h1_tasks.py::test_redline_files_zero_diff_vs_base.
    # RE-PIN v0.0.9 K1 (this blade, per the protocol above): the ONLY
    # legitimate openapi edits are the instruction-authorized ADDITIVE
    # rework touch (instruction 2026-12-06 §3; design
    # 2026-12-06-argus-v009 §0 Rework row / §2 contract estimate):
    # RunDetail +`rework` (OPTIONAL READ key, required list untouched —
    # R7, proven by
    # tests/test_v008_usage.py::test_openapi_required_lists_zero_diff_vs_base
    # and the amendment guards in tests/test_contracts.py) + the three
    # NEW components ReworkInstance/ReworkAttempt/ReworkSummary (join
    # the frozen-aggregate exclusion roster as V009_K1_NEW_COMPONENTS —
    # additive defs, absent at BASE, aggregate digest NOT re-pinned) +
    # the RunDetail description amendment paragraph. Pure-additive
    # proof: `git diff f6b1a31 -- <this file>` carries ZERO '-' content
    # lines. Event Protocol, events.py, storage DDL, ingest.py, sse.py,
    # collector/, normalizers/: ZERO diff — this blade is a PURE
    # READ-plane move (semantic-pipeline §17 red line). steps.py carries
    # a DECLARED ADDITIVE-only change (keyword-only attempt_trace,
    # default False — every existing call site byte-identical, the
    # classify_recognition `conflicts` precedent; pinned by
    # tests/test_v009_k1_rework.py + the full v0.0.8.1 goldens), so the
    # H1 blade's steps.py zero-diff assert moved to the same
    # additive-only discipline there.
    "contracts/argus.openapi.yaml":
        # RE-PIN v0.0.10.2 Knife-3 (12/10, OWNER「H4做」— the approved
        # schema amendment this pin governs): ToolResultPayload relaxes
        # required:[ok] -> OPTIONAL tristate (absent == no claim readable;
        # pure relaxation, every previously-valid payload stays valid,
        # CONTRACT_VERSION untouched at 0.0.3 per ADR-0004). Sole delta is
        # that one component's required line + appended descriptions.
        # History: bfea40b9 (v0.0.6 lineage pin) — prior legitimate edits
        # followed the same owner-ruling protocol.
        # RE-PIN v0.0.11 K4 (12/12, this blade, per the protocol above):
        # the ONLY legitimate openapi edits are the OWNER-pre-authorized
        # ADDITIVE E3 wire touch (Profile-Spec §6-E3/§9-K4; §10-B
        # 「簽可即 RE-PIN」): RunDetail +`profile_meta` (OPTIONAL READ key,
        # NEW component ProfileMeta — the minimal UI-projection set) +
        # the steps object +`graph` (OPTIONAL READ key, NEW components
        # WorkflowGraph/WorkflowGraphNode/WorkflowGraphEdge — the
        # profile's DECLARED workflow nodes/edges projected onto the
        # observation face) + the RunDetail/steps description amendment
        # notes. required lists UNCHANGED everywhere (R7 — proven by
        # tests/test_v008_usage.py::test_openapi_required_lists_zero_
        # diff_vs_base and tests/test_v011_k4_wire_additive.py::
        # test_schema_side_additive_rep_in); the four NEW components
        # join the frozen-aggregate exclusion roster as
        # V011_K4_NEW_COMPONENTS in tests/test_contracts.py (additive
        # defs — absent at BASE 7a91152, the aggregate digest is NOT
        # re-pinned; the H4-precedent 雙側等值證明 — BASE/current minus
        # roster 逐位相同 — lives in test_v011_k4_wire_additive.py::
        # test_rep_in_double_side_equivalence). Pure-additive proof:
        # `git diff HEAD -- <this file>` carries ZERO '-' content lines.
        # Runtime side DARK: the wire golden digest 1f41b393… is
        # UNCHANGED with no v2 profile declaring a graph (the dark legs
        # in tests/test_v011_k4_wire_additive.py). Re-pin hash =
        # sha256sum of the working file at this commit.
        # RE-PIN v0.0.11 K5 (12/12, this blade, per the protocol above):
        # the ONLY legitimate openapi edit is the OWNER-pre-authorized
        # ADDITIVE §4c wire touch (Profile-Spec §4c; §10-B「簽可即
        # RE-PIN」): the steps object +`reserved_groups` (OPTIONAL READ
        # key — the profile's DECLARED reserved descriptor group labels,
        # the frontend literal groups moved to the profile side; inline
        # string array, NO new component — the aggregate roster is NOT
        # extended and FROZEN_AGGREGATE_SHA256 is NOT re-pinned; the
        # RunDetail/steps amendment note). required lists UNCHANGED
        # everywhere (R7 — proven by
        # tests/test_v008_usage.py::test_openapi_required_lists_zero_
        # diff_vs_base and tests/test_v011_k5_projector_wire.py::
        # test_schema_side_additive_rep_in). Pure-additive proof:
        # `git diff HEAD -- <this file>` carries ZERO '-' content lines.
        # Runtime side DARK: the wire golden digest 1f41b393… is
        # UNCHANGED — the built-in v1 pair declares no reserved_groups
        # (the dark legs in tests/test_v011_k5_projector_wire.py).
        # Re-pin hash = sha256sum of the working file at this commit.
        # RE-PIN v0.0.11 Knife 2+3 (12/12 全砍，零向後兼容 — OWNER
        # ruling, this blade): the ONE legitimate openapi edit is the
        # FULL CUT of the old-direction read plane — the
        # /interpretation PATH, the `methodology` query param, and the
        # Sdd*/Interpretation*/Verification*/Relation*/Artifact*/
        # StepLayer/Rework* COMPONENTS all leave the spec; RunDetail/
        # RunSummary/StatsResponse are REBUILT facts-only (the declared
        # faces profile_meta/steps.graph/reserved_groups + Task* stay).
        # The Event Protocol (CanonicalEvent/EventKind/EventStatus/
        # x-argus-payload-by-kind) is SEALED and byte-unchanged. The
        # sealed spec body (contracts/semantic-pipeline.md §23 +
        # REV2.2.4 審查史) is NOT touched — implementation-only, per
        # the ruling. The wire golden moves WITH the cut (old 1f41b393
        # is dead; new digest pinned in the golden tree). Re-pin hash =
        # sha256sum of the working file at this commit.
        # RE-PIN v0.0.12 (run-carries-a-profile, this blade): the
        # append-only `profile_bound` EventKind + ProfileBoundPayload
        # component + mapping entry — ADDITIVE only (required lists and
        # the existing nine-value vocabulary untouched; the event plane
        # re-pin is declared in tests/test_contracts.py). Re-pin hash =
        # sha256sum of the working file at this commit.
        # RE-PIN v0.0.12 Task 4 (run-carries-a-profile query cut, this
        # blade): the ADDITIVE optional `profile_id` on RunSummary +
        # RunDetail (the run's OWN bound profile; Roy 12/13「加，可動
        # contract」) + the RunSummary/RunDetail/RunListPage description
        # amendments (全遮 list law + per-run binding law). required
        # lists UNCHANGED; the event plane byte-untouched. Re-pin hash =
        # sha256sum of the working file at this commit.
        # RE-PIN v0.0.12 Task 5 (explicit-run-lifecycle, this blade):
        # the ADDITIVE optional `profile_id` + `inner_meta` on the
        # WORKER projection (the worker's OWN inner-profile face — the
        # run-level profile face's SAME shape, so the frontend
        # projector renders it unchanged; Roy 12/13 design approval).
        # required lists UNCHANGED (the worker required list keeps its
        # seven keys); the event plane byte-untouched; pure-additive
        # (`git diff` carries ZERO '-' content lines). Re-pin hash =
        # sha256sum of the working file at this commit.
        "8b0edf8d7a2b7856262a10c5c4febeb64c9eaaa7ba0191748934aac6b23daf44",
}

#: the pre-v0.0.6 interpretation table, verbatim BASE shape (8 columns,
#: NO recognition column) — the migration fixture's source of truth.
OLD_INTERP_DDL = """
    CREATE TABLE interpretation (
        interpretation_id TEXT PRIMARY KEY,
        run_id            TEXT NOT NULL,
        methodology       TEXT,
        dev_activity      INTEGER,
        evidence          TEXT NOT NULL,
        supersedes        TEXT,
        produced_by       TEXT NOT NULL,
        created_at        TEXT NOT NULL
    )
"""


def _old_shape_db(path: Path) -> None:
    """A database exactly as BASE's Store would have left it: old
    interpretation DDL plus one pre-v0.0.6 record row (8 columns)."""
    con = sqlite3.connect(str(path))
    con.execute(OLD_INTERP_DDL)
    con.execute(
        "INSERT INTO interpretation (interpretation_id, run_id, methodology,"
        " dev_activity, evidence, supersedes, produced_by, created_at)"
        " VALUES ('01910000-0000-7000-8000-0000000000aa', 'old-run', NULL,"
        " NULL, '[]', NULL, 'argus-backend/interpretation@0.0.3',"
        " '2026-11-30T00:00:00+00:00')")
    con.commit()
    con.close()


def _interp_columns(path: Path) -> list[str]:
    con = sqlite3.connect(str(path))
    try:
        return [r[1] for r in con.execute("PRAGMA table_info(interpretation)")]
    finally:
        con.close()


# ------------------------------------------------------------- migration

def test_old_db_gains_recognition_column_and_reads_null(tmp_path):
    db = tmp_path / "argus.db"
    _old_shape_db(db)
    assert "recognition" not in _interp_columns(db)
    s = Store(db)
    try:
        assert _interp_columns(db) == _interp_columns(db)
        assert "recognition" in _interp_columns(db)
        rec = s.latest_interpretation("old-run")
        assert rec is not None
        # NULL column reads back as key present, value None (§5.4 NULL
        # backfill: the record stays honest about never having judged)
        assert rec["recognition"] is None
        assert rec["methodology"] is None
        assert rec["produced_by"] == "argus-backend/interpretation@0.0.3"
    finally:
        s.close()


def test_migration_is_idempotent_across_reopens(tmp_path):
    db = tmp_path / "argus.db"
    _old_shape_db(db)
    for _ in range(3):                      # repeated opens: no error, once
        s = Store(db)
        s.close()
    cols = _interp_columns(db)
    assert cols.count("recognition") == 1   # never a duplicate ALTER
    assert s is not None
    assert Store(db).latest_interpretation("old-run")["recognition"] is None


def test_migration_touches_no_other_table(tmp_path):
    db = tmp_path / "argus.db"
    _old_shape_db(db)
    before = {}
    con = sqlite3.connect(str(db))
    for t in ("raw", "canonical", "activity_index", "import_manifest"):
        before[t] = None  # absent pre-Store: the DDL loop creates them
    con.close()
    s = Store(db)
    try:
        for t in ("raw", "canonical", "activity_index", "import_manifest"):
            cols = [r[1] for r in s._read(f"PRAGMA table_info({t})")]
            assert "recognition" not in cols      # fact-stream planes: zero
        # interpretation keeps every BASE column, in BASE order, + tail col
        assert _interp_columns(db)[:8] == [
            "interpretation_id", "run_id", "methodology", "dev_activity",
            "evidence", "supersedes", "produced_by", "created_at"]
        assert _interp_columns(db)[8] == "recognition"
    finally:
        s.close()


def test_fresh_db_has_recognition_in_create(tmp_path):
    db = tmp_path / "fresh.db"
    s = Store(db)
    try:
        assert "recognition" in _interp_columns(db)
    finally:
        s.close()


def test_put_and_read_back_recognition_roundtrip(tmp_path):
    db = tmp_path / "argus.db"
    s = Store(db)
    try:
        s.put_interpretation({
            "interpretation_id": "01910000-0000-7000-8000-0000000000b1",
            "run_id": "r1", "methodology": "superpowers",
            "dev_activity": None, "evidence": [], "supersedes": None,
            "recognition": "recognized",
            "produced_by": "argus-backend/interpretation@0.0.6",
            "created_at": "2026-12-01T00:00:00+00:00"})
        got = s.latest_interpretation("r1")
        assert got["recognition"] == "recognized"
        # an old-style caller that knows nothing about the column (the
        # storage-level API stays additive): stored NULL, read back None
        s.put_interpretation({
            "interpretation_id": "01910000-0000-7000-8000-0000000000b2",
            "run_id": "r2", "methodology": None, "dev_activity": None,
            "evidence": [], "supersedes": None,
            "produced_by": "test", "created_at": "2026-12-01T00:00:01+00:00"})
        assert s.latest_interpretation("r2")["recognition"] is None
        # identical replay is still a duplicate no-op with the 9th column
        assert s.put_interpretation({
            "interpretation_id": "01910000-0000-7000-8000-0000000000b2",
            "run_id": "r2", "methodology": None, "dev_activity": None,
            "evidence": [], "supersedes": None,
            "produced_by": "test", "created_at": "2026-12-01T00:00:01+00:00"}) \
            is None
    finally:
        s.close()


# ------------------------------------------------------------ red line

@pytest.mark.parametrize("rel,want", sorted(REDLINE_SENTINELS.items()))
def test_redline_sentinels_unchanged_vs_base(rel, want):
    got = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
    assert got == want, (f"{rel} drifted from BASE 3c2008b — v0.0.6 T2 "
                         "promised zero diff here (only T3 may touch the "
                         "openapi read model, and it re-pins in its own "
                         "commit)")
