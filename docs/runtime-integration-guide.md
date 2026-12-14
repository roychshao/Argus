# Argus Runtime Integration Guide (v0.0.12)

> This guide is written **in reverse**: first there is `tests/fixtures/fakeruntime/`
> (a complete, disposable "second runtime" proof artifact), then every action of
> it is turned into a rule. All statements are grounded in that fixture and its
> test suite — the two are the source of
> truth for this file; changing the fixture requires changing this file in sync.
>
> **v0.0.12 update**: `derive_run_id` is retired. Run identity is now **import-minted UUIDv7**
> (a root session's `argus import-profile` declares a new run by minting `new_event_id()`).
> `on_session_reset` records the FK link only (no event); a post-reset session is a child →
> cannot mint → its events drop (the run terminates). A new run starts only when the next
> session imports a profile. See `collector/hermes/mapper.py` + the explicit-run-lifecycle
> design docs for the full law.

## 0. Design rulings (why this shape)

- Adopts **Strategy + Registry** (design spec §1 mandates it): one explicit
  registry table of `runtime_id → RuntimeSpec`. No template method (the pipeline
  stages are already frozen by contracts/; one more layer is a burden), no
  plugin/entry-point framework (an explicit `register()` call is the whole
  mechanism — greppable, lintable).
- **Adding a runtime = adding a file, zero core changes** — this is not a
  slogan, it is a CI proof: the proof test asserts by sha256 that
  `argus/backend/storage.py` and `argus/backend/app.py` are byte-identical to
  BASE 473cc66 (`test_zero_core_diff_promise`).
- **Import-direction iron law**: under `argus/backend/`, the only file allowed
  to import `argus.runtimes.*` / `argus.adapters.*` is
  `argus/backend/runtimes_registry.py` (AST lint:
  `tests/test_import_direction.py` — it checks all three writing styles:
  relative imports, `from .. import x` attribute style, and
  `importlib.import_module('…')` literals).
  **Caveat (v0.0.4 T3 carry)**: the lint is static — **computed-string
  indirection** (e.g. `importlib.import_module("argus.runtimes." + name)`)
  slips past the AST check. Today no registrant writes this way; a runtime-level
  CI tripwire bringing this writing style into detection is scheduled for
  v0.0.5 — for now this surface is guarded by code review.
- hermes's registration goes through **exactly the same public API as
  third parties**: `argus/backend/normalizers/hermes.py` self-calls
  `runtimes_registry.register(RuntimeSpec(...))` at the end of the module. The
  reason for choosing "self-registration" over "explicit wiring inside the
  registry": wiring would make the registry import its own registrant, inverting
  the dependency direction the lint is meant to protect, and would create a
  registry↔normalizer import cycle.

## 1. The four-piece kit you provide

Use `tests/fixtures/fakeruntime/runtime.py` as the template; every item is
checked against the real artifact `argus/backend/normalizers/hermes.py`.

### ① Reader (history reader) → `spec.read`

`read(home, dataset_id)` is a generator, **yielding RawEvent-shaped dicts row
by row**:

```python
{"raw_id": f"raw://{dataset_id}/{events.new_event_id()}",  # temp id,
 #   the importer replaces it with the manifest id per ruling R1 — keeping the syntax is enough
 "received_at": <ISO-8601 str>,
 "dataset_id": dataset_id,
 "runtime": RUNTIME_ID,          # matches spec.runtime_id, enters the raw table verbatim
 "native_id": <str>,             # your source row's stable identifier
 "payload": {…},                 # source data VERBATIM, no rewriting/summarizing allowed
}
```

Discipline: payload is full text (§Full-Text — fingerprint scanning reads only
the raw twin; the canonical side's excerpt has a truncation cap, see §4 gaps);
`home` is an opaque locator (hermes reads state.db from the directory;
fakeruntime ignores it). When there is no state to read, yield zero rows and
return honestly — do not fabricate rows.

### ② Normalizer → `spec.canonicalize`

`canonicalize(raw)` returns **0..n CanonicalEvent dicts** per raw row, missing
`event_id` and `seq` (R1/R4 belong to the importer). Each event looks like:

```python
{"occurred_at": <ISO str>,
 "source": {"runtime": RUNTIME_ID, "native_id": …, "native_type": …,
            "raw_ref": raw["raw_id"]},        # raw:// syntax, iron law 3
 "trace": {"run_id": …},                      # worker_id/stage_id optional
 "kind": "message" | "tool_call" | … ,        # contracts frozen enum
 "payload": {…}}                              # additionalProperties:false per kind
```

Passing the `CanonicalEvent.from_dict` iron law is **your responsibility** (the
gate's 400 bounces it back as-is). If there is no stable carrier, **do not
emit** that kind (iron law 2: rather missing than fabricated) — fakeruntime
therefore does not emit artifact; when status evidence is missing, use
`status: "unknown"`, never default to `done`. Truncation (text 2000/args
200/…) is canonical-side discipline; the full text always jumps back via
raw_ref.

### ③ Activity map → `spec.maps_dir` + `spec.mapping_version`

Data file `maps_dir/<runtime_id>.toml` (**data, not code**):

```toml
mapping_version = "fakeruntime-v1"   # §Version: bump when the vocabulary changes

[tool]
fake_read = "READ"                   # closed vocabulary of ten: READ WRITE EXECUTE
                                     # TEST VCS SPAWN REVIEW COMMUNICATE
                                     # META UNKNOWN
```

Rules (§Mapping, already folded into the registry's generic loading):
**anything not listed is UNKNOWN**, no name-similarity guessing; category values
outside the table count as unlisted. Tool-kind determination rides the canonical
vocabulary (`tool_call`/`tool_result`, registry `TOOL_ACTIVITY_KINDS`); any
runtime that registers a map automatically gets the activity index — this is
exactly what the pre-consolidation `if runtime != "hermes"` branch used to
block.

### ④ Fingerprint slice → `spec.fingerprints`

`{adapter_id: compiled regex}`. Scanning runs `findall` over **the full text of
each event's raw twin** (§Evidence/§Full-Text); a hit → that methodology becomes
the run's methodology (multiple hits sort by id lexicographically,
deterministic). The declarative channel (declared.toml) only corroborates when
the name is **already registered** in FINGERPRINTS.

```python
fingerprints={"fakeruntime": re.compile(r"fakeruntime:[a-z]+")}
```

The adapter_id namespace is **global**: registering an id with the same name but
a different pattern than someone else's is rejected by `register()` with a
thrown ValueError (validate first, then mutate — no half-states left behind).

### Appendix: the three helper functions + warn the import gate needs

| Field | Role | When absent (None) |
|---|---|---|
| `native_type_of(payload)` | manifest key `<type>:<id>` (R1 idempotent re-import) | that runtime's historical import is rejected by `import_home` with a thrown ValueError |
| `context_from_raws(raws)` | rebuilds cross-row facts from the raw table only (RF3 replay equation) | replays with `{}` — your canonicalize must tolerate it |
| `row_order(raw)` | R4 seq tie-break, **must** be `(int, float, str)` shaped | that runtime's rows honestly sort after all registered rows |
| `warn(message)` | honest ledger of rejections/downgrades | falls through to the module logger.warning |

## 2. Registration point

```python
from argus.backend import runtimes_registry

runtimes_registry.register(runtimes_registry.RuntimeSpec(
    runtime_id="myruntime", canonicalize=…, read=…, …))
```

- built-in (hermes) = the registered file self-registers at the end of the
  module; the tail of `runtimes_registry.py` imports `.normalizers` to guarantee
  registration completes under any import order (all seven entry orders tested,
  state convergence consistent).
- third party = your package (outside the `argus/` tree, e.g. a plugin or a
  standalone pip package) imports `argus.backend.runtimes_registry` and calls
  `register()`. Registration must happen before that runtime's data **enters
  the door**; missing the window is also fine — see §3.
- No auto-discovery scan, and there never will be: one explicit line, greppable.
- **CLI reality (v0.0.4 T3 carry, correcting the T1 report's wording)**: the
  importer CLI (`python -m argus.backend.importer <home> [--dataset-id X] [--store P]`)
  **has no `--runtime` flag** — it rides `import_home`'s
  `runtime="hermes"` default — the CLI surface is hermes-only. Registering your
  runtime = **in-process**: after your package's `runtimes_registry.register()`
  one-line action lands, the program calls `import_home(store, home, runtime="your-id")` to get through the door. CLI-izing it is a v0.0.5 additive
  item; today's docs must not pretend it exists.
- **Registration lifecycle (v0.0.4 T3 carry)**: think of registration as
  completing **before app build** — hot-adding (or unregistering) a runtime
  after `create_app`/`build_app` is up and serving means every pipeline stage
  "will see you on the next table lookup", but this mid-flight state **has no
  test coverage and is not in the design** (the import gate and per-call lookup
  happen to query the registry per call, so the behavior is "unplanned but
  usually works" — don't rely on it). Symmetrically, in-flight reads after
  unregister also won't explode (§3 downgrade table).
- **map cache staleness (v0.0.4 T3 carry)**: `maps/<runtime>.toml` is **read
  once per process per runtime** (v0.0.3 semantics carried as-is into the
  registry's `_TOOL_MAP_CACHE`, design §1 cache = by design). Editing the file
  while the service runs **will not** take effect — unless `register()`
  re-registers the same runtime_id once (the replacement flow drops that
  runtime's cache entry) or the process restarts. This is a feature, not a bug:
  the map is versioned data (§Version bump mapping_version); hot re-read belongs
  to v0.0.5+.

### reader_hint consumption points (T3 ruling: N/A for now, reason filed)

`RuntimeSpec.reader_hint` currently has **no product consumption point** — T3 is
its natural candidate ("/stats or the instance surface lists the registry-registered
runtime ids"), but the StatsResponse pinned by design §3 has no runtime roster
field, and adding a field to InstanceInfo **violates this amendment's "zero
change to existing schema" constraint** (a capabilities touch needs separate
owner approval). So reader_hint keeps its "provenance/debug-string-only, never
dispatch" semantics (the registry dataclass comment means exactly this);
consumption points (e.g. a future instance surface
`registered_runtimes: [{id, reader_hint}…]`) are listed as v0.0.5 additive
candidates, to be sent to the owner together with the capabilities wording when
the time comes.

## 3. What happens under semantic absence (honest list)

| Situation | System behavior | System's **non**-behavior |
|---|---|---|
| runtime id completely unregistered, events flow through live `/ingest` | both the canonical and raw faces accept as-is (facts are within the contract vocabulary, runtime-independent); the API can query, list, and read them | does not build activity rows (no map); methodology → `unrecognized`; never 400/500 over an unknown id |
| pre-existing raw rows of an unregistered runtime | `derive_all` skips the rows and logs a warning — the fact face stays in the store as-is | does not guess a normalizer, does not produce canonical |
| unregistered runtime goes through `import_home` | **throws ValueError (loudly)** — import cannot fabricate rows for a source with no reader | does not silently spin idle |
| registered but `fingerprints={}` | events are indexed as usual; methodology stays `unrecognized` unless a declared hit names another registered id | does not do name inference |
| map file missing / bad TOML / out-of-table values | the whole table counts as empty → all UNKNOWN (§Mapping: map failure = unlisted); ingest is not interrupted | does not raise, does not retry |
| hermes is `unregister()`ed (mutation proof) | the system degrades: runs still list and read (facts are in the store), interpretation only outputs `unrecognized`; the import gate rejects hermes | does not crash, does not fabricate attribution. Evidence: `test_hermes_deregistration_degrades_honestly` |

## 4. fakeruntime's known gaps (honest template)

- No worker face: does not emit `worker_spawned`/`worker_status` → the query
  face is always a single root stage. If your runtime wants child workers,
  provide the trace fields the hermes normalizer's FK-walk way.
- No artifact / stage_marker: the source format has no stable carrier — iron
  law 2, rather missing than fabricated.
- `context_from_raws` returns `{}`: all facts are in-row, the replay equation
  holds trivially. Only runtimes with many cross-row facts (like hermes) need a
  real implementation.
- No truncation: the corpus is all short texts. Canonical-side caps are your
  duty; full-text jump-back via raw_ref is the §Full-Text guarantee, not your
  license to drop data.

## 5. Test your own runtime

Copy the skeleton from `tests/test_extensibility_fake_runtime.py`; at least
these five:

1. **Registration is reversible**: after `register()`, `spec_ids()`/`FINGERPRINTS`
   contain you; after `unregister()`, the process returns to its original state
   (registry and FINGERPRINTS are process-global — an unclean teardown pollutes
   other people's assertion sets, e.g. `test_backend_interpretation` pins the
   built-in fingerprint set).
2. **Full pipeline**: `import_home(store, home, runtime=your-id)` → accepted
   count, canonical shape and seq continuity, activity categories (including one
   unlisted UNKNOWN path), `latest_interpretation`'s methodology/evidence
   pointing at the **canonical event_id** (R-A).
3. **API surface**: `/api/v1/runs` (with `runtime=` filter), detail (tools
   pairing), `/api/v1/runs/{run_id}/events`, `/interpretation`,
   `/instance.dataset_ids`.
- canonical payload field-level shapes (to skip the 400 loop):
  `tool_call`=`ToolCallPayload{name, args_excerpt}`;
  `message`=MessagePayload{role, text…}; the other nine kinds see the field
  table in `contracts/argus-event-protocol.md` (deliberately not copied here —
  single source of truth).
4. **replay equation**: `derive_all(store, dataset_id=…)` equals the in-store
   canonical (RF3) — this forces your `context_from_raws` to truly use only the
   raw table.
5. **Downgrade**: after removing the registration, replay the §3 table's
   behavior (assert directly, don't eyeball logs).

How to run: `python -m pytest tests/test_extensibility_fake_runtime.py -q`. If
your integration needs any line of `storage.py`/`app.py` touched to go green —
stop; that means the registry interface is missing a slot you need: open an
issue to complete the spec, rather than stuffing an `if runtime_id == …` branch
into the core (the direction lint and hash proof will flag this kind of writing
red on the spot; both cases have already run mutation in CI).

## Appendix: Collector plugin surface (v0.0.5 T1, `collector/`)

Argus's own first-party push integration: a plugin installed into Hermes
(`~/.hermes/plugins/argus-collector/`, distribution runbook at T4), collecting
events via the **official observer hooks** → `collector/mapper.py` converts them
to Event Protocol → `POST /ingest` (`origin:"live"`, front door, zero contract
change); failures fall to `collector/spool.py` (local append-only JSONL, §5
sender obligations, T2 hardening).

Mapping table (single source of truth = `collector/mapper.py` module docstring;
hook field provenance
[developer-guide/observer-hooks](https://hermes-agent.nousresearch.com/docs/developer-guide/observer-hooks),
fetched and verified 2026-12-02):

| hook | produces |
|---|---|
| `on_session_start` | `run_started` (child identity is carried by `subagent_start` instead — same rule as the importer arm's `_session_events`) |
| `pre_tool_call` / `post_tool_call` | `tool_call` / `tool_result` in pairs (same `tool_call_id`, carried in metadata — the payload field-set contract is frozen); `status∈ok\|error\|blocked\|cancelled` → `ok:bool` + metadata mirror |
| `post_llm_call` | `message`×2 (user/assistant; the empty side is omitted) — the contract kind is exactly faithful, no UNKNOWN rule needed |
| `subagent_start` / `subagent_stop` | `worker_spawned` / `worker_status` (child_status rides the importer's same `status_map`, semantics consistent across arms) |
| `on_session_end` | `run_status` (status always present: completed→done, interrupted→interrupted, fail marker→failed, no evidence→**unknown**, never default done) |
| `on_session_reset` | records the FK link only (no event); a post-reset session is a child → cannot mint → its events drop (the run terminates by event starvation). A new run starts only when the next session imports a profile. |

Identity determinacy: `run_id` is **import-minted UUIDv7** (a root session's `argus import-profile` declares a new run by minting `new_event_id()`; `derive_run_id` is retired — the old "run_id = root session id" model is gone). `event_id` is minted at the source (`argus.events.new_event_id`); `raw_ref` = `raw://live/<event_id>`.

F2 ruling (ledger 12/02): `origin:"live"` and the privacy tier `tier` go into
the existing `CanonicalEvent.metadata` — openapi's that field `type: object,
additionalProperties: {}` is an **existing free field**, not a schema-frozen
surface; the batch-layer `origin` field (IngestRequest required) is unchanged.
contracts/ zero diff.

fail-open discipline: `plugin_entry.Collector.handle()` wraps every hook
callback — any collector-internal exception: zero propagation to the host (the
test injects one explosion into each of the eight hooks), events fall to the
spool (`_undelivered_hook` records them, no silent dropping), the log only names
the hook + exception class, **never carries payload content**.

### UNVERIFIED (GX10 / sandbox Hermes first run pending verification — all
converge at the `plugin_entry.py` adapter layer)

- **U1** whether `register(ctx)` passes a config surface (plugin.yaml
  `config_schema` → ctx); currently injected via env/explicit config.
- **U2** whether child sessions also trigger `on_session_start/end` and their
  ordering with `subagent_*` (mapper rule: sessions already registered as child
  produce no run events).
- **U3** the availability of `on_session_*`/`subagent_*` fields across different
  host builds (docs wording "where available" / "role/status fields").
- **U4** the `plugin_data_dir()`/`ctx.state` persistence surface — the spool
  path currently defaults to `~/.hermes/plugin-data/argus-collector/spool.jsonl`.
- **U5** whether, after `on_session_reset`, state.db links the new and old ids
  via parent FK (affects the run_id root walk and the importer arm's convergence
  point; T3 reconciliation decides).

Background threads = the officially expected offload mode (observer-hooks
§Performance); the tests take determinacy via `background=False` + explicit
`pump()`.

### T4 closeout additions (12/02): distribution, tier, reconciliation surface
and measured latency

- **Distribution install instructions**: folded into `README.md` (per-runtime
  install section + Docker section); the original `docs/collector-install.md`
  runbook was cleaned out of the repo at v0.0.11.
- **Privacy tier seam**: `collector/skeleton.py`. `CollectorConfig.tier` (env
  `ARGUS_COLLECTOR_TIER`, per-profile) = `full` (default) | `skeleton`; the
  mapper and reconciler apply **the same transformation on both arms**
  (otherwise cross-arm fact-sig would never meet). skeleton keeps only
  structural fields + a fingerprint whitelist (tool name, markers inside args
  extracted via the registry's real-time fingerprint table — future methodology
  registrations automatically survive, zero changes to this module). Honest
  chain: `metadata.tier` marking + the existing evidence text path,
  **backend/UI zero diff** (`tests/test_collector_skeleton.py` verified through
  the real gate and the real scanner).
- **Reconciliation arm's wire shape** (what consumers need to know): the
  reconcile push rides `origin="historical_import"` + dataset `reconcile`
  (existing enum + dataset syntax, zero contract change), with the event-layer
  `metadata.origin="reconcile"` carrying provenance; `metadata.tier`/`profile`
  follow the same rule on both arms.
- **delivered-ledger bounding (C2)**: `delivered_ledger.jsonl` (same directory
  as the spool) keeps everything for unfinished runs (F-R1 yield evidence),
  keeps the tail 8 lines for finished runs, and triggers an atomic rewrite at
  >5000 lines — the knob is in `collector/config.py`; the convergence truth is
  guarded by the cursor/list/hash legs, and trim never loses existing facts
  (`tests/test_collector_ledger_trim.py`).
- **live e2e latency (same-machine loop, full-speed hook flow + real uvicorn)**:
  hook→SSE visible **p50 13–28ms / p95 18–38ms** (120 events × two rounds;
  `.superpowers/sdd-v005/latency.json` + `e2e_v005.py` are rerunnable).
