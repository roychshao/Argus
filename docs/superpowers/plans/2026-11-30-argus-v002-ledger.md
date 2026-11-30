# SDD ledger — plan: docs/superpowers/plans/2026-11-30-argus-v002.md

BASE at start: 5d1bdd4 (docs). Branch: master (single-branch repo, v0.0.1 precedent ruling).

## Rulings (preflight, 2026-11-30)

- R: Gate cleared — Roy 11/30 message "task4不用我確認，可以開始進行了": blade-3 dispatch gate waived in advance. Wrong if: his message meant only today's start; cost: one refactor commit to revert.
- R: Isolation — continue on master in-place (no worktree), per v0.0.1 ledger precedent; no concurrent writers. Wrong if: Roy clones elsewhere; cost: trivial branch later.
- R: Model pin N/A — delegate_task here inherits session model; noted, not pretended otherwise.
- R: Preflight conflict scan — pairs: T1/T3 share argus.openapi.yaml (T1=components+batch schemas, T3=paths; sequential, clean). T1/T2 via x-argus-payload-by-kind (names match, clean). T2/T4 via events.py types (sequential, clean). T4 self: plan listed facade names — scan found TWO missing references: `sources._iso` (plugin_api.py:168) and `sources.__file__` (test_sources.py:450 UNVERIFIED guard would go vacuous on a facade). Ruling: facade aliases both; patched plan at 5d1bdd4, briefs re-extracted. All other tasks: text self-consistent.
- R: Repo-local git author = Roy (pre-set). Children: explicit paths only, never `git add -A`; controller audits `%an` + Co-authored-by trailer per commit.

## Task log

(append per task)
- Task 1 (schema): dispatched (BASE 5d1bdd4, sa-0-f3884ec8).
- Task 1: report DONE ("complete", non-canonical) → routed DONE_WITH_CONCERNS; commit 26efeb8 verified on disk (author Roy + trailer OK, tree clean, 81 passed). Report-text correction: child's "python 3.12.13" claim wrong, sandbox is 3.13.18 (no code impact; ledger订正 per skill rule, no fix round burned).
- Task 1: review pkg built (5d1bdd4..26efeb8, 22.9KB), reviewer dispatched (sa-0-e421abed) with Q1-Q3 (event-side 15 schemas verbatim check; batch-3-schema shapes vs plan-pinned text — child self-declared inventions: IngestRequest.replay vs pinned origin, results[]-less IngestResponse, flat ErrorEnvelope; 9-kind batch example coverage).
- Task 1: review = event-side 15 schemas COMPLIANT (23/23 checks); batch side spec ❌ — F1 IngestRequest replay(bool,optional) vs pinned origin(enum,required); F2 IngestResponse counters vs pinned results[]{index,event_id,disposition,reason} + id-conflict inexpressible; F3 ErrorEnvelope flat vs pinned {error:{...}}; Q3 batch example carries no replay marking. + re-review pending.
- Task 1: minor (deferred): events minItems:1 beyond pinned text (keep); RawEvent lacks additionalProperties:false (brief unpinned, consistent).
- Task 1: fix round 1/5 dispatching fresh (child ended; resume unavailable per sandboxed-sdd).
- Task 1: fix round 1/5 (4 addressed, 0 open; commits 26efeb8..4e9bfac; re-review APPROVE, 83 passed independently confirmed; noted ErrorEnvelope currently unreferenced — Task 3 paths must $ref it).
- Task 1: complete (commits 5d1bdd4..4e9bfac, 1 fix round, review clean).
- Task 2 (物化): dispatched, BASE 4e9bfac. Report DONE (8d1740b verified: Roy+trailer, 3 files +573, tree clean, 101 passed). Concern for reviewer: to_dict() normalizes explicit trace nulls -> key-absence (pinned by test).
- Task 2: review pkg built (4e9bfac..8d1740b, 22.9KB), reviewer dispatched (sa-0-35a4c9a7).
- Task 2: review Approved (8d1740b; interface/iron-laws/uuid7/policy programmatically verified, 18 focused passed). Carries: (a) VALID-ONE-EVENT.json raw_ref violates storage-policy §1 shape (raw://dataset_id/event_id) -> Task 3 fixes example + adds policy lint; (b) from_dict weaker than schema (payload required unchecked) -> Task 5 reliability-spec gets "normalizer emits unknown, never omits" line; (c) nit: storage-policy.md L13 has 简体「这里的」-> final review cleanup.
- Task 2: complete (commits 4e9bfac..8d1740b, review clean, 0 fix rounds, 3 carried).
- Task 3 (HTTP 三面): dispatched, BASE 8d1740b.
- Task 3: Ruling (plan tension self-flagged by implementer) — kickoff table says event_id "由Integration端产生" and T1 froze it in CanonicalEvent.required; my T3 text "可缺席由ingestion补发" contradicts the frozen schema. Spec authority = kickoff: KEEP structural required; ingestion-assigned stays a documented leniency note (description-level, what the child did). Wrong if: historical importers can't mint UUIDv7 — cost: one allOf variant schema later, no data-model break.
- Task 3: review pkg slimmed (300KB->39KB, examples stat-only), reviewer dispatched (sa-0-ee810541) + steer补档路径。
- Task 3: review Approved (d8e0144, 0 fix rounds; paths roster/params/404/413/const-false verified, cited anchors sources.py:341/468 + README 132/136 verified on disk; event_id-absence ruling CONFIRMED no structural contradiction; focused 34 passed).
- Task 3: minor (deferred): (1) /ingest 400 description wording seam -> carry to Task 5 (it edits descriptions); (2) 4MB cap prose-only by design (client MUST covers it); (3) events limit default 500 = implementer choice, documented.
- Task 3: complete (commits 8d1740b..d8e0144, review clean).
- Task 4 (刀3 归位): dispatched, BASE d8e0144. Gate waived by Roy pre-emptively (ledger ruling R1).
- R: T4/T5 parallel (plan-sanctioned, paths disjoint) declined — T5 verification runs pytest against a tree T4 is mid-move on; serial is cheaper than a false-alarm fix round. Wrong if: wall-clock matters more than noise; cost: ~5 min.
- Task 4: report DONE_WITH_CONCERNS (b5ef9c2 verified: Roy+trailer, 142 passed, tests/ only test_interfaces.py added; deviation disclosed: 2 import-depth lines, inside 3-line budget). Reviewer dispatched (sa-0-cce09714) + steer 补料。
- Task 4: review Approved (b5ef9c2, 0 fix rounds; zero-change verified by direct diff vs d8e0144:argus/sources.py = exactly 3 lines; 135 baseline re-confirmed with --ignore; facade/plugin_api names all resolve).
- Task 4: minor (deferred): superpowers.py +2 cite-comment lines (cosmetic); test_interfaces.py:65 open() no context manager (ResourceWarning nit) -> final review cleanup wave.
- Task 4: complete (commits d8e0144..b5ef9c2, review clean).
- Task 5 (reliability spec): dispatched, BASE b5ef9c2. Carries: T3-minor1 (tighten /ingest 400 description wording with 'per integration-contract §1' pointer) + T2-carried (spec line: normalizer must emit status unknown, never omit, when projection needs a status).
- Task 5: dispatched, BASE b5ef9c2. Report DONE_WITH_CONCERNS (645e511 verified Roy+trailer; 142 held; flag: minting-authority normalization vs integration-contract §1 wording). Reviewer dispatched (sa-0-266b481b) w/ 3 emphases incl. adjudicating the flag.
- Task 5: review Approved (645e511; description-only claim programmatic-verified, kickoff tie-break quote char-exact, minting-authority normalization ruled LOAD-BEARING-CORRECT: integration-contract raw_ref MUST is unsatisfiable under ingestion-mints-primary). Mandatory carries to T6: fix 'historical import 主用此路' (integration-contract §1) + 'primary path for historical imports' (openapi IngestRequest desc) + §6 dataset_id clause clarifier. Minor: §7 cites an anchor integration-contract doesn't literally name (trivial). Process note: reviewer created empty /tmp/argus-t6rev to fix their shell rc cd bug — outside repo, no mutation.
- Task 5: complete (commits b5ef9c2..645e511, review clean).
- Task 6 (结帐+tag): dispatched, BASE 645e511. Ruling: implementer tags v0.0.2 at its commit; if final-review fix wave lands later, controller re-tags -f -a per sandboxed-sdd (release point moves, noted for Roy).
- Task 6: report DONE (8b03348 + tag v0.0.2 verified). Dual-seat final review dispatched (sa-0-f9102ddf): Seat A=T6 closeout, Seat B=whole-branch 5d1bdd4..8b03348 exit-criteria audit.
- FINAL REVIEW: dual-seat SHIP. Controller doc fix (README:161 §6->§2/§5, one-line, cited ruling: single-token doc citation, fixer+re-review disproportionate; logged for audit) commit 1a8c47f; tag -f -a v0.0.2 moved to 1a8c47f per pre-ruled policy. Approval PDFs committed 4c1d969.
- PLAN COMPLETE: commits 5d1bdd4..4c1d969, tag v0.0.2 at 1a8c47f, 142 green. Exit criteria pending: Roy approves Event Protocol + Ingestion API (PDFs in docs/evidence/). ROADMAP v0.0.2 flip to ✅ is post-approval, Roy action (reviewer ruling).
- RELEASE CLOSED: Roy "批" 2026-11-30; ROADMAP v0.0.2 flipped ✅ (commit after 4c1d969).
