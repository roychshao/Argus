# Synthetic superpowers run (Task 4 adapter fixture)

A hand-authored **synthetic** superpowers-shaped session, in the same jsonl
grammar as `tests/conftest.py` (schema facts are UNVERIFIED until the
real-data checkpoint — see `fixtures/README.md`).

Layout:

- `sessions.json` — **single source of truth**: one parent + three child
  sessions as conftest-shaped dicts (id / created_at / parent_id / lines).
  Tests load this file and build a real home via `conftest.make_home`, so the
  adapter always sees `sources.get_run_detail` output, never a hand-rolled blob.
- `sessions/*.jsonl` — generated mirrors (`YYYYMMDD_<id>.jsonl`) for eyeballing
  and for `argus.probe`; regenerate with `python3 build.py`.
- `build.py` — materializes the jsonl mirrors and smoke-tests a tmp home.

Shape (clean path per controller ruling: delegate order == child creation order):

- `sp-parent` — loads `superpowers:subagent-driven-development` (bare-marker
  tool-call line, the form that survives into `ToolCall.name`) and delegates
  three children.
- `sp-child-t2` / `sp-child-t3` — plan-task goals `Task 2: …`, `Task 3: …`
  → the adapter must rewrite their stages to `kind="plan_task"`.
- `sp-child-rev` — goal contains `reviewer`/`VERDICT` plus the
  `superpowers:requesting-code-review` marker → `kind="review"`.

Nothing here is real host data; no personal transcripts, credentials, or
absolute host paths.
