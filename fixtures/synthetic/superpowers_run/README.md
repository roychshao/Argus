# Synthetic superpowers run (Task 4 adapter fixture — v0.0.1.1 real format)

A hand-authored synthetic session in the **verified** real persistence format
(state.db `sessions` + `messages` tables; hermes main @ git.14c58b5 probe,
2026-11-30 — see `fixtures/README.md`). The pre-reconciliation jsonl mirrors
were retired in v0.0.1.1: transcripts no longer exist as files.

Layout:

- `sessions.json` — **single source of truth**: one parent + three child
  sessions as real-format dicts (`id` / `started_at` / `parent` /
  `end_reason` / `messages` with `calls`). Tests load this file and build a
  home via `conftest.make_real_format_home`, so the adapter always sees
  `sources.get_run_detail` output, never a hand-rolled blob.
- `build.py` — smoke-tests that the same data builds a readable home
  (`python3 build.py`), or materializes a browsable home (`build.py <dest>`).

Shape:

- `sp-parent` — loads `superpowers:subagent-driven-development` via a real
  `skill_view` call (marker in the call `arguments`, the form that survives
  into `ToolCall.args`) and delegates three children in separate
  `delegate_task` calls; children link via the `parent_session_id` FK.
- `sp-child-t2` / `sp-child-t3` — plan-task goals `Task 2: …`, `Task 3: …`
  → the adapter must rewrite their stages to `kind="plan_task"`.
- `sp-child-rev` — goal contains `reviewer`/`VERDICT` plus the
  `superpowers:requesting-code-review` marker → `kind="review"`.

Nothing here is real host data; no personal transcripts, credentials, or
absolute host paths.
