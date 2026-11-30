# SDD ledger — plan: docs/superpowers/plans/2026-11-30-argus-v001.md

BASE at start: b7760d1 (docs). Branch: main (new-project ruling below).

## Rulings (pre-flight)

- R: Isolation — brand-new repo, no concurrent work → execute on main, skip using-git-worktrees (per sandboxed-sdd skill). Wrong if: someone else starts in this repo; cost = trivial branch later.
- R: Model pin N/A — delegate_task here inherits session model; noted, not pretended otherwise.
- R: Preflight conflict — Task 2 Step 5 deferred real-data (Roy phone-only) vs Task 3 "Consumes: fixtures/probe-report.json". Resolution: Task 3 builds against its OWN synthetic fixtures; all schema facts isolated in `sources.py::_mapping` tagged `# UNVERIFIED`; reconciliation = v0.0.1.1 follow-up. Cost if wrong: parser rewrite against real schema, contained in one module.
- R: Repo-local git config = Roy (set at init). Children commit with explicit Co-authored-by trailer; controller audits `%an` per sandboxed-sdd rule. Children must `git add` explicit paths only, never `-A`.

## Task log

- Task 1 (trace model): dispatched, BASE b7760d1.
- Task 1: report DONE_WITH_CONCERNS (050f0fd). Concerns adjudicated: (1) empty-stages vacuous 'done' = ACCEPTED literal spec; Task 3 must set real completion when reconciling schema. (2) optional-field defaults = reviewer to check vs brief. (3) .gitignore/__pycache__ hygiene -> folded into Task 2 deliverable.
- Task 1: review package built (b7760d1..050f0fd), reviewer dispatched.
- Task 1: complete (commits b7760d1..050f0fd, review clean; 4 Minor parked to final review: defaults broader than needed, to_dict shape coverage, tautological json.loads assert).
- Task 2 (probe+hygiene): dispatched, BASE 050f0fd.
- Task 2: report COMPLETE (non-canonical status; treated as DONE_WITH_CONCERNS, concerns are deferred-checkpoint observations). Commits caa1a35+87f471b verified on disk. Review pkg 050f0fd..87f471b built (pdf excluded from diff).
- Task 2: minor (deferred): jsonl parse failures silent (probe.py:119-122); no corrupt-db regression test; seen_keys dead-ish logic (probe.py:107); report wording 'Modified .gitignore'. Reviewer: Approved, 1 Important -> fix round 1.
- Task 2: fix round 1/5 (1 addressed, 0 open — WAL doc-note; commits 87f471b..3f10a39, re-review clean; 2 cosmetic out-of-scope noted).
- Task 2: complete (commits 050f0fd..3f10a39, review clean after fix round 1).
- Task 3 (sources): dispatched, BASE 3f10a39.
- Task 3: report COMPLETE (treated DONE_WITH_CONCERNS). Commit 76aa49e verified. Ruling on brief-vs-ruling conflict: list_runs emits ONE main-agent Stage(kind='other') per row instead of stages=[] — required so summary_row carries honest completion (my no-vacuous-done ruling wins over brief literal; Task 4 must scope stage rewrites by worker.session_id != run.session_id; Task 5 must use family_home fixture).
- Task 3: review pkg 3f10a39..76aa49e built, reviewer dispatched.
- Task 3: review Approved. Important #1 = report wording error (cascade is fail-text-first then structured, sources.py:315-321, NOT structured-first as report concern#3 claimed). Ruling: code stands (fail-safe ordering deliberate, docstring-accurate); handoff text corrected here; report left as child's record. Ledger is authority for Task 4/5.
- Task 3: minor (deferred): pool double-link (sources.py:358-363) & creation-vs-transcript order mismatch -> carry note into Task 5 dispatch; OSError unguarded in _run_row (342-345) -> Task 5 must catch per Review-Focus; literal 'ok' outside _mapping (242); assert-under-O; WAL caveat restatement.
- Task 3: complete (commits 3f10a39..76aa49e, review clean, 1 parked-with-ruling).
- Task 4 (superpowers adapter): dispatched, BASE 76aa49e.
- Task 4: report DONE (59bdf6b verified; 28 passed). Concern #1 = plan-vs-model tension (ToolCall carries no args, brief's detection marker may be unreachable) -> reviewer verdict first, then controller ruling.
- Task 4: review pkg 76aa49e..59bdf6b built, reviewer dispatched.
- Task 4: review Approved (commit 59bdf6b; circularity check passed via counterfactual probes). Parked w/ ruling: Important detection-scan breadth (title/model/summary) -> reconcile at real-data checkpoint. Minor (deferred): _goal_text title-fallback undocumented; brief prose 2-children vs fixture 3.
- Task 4: complete (commits 76aa49e..59bdf6b, review clean, 1 parked).
- Task 5 (dashboard backend): dispatched, BASE 59bdf6b.
- Task 5: report COMPLETE (173f6f6; 38 passed). Notes carried: repo branch is master (ruling said main — cosmetic, one-branch repo). Concerns for reviewer: private sources._query_sessions reuse; cap-100 duplication; stale-cache window.
- Task 5: review pkg 59bdf6b..173f6f6 built, reviewer dispatched.
- Task 5: review Approved. Important #1 (salvage couples to private _query_sessions shape + top-level rule; ValueError escape route breaches never-500) -> fix round 1/5 (minimal shape: broaden salvage catch to Exception, cap via sources._mapping['max_list_runs'], keep single-source note for checkpoint). Minor deferred: purity subprocess test (#2), empty-string env semantics (#3), child-detail cache bypass (#4), nested-dir stamp (#5).
- Task 5: fix round 1 dispatched, FIX_BASE 173f6f6.
- Task 5: fix round 1/5 (1 addressed pending re-review, 0 open; commit 57e66e3; RED=ValueError escape proven).
- Task 5: fix round 1 clean (57e66e3, re-review all-addressed). Complete (commits 59bdf6b..57e66e3, 1 fix round).
- Task 5: fix round 1/5 (1 addressed, 0 open; re-review clean; commits 173f6f6..HEAD-fix).
- Task 5: complete (review clean after 1 fix round).
- Task 6 (frontend tab): dispatched, BASE 57e66e3.
- Task 6: report COMPLETE (84752d5; 42 passed; 3 screenshots in docs/evidence/). review pkg slimmed: vendored UMD bundles + pngs excluded, stat-only, reviewer dispatched.
- Task 6: controller vision gate on task6-drawer-420.png — structural defects (fold into fix handling after reviewer verdict): 1) drawer is inline push, no scrim/overlay -> row jump on mobile; 2) close x tiny (<40px) violates touch-target constraint; 3) stage titles truncate too hard w/o tooltip affordance; 4) right padding inconsistent (badges edge-touch); 5) duplicate title (picker text + h1) wastes vertical space. NOT counted (harness/theme artifacts or synthetic truth): low-contrast grays on white (real dashboard is dark theme var), '324d ago' (correct for 2026-01 fixture), bottom whitespace.
- Task 6: complete (commits 57e66e3..84752d5, review A-clean; minors 1,2,4,6 + controller visual list routed into Task 7 polish addendum: drawer-param once-only, unknown-run header mismatch, SDK-absent REAL test, dev_serve hang timeout, row-name ellipsis+title attr, close-x affordance, duplicate title trim, padding align; inline-accordion KEPT by ruling - mobile-friendlier than overlay).
- Task 7 (packaging+polish): dispatched, BASE 84752d5.
- Task 7: complete (commits a83092b, 94a9878; suite re-run by controller: 43 passed; git describe=v0.0.1; tree clean).
- Final: controller vision gate 2 on mvp.png — polish verified EXCEPT run-picker native select overflows right edge at 420px, no ellipsis (carry into final fix wave).
- Final: whole-branch pkg built b7760d1..94a9878, reviewer dispatched.
- Final fix wave: d41b937+aeb37ab, 50 passed, controller re-ran? pending. Scoped re-review dispatched (FIX_BASE 3f974ca).
