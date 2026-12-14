# artifact_home — v0.0.7 T4 fixture family (dual-arm)

One synthetic Hermes home + its collector-arm twin stream that together
pin EVERY artifact clause of the v0.0.7 grammar on real data (plan
Task 4 Step 1, Review Focus 2/3/4/5):

| clause | shape in this fixture |
|---|---|
| write success | `write_file notes/alpha.md` → artifact, paired ok=True |
| write failure | `write_file notes/beta.md` result `{"success": false}` → artifact, ok=False |
| no result row | `write_file notes/gamma.md` (no `post_tool_call` twin) → artifact, ok=null "not observed" |
| patch rework, same path | `patch notes/alpha.md` twice (ok=True then failure) → occurrence series entries #2/#3 |
| redirect negative | `execute_code "echo generated > /tmp/artifact_home_redirect_bait.txt"` → ZERO artifacts (no inference, no guessing) |
| read negative | `read_file notes/alpha.md` → ZERO artifacts (table miss) |
| >200-char excerpt, path in tail, TWO calls ONE row | one assistant row, two `write_file` calls with 316/317-char args (ledger F-T2-R1) → lane-2 ordinal pairing; differing result verdicts make a swap red |
| delegated worker | child session `art-home-1-c1` (parent FK) spawns `reports/delegated_summary.md` |
| stage attribution | `skill_view` marker rows (writing-plans / executing-plans) in root + child — recognition + steps spans ride them |

* `build.py` — deterministic generator: `python3 build.py [OUT_DIR]`
  materializes `OUT_DIR/state.db` (real format, VERIFIED@hermes main
  git.14c58b5 DDL cite-duplicated like `argus/demo.py`). Also importable:
  `write_home()`, `sessions()`, `live_twin()`, `EXPECTED_ARTIFACTS`.
* `live_twin.json` — the SAME transcript as 36 observer-hook calls
  (`{"hook", "kwargs"}`) for the collector arm; regenerate with
  `python3 -c "import json,build;json.dump(build.live_twin(),open('live_twin.json','w'),ensure_ascii=False,indent=1)"`.
* No `state.db` is committed — tests generate it fresh in a tmp dir
  (the importer arm re-reads a real file, honest provenance).

Authoring note (ledger F-T1-R4): the `file_path` alias exists in the
grammar ONLY for the generic `write`/`edit` tools — for `write_file`/
`patch` rows the key MUST be `path` (`argus/artifacts_grammar.ARTIFACT_TOOLS`).
Everything here uses `path` on purpose.

Consumer test: `tests/test_v007_artifact_fixture.py` (dual-arm multiset
equality + wire-shape pins). E2E consumer: `.superpowers/sdd-v007/e2e_v007.py`.
