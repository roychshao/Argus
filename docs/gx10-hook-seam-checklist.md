# GX10 collector hook-seam verification checklist (v0.0.10.3, night of 2026-12-11)

> Purpose: close out the **U0–U4** unverified seams in the `collector/plugin_entry.py` docstring in one pass.
> For each item, fill the "actual behavior" column; any row differing from expectation → change only plugin_entry.py (adapter law),
> other modules untouched. When done, paste the results to me, or leave a copy of this file in docs/evidence/ before committing.

## 0. Prerequisites (5 minutes)
```sh
cd ~/homelab && git -C services/hermes-agent pull || true   # pull the latest Argus HEAD
mkdir -p ~/.hermes/plugins/argus-collector
cp -r <argus>/collector/* ~/.hermes/plugins/argus-collector/
# start the backend first (another terminal; point ARGUS_DB at the demo store to avoid polluting production data)
cd <argus> && ARGUS_DB=/tmp/gx10-hook.db python -m uvicorn argus.backend.app:build_app --factory --port 8230
# plugin config (env leg)
export ARGUS_COLLECTOR_BASE_URL=http://127.0.0.1:8230
```
Note: the backend runs on **GX10 local** (same-machine deployment, F1 ruling; localhost is enough).

## Verification table

| # | Seam | Action | Expected (if different = record actual) | Actual |
|---|---|---|---|---|
| **U0** | register symbol location | start Hermes, watch the log | the plugin loads without ImportError; register is exposed by the package `__init__` (fixed this time) | |
| **U1** | register parameter shape | if the log shows `register() got unexpected kwarg` or config-injection traces | `register(ctx)` works with a single parameter; record whether config_schema is handed over by the host via env/config | |
| **U2** | child session hook order | run a task that spawns a subagent (any leeetcode/argus blade) | watch the run count: if the child's on_session_* also fires, the mapper rule "a session already registered as child emits no run events" must suppress the duplicate run | |
| **U3** | field availability | run a general task + one tool failure | on_session_end's completed/reason; subagent_stop's status; post_tool_call's status ∈ ok/error (H4 three states: other values → field absent, don't guess) | |
| **U4** | spool landing point | cut the backend (kill) → run a task → restart the backend | events land in the spool first (`~/.hermes/plugin-data/argus-collector/` or the config-specified path); after the backend returns, the resend succeeds with **no duplicate counting** (idempotency: event_id) | |

## Quick read (30 seconds per item)
```sh
curl -s http://127.0.0.1:8230/api/v1/runs | python3 -m json.tool | grep -c run_id   # run count
curl -s "http://127.0.0.1:8230/api/v1/runs/<latest-session_id>/events?limit=5" | head  # did the events arrive
ls ~/.hermes/plugin-data/argus-collector/ 2>/dev/null                                # spool location proof
grep -ri "argus-collector" ~/.hermes/logs/ | tail -5                               # load/fail-open traces
```

## Closeout
- All match → one commit changing the UNVERIFIED block in the plugin_entry docstring to
  VERIFIED (cite this table + date), clearing the U debt; the catalog entry (step 3) only then makes sense.
- Deviations → don't change mapper/spool/config — absorb every deviation in the plugin_entry adapter layer,
  record it in this table's "Actual" column for me to operate on.
- After verification, shut down the backend and clear /tmp/gx10-hook.db.

> Known boundary: tonight we verify the **push path**; the backfill path (`python3 -m argus.backend.importer ~/.hermes`)
> has been run on real machines many times and is not in this table.
