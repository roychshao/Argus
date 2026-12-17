# Client-Emitted Progress Markers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a client agent advance the Argus workflow progress bar by emitting `argus mark-phase <check-id>` convention commands at phase boundaries; the collector turns each into a `stage_marker` so `done_when` nodes light up.

**Architecture:** The collector (Hermes native plugin, runs in the gateway process) already observes every `post_tool_call`. We add one recognition branch: when a tool-call's args contain the convention token `mark-phase` followed by a check id and the call ended `ok`, emit `stage_marker{stage_kind:"gate", stage_name:<check-id>}` — byte-identical in shape to Task 3's check marker, so the `done_when` evaluator and DAG projector need zero changes. The `mark-phase` command need not exist as a real binary; the collector matches the command string.

**Tech Stack:** Python 3.13 (stdlib `re`, `json`), Hermes native plugin (collector), TOML skills.

**Spec:** `docs/superpowers/specs/2026-12-15-progress-markers-design.md`

## Global Constraints

- Iron law (amended by Roy 2026-12-15): client writes profile + emits convention marker; client must NOT emit other execution events.
- Node-agnostic: no hardcoded phase/check names in collector code.
- Collector STANDALONE: `collector/` must not `import argus`.
- Frozen wire: reuse `stage_marker` kind, `stage_kind:"gate"`, `stage_name:<check id>`; no new kind, no openapi change.
- Only code change is in `collector/hermes/mapper.py`; skills are TOML/markdown only.
-繁中零簡體 for any user-facing doc text.

## Review Focus

- A `mark-phase` command that is ordinary prose (e.g. a file mentioning "mark-phase") must NOT light a node — the recognition needs word-boundary + the `mark-phase` literal, mirroring Task 3's `_args_hit`. Pin: test that a non-command prose mention does not emit.
- A `mark-phase` with a non-`ok` status (error/blocked) must NOT emit — only `status=="ok"` counts. Pin: test non-ok status emits nothing.
- An unbound run (no `run_id`) must NOT emit a marker — same drop path as Task 3. Pin: test unbound run emits nothing.
- A check id that is not in the bound profile's checks: collector stays dumb, emits anyway, backend drops unknowns (per design). Pin: test unknown check-id still emits the marker (collector does not validate).

---

### Task 1: Collector recognizes `mark-phase <check-id>`

**Files:**
- Modify: `collector/hermes/mapper.py` (add regex + recognition branch in `_post_tool_call`)
- Test: `tests/test_collector_check_match.py` (extend the existing Task-3 test file)

**Interfaces:**
- Consumes: `self._run_checks` (tuple of `{"id": str, "match": (str,...)}`), `self._event(kind, hook, sid, kw, payload=...)`, `_json_args(args)`, `run_id_for(sid)`.
- Produces: a new module-level regex `_MARK_PHASE_RE` and, inside `_post_tool_call`, an additional `stage_marker` emission path. No new public API.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_collector_check_match.py`)

Add four tests mirroring the existing Task-3 marker tests:
```python
def test_mark_phase_ok_emits_gate_marker(...):
    # tool-call args command "argus mark-phase suite-green", status "ok"
    # -> exactly one stage_marker {stage_kind:"gate", stage_name:"suite-green"}

def test_mark_phase_prose_does_not_emit(...):
    # args mention "mark-phase" as ordinary prose (not the command form)
    # -> no stage_marker

def test_mark_phase_non_ok_status_emits_nothing(...):
    # command "argus mark-phase suite-green", status "error"
    # -> no stage_marker

def test_mark_phase_unbound_run_emits_nothing(...):
    # command "argus mark-phase suite-green" but run_id_for(sid) is None
    # -> no stage_marker
```
Use the same fixture/helper the existing Task-3 marker tests use (bind a run with a profile whose checks include `suite-green`).

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /workspace/artifacts/argus && uv run --extra dev pytest tests/test_collector_check_match.py -v -k mark_phase`
Expected: the four new tests FAIL (recognition not implemented yet); existing Task-3 tests still pass.

- [ ] **Step 3: Add the regex + recognition branch in `mapper.py`**

Add near `_IMPORT_PROFILE_RE` (line ~61):
```python
_MARK_PHASE_RE = re.compile(r"\bmark-phase\s+([a-z][a-z0-9-]{0,63})\b")
```
In `_post_tool_call`, after the existing Task-3 `match` loop (before `return out`), add: when `run_id is not None` and `status=="ok"`, search `_MARK_PHASE_RE` against the args string; on a hit, emit
```python
self._event("stage_marker", "post_tool_call", sid, kw,
             payload={"stage_kind": "gate", "stage_name": m.group(1)})
```
appended to `out` (drop via `_event` returning None for unbound runs, same as Task 3). Collector does NOT validate the check id against `_run_checks` (stays dumb; backend drops unknowns).

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /workspace/artifacts/argus && uv run --extra dev pytest tests/test_collector_check_match.py -v`
Expected: all pass (4 new + existing Task-3).

- [ ] **Step 5: Commit**

```bash
git add collector/hermes/mapper.py tests/test_collector_check_match.py
git commit -m "feat(collector): recognize argus mark-phase <check-id> convention command

Client emits a convention tool-call at each phase boundary; the collector
turns an ok-status mark-phase command into a stage_marker{gate, <check-id>},
reusing Task 3's marker shape so done_when needs no change. Roy-ruled
exception to the client-writes-profile-only law (B + X, 2026-12-15)."
```

---

### Task 2: Split the skill into two single-responsibility skills

**Files:**
- Create: `skills/argus-progress-mark/SKILL.md`
- Modify: `skills/argus-profile-forge/SKILL.md` (remove the "A check only fires with its anchor" section; add a one-line pointer to the new skill)

**Interfaces:**
- Consumes: nothing (markdown only).
- Produces: two skills — `argus-profile-forge` (write a Profile, once per run) and `argus-progress-mark` (advance the progress bar, once per phase).

- [ ] **Step 1: Create `skills/argus-progress-mark/SKILL.md`**

Frontmatter `name: argus-progress-mark`, description about advancing the progress bar at phase boundaries. Body teaches:
- At each phase boundary, run `argus mark-phase <check-id>` for each check that node's `done_when` rests on.
- The `<check-id>` is a check id the profile already references as `check:<check-id>`.
- Positive/negative examples of a good check-id choice (real runner strings, not generic prose).
- The rule: a node whose `done_when` leans on a check you never mark stays dark.
- Migrate the existing "A check only fires with its anchor" content here (it is about anchoring/marking).

- [ ] **Step 2: Edit `skills/argus-profile-forge/SKILL.md`**

Remove the "## A check only fires with its anchor" section (lines ~112-128). Add a one-line pointer under the intro: progress-marking (emitting `argus mark-phase`) is covered by the `argus-progress-mark` skill.

- [ ] **Step 3: Commit**

```bash
git add skills/
git commit -m "docs(skill): split profile-forge from progress-mark (two-skill, by frequency)

argus-profile-forge: how to write a Profile (once per run).
argus-progress-mark: how to advance the progress bar via mark-phase (once
per phase). Roy ruling 2026-12-15 (1582381614678151200)."
```

---

## Rollout (manual, after both tasks — per Roy 1582366886484639755)

NOT part of the code plan; do these in order and then STOP:
1. Clear the Argus runs DB (`/root/argus-live-clean/argus.db`).
2. Update the sandbox hermes's collector plugin to the new `mapper.py`.
3. Install both skills into the client HERMES_HOME (`/root/argus-demo-home/skills/`).
4. **Stop and wait** for Roy to say "start observation" before sending the prompt to the sandbox hermes.
