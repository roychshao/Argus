# Argus fixtures

Probe tool: `python3 -m argus.probe <hermes_home> [--json]` — read-only survey of a
Hermes home (`state.db` via sqlite `mode=ro` URI + `sessions/*.jsonl` streamed line-by-line).

## What is in this directory

- `probe-report-synthetic.json` — output of the probe against a **synthetic** tmp home
  built by the tests (flagged `"_synthetic": true`). It demonstrates the report shape;
  it is NOT real host data and no schema fact in the parser may cite it as ground truth.
- `synthetic/superpowers_run/` — canonical superpowers-shaped session fixture for the
  Task 4 adapter (`sessions.json` is the source of truth; see its README). Synthetic only.
- `real/` — **git-ignored** drop zone for real host fixtures (see below). Does not exist yet.

## Acquiring real fixtures (deferred Step 5 checkpoint — when Roy is at a computer)

One command from the host (path assumes `/workspace/artifacts/argus` is bind-mounted):

```sh
mkdir -p /workspace/artifacts/argus/fixtures/real
cp ~/.hermes/state.db* ~/.hermes/sessions -t /workspace/artifacts/argus/fixtures/real/
```

Naming/layout expected inside `fixtures/real/` (mirrors `~/.hermes`):

- `state.db` (+ any `-wal`/`-shm` sidecars)
- `sessions/YYYYMMDD_<id>.jsonl` — one file per session transcript

**WAL sidecar caveat:** probing a WAL-mode `state.db` whose `-wal`/`-shm` sidecars
are absent may cause sqlite to **create those sidecar files** in the copy dir. The
`.db` bytes themselves are never modified, and no error is raised. The `cp ~/.hermes/state.db*`
command above (sidecars included, per the layout note) avoids this — always copy the
full `state.db*` set, never `state.db` alone.

Then re-run the probe and reconcile `argus/sources.py` `_mapping` (tagged `# UNVERIFIED`)
against the live schema, as a follow-up task:

```sh
python3 -m argus.probe fixtures/real --json > fixtures/real/probe-report.json
```

**Privacy note:** everything under `fixtures/real/` (transcripts, db copies, and the real
probe report) is git-ignored and must never be committed — real transcripts may contain
personal data. Only the synthetic report is version-controlled.

## Status

Real host data was **not reachable** in the sandbox when Task 2 shipped (no `state.db`,
no accessible `sessions/`), so the v0.0.1 demo runs on synthetic fixtures either way;
the real-data checkpoint is tracked in
`.superpowers/sdd/task-2-brief.md` Step 5 (DEFERRED).
