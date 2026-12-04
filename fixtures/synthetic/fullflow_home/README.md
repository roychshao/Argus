# fullflow_home — v0.0.7.1 T5 fixture family (dual-arm)

One deterministic synthetic Hermes home + its collector-arm twin stream
that together pin EVERY v0.0.7.1 face end-to-end (plan Task 5 §2; DoD
1/2/3/4/6/7/9 on real door data):

| face | session(s) | shape |
|---|---|---|
| 完整 Superpowers 流程 start→Finish | `ffh-1`（+ children） | design→plan→implement→review→finish markers via `skill_view` rows; Stage→Step→Activity all evidenced |
| observable:FALSE 內部步驟腿 | `ffh-1` review/finish | receiving-code-review 1/2/4 + verification-before-completion 1/4 — rows render, NO evidence ever (writing-plans itself is stage-direct: the frozen table has no rows for it — descriptor fact, report-logged deviation) |
| TDD 正例 RED→change→GREEN | `ffh-1` implement | `pytest -q tests/test_widget.py` exit 1 (under an ok=True payload plane!) → `write_file src/widget.py` → IDENTICAL command exit 0 "6 passed" → ONE chain record, cycle red-green/confirmed, every link event_id'd |
| TDD 反例（只有 GREEN） | `ffh-green-1` | green-only cycle → 「測試通過；未觀察到 RED」 |
| 自述-only run | `ffh-claim-1` | assistant 「所有測試均已通過」 + zero test carrier → self_reported / not_observed record, nothing verified |
| 混方法論衝突 | `ffh-conflict-1` | superpowers:executing-plans + fakeflow:plan 同場 — recognized until the fakeflow adapter registers (tests/fixtures/fakemethodology seam), then the re-scan moves it to `ambiguous`; carries the corpus's standalone FAILED leg |
| 缺 child session | `ffh-nochild-1` | delegate_task call + result, child rows NEVER exist → zero confirmed attribution (「Worker 關聯未確認」) |
| 委派子會話自帶 steps | `ffh-1-w1`（implementer）, `ffh-1-w2`（reviewer） | real parent-FK rows; child runs its own executing-plans window (write/pytest/git-commit) |
| pre-v0.0.7 舊料面（亂序） | `ffh-legacy-1` | rowid order ≠ timestamp order rows, v0.0.6-era `write` + `file_path` alias, NO session end — unfinished reads running/unknown, re-import appends nothing |

* `build.py` — deterministic generator: `python3 build.py [OUT_DIR]`
  materializes `OUT_DIR/state.db` (real format, VERIFIED@hermes main
  git.14c58b5 DDL cite-duplicate, same discipline as artifact_home).
  Importable: `write_home()`, `sessions()`, `live_twin()`,
  `EXPECTED_ARTIFACTS`, `EXPECTED_VERIFICATION_ROLES`, `FAKEMARKER`.
* `live_twin.json` — the SAME transcript as 112 observer-hook calls
  (`{"hook", "kwargs"}`) for the collector arm; regenerate with
  `python3 -c "import json,importlib.util;spec=importlib.util.spec_from_file_location('b','build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);json.dump(m.live_twin(),open('live_twin.json','w'),ensure_ascii=False,indent=1)"`.
* No `state.db` is committed — tests generate it fresh in a tmp dir.

Dual-arm equality (tests/test_v0071_fullflow_fixture.py): importer
(state.db) vs collector (hooks → the door) must land EQUAL artifact
multisets (path × kind × worker) AND equal verification multisets
(run × check × status × tdd.cycle) — the v0.0.7 T4 precedent widened
to the evidence plane. The conflict arm's `ambiguous` half is proven by
registering the fakeflow adapter around a re-scan (public extension
seam, zero Core diff).
