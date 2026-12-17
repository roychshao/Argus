# Argus Profile Specification v1 — Design Document (DESIGN ONLY)

**Knife type**: docs-only design knife (zero code diff; this file is the sole design deliverable)
**Baseline**: tip `eaca53a` (v0.0.10.3 knife-2). golden wire `ok: 44 responses`,
`GOLDEN-SHA256 1f41b393728fe6c6…` (current state — the skill's old text records 040c9591 which belongs to the v0.0.10.1
era constant; this knife faithfully records the already-legitimate inter-knife drift); symmetry 14P; full **1257P+1S**.
Raw output = `docs/evidence/v0104-profilespec/golden-run/`.
**Ruling set** (per owner's anti-bias method, enumerate first then select): SUFFICIENT / SUFFICIENT-WITH-EXTENSION(n) / UNSUITABLE-ALTERNATIVE-PROPOSED
**This case's ruling**: **SUFFICIENT-WITH-EXTENSION(4)** — the existing Profile six-block system can already carry
the vast majority of the brief's ten items; four extensions are needed and sufficient (§6 E1–E4), no new architecture is needed.

---

## 0. In One Sentence

**The client-side model is responsible for Understand, Name & Author; Argus is responsible for Validate, Match, Observe, Verify.**
The interface is a single **closed-schema TOML file** — and the object shape of this file already exists at
`argus/profiles/__init__.py:119-194` and is already linted. The main tone of this design is
**EXTERNALIZE (externalizing an already-designed internal structure), not INVENT**.

## 1. Ten Items ↔ Existing Blocks: keep / extend / add Comparison

| brief item | Existing carriage (file:line) | Disposition |
|---|---|---|
| 1 Identity (name/description/purpose/applicable scenarios) | `MetaBlock.display_name/labels` (:126-127); name semantics in §3 open-string methodology + §21.1 "names live in runtime map" | **extend meta v2**: +`description, purpose, applicability[]` (pure statement fields, never enter the matcher — §20 runtime-neutrality law :708-729) |
| 2 Structure (phases/order/dependencies/branches/loops/rollback) | `WorkflowBlock.phases/phase_order` (:157-159) + observation face `order_notes` (steps.py:115) = **linear order only** | **extend workflow v2**: `nodes[]` (with `requiredness` field — from REV2.1 optionality lives in the node, the `requirements` slot is deprecated) + typed `edges[]` (§3) — this design's largest new slot |
| 3 Steps (purpose/behavior/input/output/completion conditions) | **Declaration face**: `WorkflowBlock.skill_steps` (v1 in-code, dict step_id→descriptor); **observation face**: StepLayer (openapi :2261-2310) | **REV2.2 carriage ruling**: Step's formal declaration carriage = **`workflow.nodes[kind=task]`** (+`purpose?` prose≤300 D-plane, +`done_when[]` references `artifact:*`/`check:*` — no free-text conditions). Input/output **get no fields**: input = incoming edges and upstream artifacts, output = the node's `workflow.artifacts[].node` reverse key — setting up separate fields would be a second source of truth. `skill_steps` is demoted to a **v1 legacy slot** (forbidden in v2 files, §6.1 parenthetical note); the observation face StepLayer is **not one word changed** (it is a projection of the run, not a declaration). §1/§6.1 roster/§8 example/UI projection four places henceforth share the same step concept |
| 4 Artifacts (files/content/purpose/necessity) | Observation face `grammar.contract_paths` (path is recognition, §15 :341 "unlisted path = not recognized"); expectation face **no slot** | **add workflow.artifacts slot**: row = {id, node?, path→grammar.path id, purpose?, requiredness} — **references the grammar path row id, does not duplicate the pattern** (X1 anti-duplication pin; REV1-R2 unified form) |
| 5 Verification (verification method/pass conditions/evidence) | `grammar.checks` (with `requires_zero_failure`, :150) + read face `verifications` | **extend checks row**: +`id`, +`node?` (anchor to node); **the expectation face no longer sets up a separate verification slot** (REV1-R2: v0's workflow.verification and grammar.checks are the same thing with two names, disambiguated and consolidated to the grammar side) |
| 6 Quality Criteria | No first-class slot; closest = checks + claims rows | **add (deliberately minimal)**: `quality[]` row = {statement (statement), enforced_by?→check/claim row id}; **those without enforced_by the UI must faithfully mark `unspecified`** — quality criteria are not allowed to pretend to have mechanical checks |
| 7 Roles & Tools | Observation face worker lanes (run stages); declaration face **no slot** | **add workflow.roles**: {role, responsibility?, tools[]} — the basis for the UI swimlane `lane_by: role`; the worker↔role correspondence is **observation**, never reverse-inferred |
| 8 Exceptions (failure/retry/alternative paths) | Observation face rework three-signal channels (§17); declaration face **no slot** | **carried by edges types** (retry/rollback/branch edges are alternative paths; `max_attempts?` is statement only, produces no judgment) — **no new block is created** |
| 9 Completion (overall completion conditions) | `run_status.end_reason` (observation); declaration face **no slot** | **add workflow.completion**: {requires: ("check:|artifact:")id[], note?}; the observation-side completion judgment law is unchanged (§10 ladder, iron law 1) |
| 10 Provenance (source/model/version/approval) | `ConformanceBlock.provenance` (str, :173) | **extend meta v2**: `provenance{generated_by?, model?, approved_by[]?, authored_from_run?}` — approval records are **structure**, no longer a string of prose |

The block set **is kept at six** (owner 11/28 ruling 3 "blocks modular, optional, independently versioned" as-is).

## 2. File Format Evaluation and Finalization

| Candidate | Verdict |
|---|---|
| **TOML (stdlib tomllib)** | ✅ **Finalized**. Same format and same-family syntax as `declared.toml` (§5, the current sole data-file channel, complete precedent: file missing = empty set, no error); tomllib is stdlib — backend (non-profiles leaf) import does not break the stdlib-only pin (the AST cap in `test_v0081_evidence.py:659-665` only covers `argus/profiles/__init__.py`, the leaf itself is **not touched**) |
| JSON Schema as a runtime validator | ❌ Violates §19:604-606 "zero runtime schema validator". But **JSON Schema is kept as the generator contract face** (REV1-R5 finalized its origin: see below) |

**Single same-source contract (REV2-R5 revision — REV1's claim was falsified by code, retracted without covering shorts)**:
REV1 wrote "sole source = `_ROW_SLOTS` (existing)"; actual inspection (this knife, VERIFIED):
`_ROW_SLOTS` (`argus/profiles/__init__.py:85-102`) **only covers the ROW slots of the identity/
grammar/conformance three blocks**; the field
requiredness of the meta/workflow/gating three blocks is
scattered inside `validate()` code (:277-325 per-field if), types are in dataclass
default values, enums have separate sources (`STABILITIES`/`OBSERVATION_GATES` constants, :74-80 region),
regex markers are in a **second table** `_REGEX_SLOTS` (:105-114). Generating a schema directly from the current state
would inevitably carry a second handwritten definition — violating this contract's own spirit.
- **Revision**: E2 establishes **a new explicit registration table `FIELD_DOMAINS`** (block→slot/key→
  {type, requiredness, enum?/values?, format?, bounds?, plane=semantics|
  display}), covering all six blocks (including dataclass scalar fields); `_ROW_SLOTS`/
  `_REGEX_SLOTS` are **derived** from it (K2 refactor, lint behavior verbatim unchanged + equivalence pin);
  the schema generator and equivalence pins both only read `FIELD_DOMAINS` — the same-source claim is henceforth **true**,
  because it is a table and not a sentence.
- `scripts/gen_profile_schema.py` (K2 asset, docs/script non-red-line) **only reads
  FIELD_DOMAINS** to machine-generate `docs/schema/profile-spec-v1.json` (JSON Schema
  draft 2020-12; the TOML↔JSON mapping table is written at the schema top as `x-toml-mapping`:
  array of tables→rows, absent→unspecified). **REV2.2: every downstream of the generation chain
  (lint, schema, prompt) has FIELD_DOMAINS itself as its sole input** —
  `_ROW_SLOTS`/`_REGEX_SLOTS` are its derived views (from K2 grown from the table, no longer the source);
  any old statement of "schema generated from _ROW_SLOTS + annotations" is voided from this section onward.
- The forge's prompt is generated from that schema document (humans do not hand-copy); TOML validation = existing
  validate() (unchanged).
- **Equivalence pins (three legs, REV2.2 finalized)**: (a) derived `_ROW_SLOTS`/`_REGEX_SLOTS` ==
  current handwritten tables (verbatim equal before and after the K2 refactor); (b) the generated schema's required/enum/format
  full set == FIELD_DOMAINS item-by-item projection; (c) the generated prompt's value-domain strings == the schema's same field.
  Any leg drifting is red. The schema is a docs asset: **zero wire, zero openapi, zero RE-PIN**.
| Self-invented DSL | ❌ A second syntax = a second source of truth (§19:591-592 forbidden second store's same-type sin). |
| YAML | ❌ Requires PyYAML into the backend runtime path, and syntax discrimination (tab/anchor) is unsafe — abandoned |

**unspecified discipline** (REV2.2.2 refinement): on the declaration face, "not stated" has **only one legal way to write — the key is absent**. REV2.2.3 deletes the old "explicit
`stated = "unspecified"`" second form: it has no Schema carriage (the roster has no such field, the generation
chain cannot project it), it belongs to oral law. (The empty-string red law is unchanged.) Empty strings are uniformly red. **Empty-list slot ruling** (no longer a one-sentence total ban): by default **empty is forbidden** (empty list = unclear intent, red V2.empty); the table below's EMPTY-OK slots allow `[]` = the proper form of "declared the field, content is zero":

| EMPTY-OK (`[]` legal) | Empty forbidden (`[]` = red) |
|---|---|
| identity.fingerprints (grammar-only recognition is legal) | meta.applicability, meta.groups, provenance.approved_by |
| grammar five slots (no observation of that family = proper empty set) | fp.proof, fp.reviewed_by |
| conformance.pins / counterexamples (no pin = faithful statement) | node.done_when, node.check_ref |
| meta.view_hints, workflow.artifacts/quality/roles etc. pure declaration lists | roles.tools, completion.requires, edges/nodes (empty graph is managed by L7, not presence) | The UI renders absent slots uniformly as an `unspecified` chip, **must not render as "none" or leave blank** (that is dressing not-knowing as knowing — the same-type as that v0.0.10.2 batch of "playing knowing" on the declaration face). Note the semantic layering: iron law 2's "absence does not create value" governs the **observation face**; absence on the declaration face = "the profile did not promise", the two must use different words in the UI (`Not observed` vs `Unspecified`).

## 3. Workflow Representation — Typed Edges (This Design's Core New Spectrum)

**§3.0 Reference discipline (REV2.2 finalized — replaces REV1-R2)**:

- **Referencable rows must carry a required `id`** (ID, globally unique within the file — across slots
  share one namespace? No: **unique within slot + kind prefix disambiguation**). **Auto-sequential id is forbidden**
  (adding a row shifts the sequence number = silently changing references). In a v2 TOML file, "referencable but id absent" = load red.
- **Reference grammar** `<kind>:<id>`, kind closed set = **{node, artifact, check,
  claim, path, line, script, quality, fingerprint, event}** (REV2.1 was missing
  line/script/fingerprint, REV2.2 completes them; `edge` is **removed** — no reference
  targets edge, so edge gets no id field — **the reason ends here: if it is not a reference target it does not need
  a global name** (REV2.2.3 retracts the erroneous claim of "(from,on) unique identifier": two gate outgoing edges
  can have the same on value, (from,on) is simply not unique; the graph law does not rely on it to identify edges). This is
  the brief eight's ruling: edge id is unnecessary, all other referencable row ids are required).
- path=grammar.contract_paths, line=grammar.lines, script=grammar.scripts,
  claim=grammar.claims, check=grammar.checks, fingerprint=identity.
  fingerprints.
  **The division of labor between the two event vocabularies (REV2.2.3 finalized, VERIFIED)**:
  - **EventKind** = the **type** of canonical events, closed nine values
    {run_started, run_status, stage_marker, worker_spawned, worker_status,
    tool_call, tool_result, artifact, message} (events.py:36-46 in-code) —
    only used as the value domain of the fingerprint field `event_scope`.
  - **ArtifactKind** = the **product type name of the `artifact` event's payload.kind** — in-code
    it is an open string (ArtifactPayload.kind has no enum, openapi actual inspection), what v2 gives it is
    a **naming format** (ID form) not a closed set; its existence is confirmed on the observation face by events.
  - The X in `carries={kind="event", ref=X}` = **ArtifactKind name** (not one of the EventKind
    nine values, not a row id); observation semantics = "an artifact
    event with payload.kind=X exists in the run". The `event:` reference form has been removed from the kind
    set — carries' event branch is governed by carries' own table
    rule, does not occupy reference space (avoiding a second path to the same thing).
- **Reference matrix** (who can reference what — three projections of the same Schema/roster/graph-law table):

| Reference slot | Allowed kind | Target existence law |
|---|---|---|
| node.check_ref[] | check | L6: gate ≥1; row must exist |
| edge.condition_ref (branch) | check \| quality \| node | L5: value-domain triple, node: meaning = that node has an instance observed (binary) |
| artifact.condition_ref (conditional) | check \| quality \| node | Same as above (same condition algebra as branch, no separate syntax created) |
| artifact.carries | {kind=path\|line\|script\|check\|claim\|event, ref} | ref ∈ that kind's row id; event's ref ∈ nine values |
| completion.requires[] | artifact \| check | L8: row must exist |
| quality.enforced_by | check \| claim | Existence suffices; absent = not enforced |
| conformance.pins[].grammar_row | path\|line\|script\|check\|claim:<id> | v2 form; v1 code form `slot[index]` see §6.1 legacy clause |
| fingerprint.proof[] | Free-string reference (golden file/event id/sha) | Not subject to graph-law check, S6 material |
| **Node pointer** (edge.from/to, artifact.node, checks.node, emphasize) | — (**node-name primitive: bare name, does not enter the kind:id space**) | L1.name: target must be a declared node |

**The dichotomy of pointers and references (REV2.2.1)**: `kind:id` references are only used for **semantic naming** (conditions,
completion, enforcement, carriage — the referenced thing can live in any block, any slot); the **node pointer** is the graph's
adjacency key, living in the node-name type (bare name). The two spaces must not cross-contaminate: the `node:` prefix is only allowed
to appear inside condition_ref's condition algebra, not allowed to appear at edge endpoints. **roles is not a reference
target** (the kind set has no role — lane_by=role is a rendering strategy; any attempt to reference a role
is red at V3).

**The distinction between general reference and conditional reference is defined by this matrix**: the conditional form has only
one kind, `condition_ref` (branch and artifact conditional share the same kind value domain
{check,quality,node}); a general reference must not impersonate a conditional field, a conditional field must not store free text.

`workflow.edges` rows (all reference same-file node ids, node ids are unique within the file, lint-enforced):

```toml
# REV2.2: this block is rewritten as **legal TOML** (REV2.1 lesson: inline keys on the header line are illegal —
# the old block let a schematic overreach into pseudo-law — voided). Semantic notes move to line comments.
[[workflow.nodes]]
id = "plan"            # existing phases promoted: name+description as-is, +id; kind defaults to task
[[workflow.nodes]]
id = "review"
kind = "gate"          # node-kind closed set: task|gate|join|fork; gate must carry check_ref (L6)
check_ref = ["check:tests-green"]
[[workflow.edges]]
from = "plan"
to = "implement"
kind = "sequential"
[[workflow.edges]]
from = "a"
to = "b"
kind = "parallel"      # same-group parallelism is expressed with fork/join nodes (L3); parallel is a same-level marker only
[[workflow.edges]]
from = "implement"
to = "review"
kind = "branch"
condition_ref = "check:tests-green"   # conditions must reference the matrix value domain; free text is forbidden (§3.0)
[[workflow.edges]]
from = "review"
to = "implement"
kind = "retry"
on = "fail"            # the only legal cycle form: gate out-edge + on= (L4/L6)
max_attempts = 3       # bound: >=2 (a single retry is meaningless — writing 1 is an intent expressed elsewhere)
[[workflow.edges]]
from = "review"
to = "plan"
kind = "rollback"      # source=gate, target precedes the source in the forward graph; target must not be a gate (L4)
on = "fail"
```

**Registration graph laws** (at lint time, all added as functions behind the loader→existing validate() gate). REV1-R3
expanded G1-G5 into a complete nine laws (all original five laws kept, marked L-series); REV2.2.2 adds L10 (outgoing-edge form) and T4 (skip semantics):
- **L1 (=G1)** Edge endpoints must be a declared node id; referencing a nonexistent one = red.
- **L2 (=G2)** The **forward graph** (sequential/branch/join/fork-out edge set) must be a DAG;
  retry/rollback is the only legal backward edge, and is not counted in the forward set for reachability and cycle detection.
- **L3** fork/join pairing law: a `kind=fork` node has ≥2 forward outgoing edges; these branches **must**
  converge to the same `kind=join` node (incoming edges ≥2), inter-branch cross-connections are forbidden (cross-edge), and on each
  fork branch there must not be a second join converging early besides the join (one fork, one join).
  parallel-marked edges are only allowed to exist within the same fork→join group.
- **L4 (REV2 precise definition, replaces REV1's vague "same layer" language)** The backward edges (retry/rollback)
  **source must be a `kind=gate` node** (the backtrack decision is the gate's semantic duty, a task node has no authority
  to declare a backtrack); the target must be a node **for which a path to the source node exists in the forward graph**.
  The distinction between retry and rollback is not in topology but in **semantic claim**: retry = "run this segment again,
  previous observations are not voided"; rollback = "this segment's work is voided" (the observation face can thereby render the instances within that segment's interval
  as a superseded group — annotation only, does not rewrite any state law).
  The target end must not be a gate (rolling back to a gate has no "re-execute" semantics).
- **L5** Each branch outgoing edge carries `condition_ref`, **at most one `default = true` per group**;
  a whole group with no default is legal (semantics see termination law T3).
- **L6 (REV2 precise definition)** gate node: ≥1 `check_ref` (grammar.checks row
  id, all references = conjunction); outgoing edges **each must carry `on = "pass" | "fail"`** (pass set
  ≥1, fail set ≥0), the criterion for on is always the node's own check_ref set; the fail edge's
  kind ∈ {retry, rollback, branch}, the pass edge's kind ∈ {sequential, branch
  entering a group}. **`on=` is only allowed to appear on a gate's outgoing edges** — non-gate nodes must not borrow pass/fail
  syntax (otherwise "ran" is sneakily rendered as "passed"). A gate with incoming but no outgoing, or with empty check_ref
  = red. (L6's cross-row face has been absorbed into RC2/RC3 — the presence field no longer claims cross-row conditions.)
- **L7** Reachability: exactly one entry (a node with no forward incoming edges), all nodes are reachable from the entry
  and all can reach some terminal (no forward outgoing edges, backward edges not counted). An isolated node = red — better
  to let the author delete it than to allow keeping a declaration graph where no path can be drawn.
- **L8** Reference completeness (=G5 expanded): every ref of completion/quality/artifact must
  point to an existing row with an id (§3.0).
- **L9 Declaration binary law**: edges and slots have only two states, "declared/not declared"; no weights, no probabilities,
  no confidence (the declaration-face extension of the §2:46-47 ban, registered as the clause body of §7 A4).
- **L10 Outgoing-edge form law (REV2.2.2)**: a non-gate/fork node's forward outgoing edges are only allowed one of four forms:
  (a) exactly one sequential; (b) ≥1 all-branch (selective divergence, condition algebra L5 governs);
  (c) **skip diamond D(u,m,t)** (REV2.2.3 complete local topology) — exactly two u forward outgoing edges
  (both sequential) = u→m and u→t; **m must**: kind=task, requiredness=optional,
  exactly one forward incoming edge (= from u), exactly one forward outgoing edge (= m→t unmarked sequential);
  t∉{u,m}. All red forms: m multi-in/multi-out, m→m2 chaining a second optional, m being gate/fork/
  join, the diamond's three edges showing on=/condition_ref, u having a third outgoing edge mixed in. Skip semantics see T4;
  other multi-outgoing-edge forms (implicit divergence/AND convergence confusion form) = red. fork nodes go by L3, gate by L6.
  **Law-establishing reason**: neither the UI projector nor the diff engine may guess "are the two edges run-together, either-or, or skippable"
  — the semantics must be said unambiguously by the graph itself (a flowchart does not need UI guessing).

**Observation semantics of skip and parallel (T4, REV2.2.2)**:
| Structure | Execution semantics | Rendering when unobserved | Effect on completion |
|---|---|---|---|
| sequential edge | Predecessor completes→successor may start (and-then) | Gray solid line (declared, not walked) | Passed nodes count by their own requiredness |
| optional node (skip diamond) | May walk A→B→C or A→C; both paths are spec-conforming | Unobserved and **successor observed**→`skipped` chip (fifth state, not a failed nor unobserved assertion); successor also unobserved→Not observed | optional does not enter completion.requires' must-pass set |
| parallel (fork→…→join) | Branches simultaneously valid; join = all branches complete∨skipped | Each branch an independent track; render branch count before join | Branch nodes judged by their own requiredness |
| branch group (L5) | Which condition_ref is confirmed is the one; all none and no default→T3 silence | Unconfirmed branch = gray dashed line | Unselected branch = not applicable (not failure) |
| retry/rollback | L4/T1 current law unchanged | Current recovery-arc face unchanged | — |
`skipped` is a **rendering word** not a new state field: derived from "optional + successor confirmation",
a pure function, zero model, does not change the canonical face (honesty law: this is a composite statement of declaration and observation,
both halves of the sentence must have a source).

**Termination semantics** (T laws, declaration and observation each guard their own face):
- **T1** The declaration face does not claim termination: `max_attempts` is an **upper-bound declaration** not a convergence guarantee;
  observed repetition count > declared upper bound → render a divergence badge (current ordinal ×N face + one sentence that the declaration is exceeded,
  reuse mechanism not a new spectrum). An infinite backoff loop is excluded by L2+L4's structural law, not by a declaration "guarantee".
- **T2** The run's actual termination is always spoken by the observation face `run_status` (iron law 1) —
  the completion slot is a "conditions the methodology claims necessary for completion" list, rendered item-by-item with three faces verified/
  unverified/unobserved, **never synthesizing a single "complete" judgment**.
- **T3** Observation reaches a branch group with no edge confirmed and no default edge → the declaration-face language is only
  "no declared path forward observed"; must not infer stuck or failed (absence does not create value).

### 3.5 Artifact Identification (REV2-R4) — The Four-Corner Relationship of Products, Checks, Files, and Non-File Products
An artifact expectation row = `{id, node?, requiredness, condition_ref?, carries}`,
where **`carries` is the sole inline-table form** `carries = { kind = "<six-values>", ref = "<row id or artifact_kind>" }`
(REV2.1: §13.4's old "`carries.path = ...`" dot form is voided — the same concept is only allowed one
TOML notation, the roster is defined by FIELD_DOMAINS' sub-fields);
`carries` closed enumeration six values = grammar's five observation families + canonical artifact
event, each value bound to **one existing carriage** (zero new syntax source, VERIFIED: `_ROW_SLOTS` grammar
five slots @ profiles/__init__.py:90-96; artifact event @ events.py:44):
| carries | Points to | Equals when observed | Evidence class |
|---|---|---|---|
| `path:<id>` | grammar.contract_paths row | That path is witnessed by an event | artifact |
| `line:<id>` | grammar.lines row | That line form is observed in ledger/contract | artifact |
| `script:<id>` | grammar.scripts row | That script is echoed (execution observation) | tool-call |
| `check:<id>` | grammar.checks row | That verification executes and the result is confirmed | test-run |
| `claim:<id>` | grammar.claims row | That claiming behavior is observed | git-commit |
| `{kind="event", ref=X}` | artifact event's payload.kind=X (X = ArtifactKind name, open naming domain + ID format) | An artifact event with payload.kind=X exists | artifact |
The law of the four-corner division of labor: **entity files** are carried by the path/event two classes; **non-file products** (test
results, commits, verdicts) are carried by check/claim — the artifact concept is the **unified reference name** of "expectation
of a product", not a fifth event, not a second piece of evidence. Two lines always separated:
existence ≠ qualification (principle 4: only a check row can speak of qualification), production ≠ execution order
(carries never produces an order judgment). `requiredness=conditional` must carry condition_ref
(same as L5 law).
## 4. UI Consumption Design — Separation of the Semantic Face and the Presentation Face

**a. view_hints externalization (activating a dead field)**: `MetaBlock.view_hints` (:128) **currently has zero consumers** (the sole reference is the comment in `web/src/runRow.ts:33` "P3 owns that lane — do NOT grow a…") — this design lands the P3 acceptance item as a closed vocabulary table:
```
lane_by = "worker" | "role"          layout = "rail" | "dag" | "strip"
tone = "ok-first" | "risk-first"     emphasize = [node-id…]
```
**b. Projection function (pure, deterministic, no model)**: `ui_plan = project(profile.workflow + view_hints, steps observation)` — flowchart/DAG/progress/swimlane all generated from data; "must not hard-code UI by methodology name" hereby becomes a **structural fact** rather than a discipline slogan.
**c. Hard-code point migration list** (frontend audit actual inspection 11 places, each ruled):

| Current state (file:line excerpt) | Ruling |
|---|---|
| `runRow.ts:36 SUCCESS_TONE_METHODOLOGIES=["superpowers"]` name-tone table | **remove**→profile meta tone slot |
| `RunDetail.tsx:1019-1028` sole carriage slot hard-wired to SuperpowersWorkflow | **replace**→projector selects carriage by layout slot (superpowers example = rail) |
| `stepsModel.ts:45-48` BOOTSTRAP/META literal group | **move**→profile `reserved_groups` (backend steps.py current reserved names **unchanged**, wire adds a group-name list field) |
| `theme.css:333 .sp-*` namespace | **rename** `.wf-*` (superpowers wig one-version alias) |
| `SuperpowersWorkflow.tsx` whole file | **freeze-then-retire**: kept during transition as a superpowers-exclusive legacy arm, after the K5 projector goes live it turns into an adapter shell |
| `stepsModel.ts:222 delegate_task` tool-name literal | **keep (exempt)**: this is a runtime-face fact not a methodology-face — migrate into the runtime map constants (ADR-0003 ruling "names live in runtime map") |
| `sddEvidenceModel.ts:39-40` SDD block resident | **replace**→`<profile_id>_evidence` key family (§5:142-144 already pre-named) |
| State-word table/five vocabularies/divergence face (audit two.4 all 8 faces) | **keep verbatim** — the honest presentation face is an asset, this design does not change one word |

**d. Expected vs actual difference face**: the five-state words (Completed/Failed/Running/Status unconfirmed/Not observed) + progressModel `declared, not yet observed` all used as-is; the only additions: on the DAG **an un-walked declared edge = gray solid line**, **a retry/rollback edge observed walked = the current recovery-arc mechanism renders per edge** (mechanism reuse, not a new spectrum).

## 5. Client-Side Generation Contract (Author)

1. **Trigger** (skill side, default policy = pending item §10-C): when the run ends with **zero fit**, prompt once "do you want to register this flow as a Profile?".
2. **Generation**: the prompt is derived from the published JSON Schema (component catalog lesson same style: schema→prompt auto-generated, humans do not hand-copy). The model must answer four things: naming + purpose + phase segmentation + per phase "what will be seen when done"; **all other fields are allowed to be absent** (unspecified is legal). The high-hallucination zone (grammar pattern) **does not require the model to invent antennas**: prioritize referencing existing grammar row ids; those with nothing to reference are marked `unspecified`, left for bootstrap to grow from real events.
3. **Import gate**: `argus import-profile <file.toml>` (an offline tool of the same family as `python -m argus.backend.importer`; **no HTTP endpoint is opened** — an endpoint name would have to enter the PINNED_OPS freeze table, the cost is unnecessary). Landing point `$ARGUS_DATA/profiles/<id>.toml` (directory missing = empty set, §5 precedent same syntax).
4. **Position law** (ADR-0006 Alternative rejected clause): the profile file must live on the **observer side** (Argus data directory), never carried with events/sessions — this design naturally satisfies it.
5. **Candidate Evaluation ≠ Recognition: two faces separated** (REV2-R3 revision carriage body):
   REV1 claimed shadow evaluation could attach to the §18 grammar_scoped parallel face — this knife actually inspects the code,
   **that claim is falsified (VERIFIED, not inference)**:
   - The parallel face's actual implementation is `_evidence_view` (`argus/steps.py:1465` gate +
     :1467-1471 closed-plane comment: "no profile claims this id → this face
     renders NOTHING") — it renders **grammar rows' observations** (contract_paths/
     checks/claims families), **never reads identity.fingerprints**; the fingerprint's consumer is
     the identity face's FINGERPRINTS table (`test_extensibility_fake_runtime.py:178-181`
     roster), §21.3 explicitly records that bridge is not connected (owner-frozen).
   - If a fingerprint hit were rendered on the §18 face, it would equal doing identity attribution on a face that "only allows saying observed" —
     stepping right on the §18:535-539 red line. The code branch for the grammar_scoped gate value itself is also not wired
     (methodology-migration §7(a), P-091 series).
   **REV2 carriage body: offline evaluation tool** (belongs to E1's CLI family, not a new extension, zero wire):
   `argus profile-evaluate <id> [--run <run-id>]` — offline applies the candidate file's
   fingerprints/grammar rows to that run's canonical bytes, outputs an **evaluation report file**
   ($ARGUS_DATA/evaluations/*.json: hit row ids, matched-byte excerpts, run id).
   The report is the sign-off material for `--approve`; **the product read face is fully blind to the candidate
   before promotion** (stricter than REV1: even the shadow face does not enter runtime).
   **REV2.1 unified flow (three stages, all vocabulary aligned to code reality `STABILITIES =
   {candidate, development, stable}`, profiles/__init__.py:74-80, VERIFIED
   — all "beta" in REV1/2 text is a misrecording, voided from this section onward)**:
   - **Candidate Evaluation** (stability=`candidate`): offline `argus
     profile-evaluate` outputs an evaluation report file against any run (other than the generating run); the product read face
     has **zero visibility** of this file. The evaluation report's reference law = §18 red line same source (observed /
     not observed two words, never attribute) — but the carriage is a **report file**, not the runtime face.
   - **Recognition** (stability≥`development`→only `stable` enters recognition;
     `development` = an approved-pending-observation transitional state, fingerprints may enter the FINGERPRINTS derivation
     **but rendering carries a candidate badge** — if the owner thinks no transitional state is needed among the three states,
     simplifying to candidate→stable two jumps is also fine, registered as §10-E pending item).
   - **Promotion**: `candidate → development/stable` is executed by `--approve`,
     material = evaluation report + per-fingerprint proof/reviewed_by (§5.6); the report file path is written into
     meta.provenance.approved_by. The loop closes: the first verification is completed by the offline tool,
     not dependent on the recognition face accepting first.

### 5.6 Fingerprint's Source, Verification, and Authorization Boundary (REV1-R4)
When the client-side model generates a profile, identity.fingerprints is the most dangerous cell (fake fingerprint
= fake recognition). Four rules, all machine-executable:
- **S1 Field unification (REV2)**: the fingerprint row's source semantics is defined by **the combined force of three fields**, no fourth form:
  `source ∈ {observed-bytes, human-provided}` (must be marked, missing = load red) +
  `cite` (required non-empty: observed-bytes→canonical event id or artifact path;
  human-provided→human gives source) + **authorization field choose-one-of-two (S6, REV2.2 synchronized)**:
  `proof[]` (row-level mechanical evidence reference, closed four forms see §6.1) or `reviewed_by` (a human's explicit judgment of that row) — this law's execution point = **RC1** (the presence field no longer redundantly claims) —
  a non-candidate file's every fingerprint has at least one of the two, both fully absent = refuse upgrade (not as simple as
  "missing field = red": it is "that row has no authorization evidence", the error echo shows which rows are missing). Every fingerprint row must carry
  `id` (§3.0 referencability — the evaluation report names by row id) + `source ∈ {observed-bytes,
  human-provided}` + `cite`: observed-bytes' cite must point to the generating run's
  canonical event id or artifact path (loader validates the cite field non-empty + format; sampling
  verification belongs to the sign-off procedure, see S4); human-provided's cite records the human-given source. **A model
  writing a pattern from imagination has no legal source value to fill — load is red**, mechanically there exists no
  legal birth path for an "unapproved candidate fingerprint".
- **S2 Isolation (REV2.2 — the term "shadow face" is voided)**: candidate file fingerprints are only read by offline
  `profile-evaluate` (§5.5), through the K1 bridge's stability gate they **structurally cannot enter**
  the identity face and §12 tuple — the roster pin can lock (K1 knife adds a no-identity-leak leg:
  when a candidate file exists the FINGERPRINTS derived set is completely identical to the current pin). development
  file (if kept, §10-E) fingerprints may enter recognition but rendering carries a transitional badge.
- **S3 Upgrade per-item sign**: when `--approve` removes candidate, the CLI must **list the exponentials item-by-item**:
  that row's evaluation hit samples (run id + matched-byte excerpt, taken from the evaluation report file) + that row's current
  authorization-satisfaction form (`proof[]` or `reviewed_by`, S6 choose-one-of-two); after human judgment passes, the new row's
  `reviewed_by` is written — the authorization chain is **row-level** not file-level.
- **S4 Form cap**: pattern length ≤512, must pass `re.compile` (existing lint),
  cite existence — follows §4 rule 2 vocabulary, no new validator added.
- **S5 Existing-file migration (REV2.1 rewrite — S6 evidence law applies to all rows)**:
  this knife's actual inspection (VERIFIED): the superpowers fingerprint rows carry **row-level mechanical evidence** —
  verbatim-move annotation + source file:line@commit (superpowers.py:12-13,42,67)
  and the M2 port proves semantics unchanged by **44 wire goldens bit-for-bit equal**
  (docs/evidence/v010-m2/GOLDEN.sha256). Accordingly the migration form is finalized:
  `source="human-provided"` + `cite` = row source + `proof` = [move annotation row,
  golden file path] + `reviewed_by` = owner port ruling sentence (12/07).
  hermes_kanban inspected the same (its identity fingerprints come from the §21 runtime map — if row-level
  evidence is unavailable, that file is demoted to development pending supplementary evidence, **must not occupy stable by overall approval**).
- **S6 Per-item evidence law (replaces REV1's "approval = authorization" assumption)**: overall implementation approval
  ≠ per-fingerprint authorization. Every fingerprint row of any non-candidate file must carry row-level evidence:
  `proof[]` (mechanical evidence reference: golden file/event id/sha reference) **or** per-item
  `reviewed_by` (a human's explicit judgment of that row). A row with neither — no matter how many times
  the file's whole has been approved — refuse upgrade. This rule has no transitional exception: a hand-ported file satisfies it via S5's
  existing mechanical evidence, not is exempted from it.

## 6. Four Extensions (SUFFICIENT-WITH-**EXTENSION(4)**'s n=4)

| # | Extension | Touch face | Existing law requirement |
|---|---|---|---|
| **E1** | TOML file carriage: non-leaf loader (`argus/backend/profile_files.py`) + import-profile tool; leaf directory **zero change** | New files ×2 | §19 carriage ruling needs owner revision (§7 A1); import-direction/AST pin auto-satisfied |
| **E2** | workflow meta/edges/quality/roles/completion slots (data-class extension + graph lint G1–G5) | `argus/profiles/__init__.py` (**non-red-line**, six-block proper host) | registration-is-lint semantics unchanged; built-in two Profiles coexist as block v1 as-is (versioning absence law) |
| **E3** | wire adds keys: `steps.graph` (node/edge declaration projected to observation) + `profile_meta` (minimal set needed for UI projection) — **additive, dark** (no v2 profile exists = key absent = current bytes) | openapi + query.py steps_view | RE-PIN procedure (H4 precedent dual-side equivalence proof); property-roster pin appended; §12 tuple never enters (§11 law) |
| **E4** | recognition bridge: external profile's fingerprints can reach the identity face — **existing debt** (§21.3, roster pin `set(FINGERPRINTS)=={"superpowers"}` owner-frozen, options a/b/c ready) | `steps.py` read gate + roster pin re-pin | option b (registry→FINGERPRINTS derivation + stability gate) **is this design's mandatory solution**, otherwise §5 candidate states have nowhere to rest |

## 6.1 FIELD_DOMAINS: the sole generation chain and the complete Entry Roster (REV2.2)

**Generation chain (single source, multiple projections, no definitions outside the chain)**:
```
FIELD_DOMAINS (argus/profiles/domains.py, new constant table, lands in K2)
   ├─→ lint (validate() reads the table, table-driven; _ROW_SLOTS/_REGEX_SLOTS derived from the table)
   ├─→ JSON Schema docs/schema/profile-spec-v1.json (gen_profile_schema.py, read-only on the table)
   ├─→ Client Agent Prompt (rendered from the same schema document; people never hand-copy value domains)
   └─→ equivalence-pin three legs (§2: derived view == current table / schema == table projection / prompt == schema)
```
Downstream is **forbidden from maintaining any form of table**. Each roster column is annotated with its
**provenance**: `code-live` = verified present by live code inspection in this blade (VERIFIED); `v2-new` = newly added by design (not implemented, effective in K2).

**Type system (formal definition — presence rules separated from value_domain rules)**:

| primitive | semantics | value_domain carrier form |
|---|---|---|
| `str` | machine name (id/name/family) | `format` (regex required) + `max_len` |
| `regex` | Python re form | must pass `re.compile` + `max_len=512` |
| `int` | integer | `bounds [min,max]` (required, includes version=1..N) |
| `bool` | boolean | — (no third state: unknown uses key absence) |
| `enum` | closed value set | `values` (**every value must be enumerated; citing external table names forbidden**) |
| `ref` | reference `<kind>:<id>` | `targets` (§3.0 matrix lists allowed kinds + existence law) |
| `prose` | human-readable text (never enters matching) | `max_len` (required) + plane=display |
| `list<T>` | same-type list | `T` + `max_items`; empty table = `[]` legal only when the entry says so |
| `table<T>` | inline sub-table | `fields` = same rules recursively (keys closed `additionalProperties:false`) |

**presence modifiers (orthogonal to value domains)**: `required` (absent = red) / `optional` (absent =
unspecified, legal) / `conditional-on:<pred>` (the predicate is decided by other fields of this table, e.g.
`conditional-on: requiredness=conditional`). **Value domains are checked only when the key exists**.

**Nesting structure spec**: block → slot → row (referenceable rows must carry `id`) → field;
array-of-tables=rows, inline table=sub-fields, scalar slot=direct key.

**Complete Roster (six blocks; code-live/v2-new as marked)**:

| block.slot.field | type | presence | value_domain | plane | provenance |
|---|---|---|---|---|---|
| meta.version | int | required | bounds [1,∞) | S | code-live |
| meta.id | str | required | `^[a-z][a-z0-9-]*$`, globally unique | S | code-live |
| meta.stability | enum | required | {candidate, development, stable} | S | code-live |
| meta.display_name | prose | optional | ≤80 | D | code-live |
| meta.labels | table[str→str] | optional | values ≤120; v2 files forbid new keys (carried content moves into named fields) | D | code-live · v1 legacy |
| meta.view_hints[] | table | optional | keys closed: lane_by∈{worker,role}, layout∈{rail,dag,strip}, tone∈{ok-first,risk-first}, emphasize=list<ref node> (each ≤16 items) | D | code-live (dead field activated, §4a) |
| meta.description / purpose | prose | optional | ≤300 / ≤300 | D | v2-new |
| meta.applicability[] | list[prose] | optional | each item ≤120, ≤8 items | D | v2-new |
| meta.groups[] | list[str] | optional | `^[a-z][a-z0-9-]*$` (reserved group examples: bootstrap/meta — steps.py live vocabulary, the profile side only states them) | S | v2-new |
| meta.provenance.generated_by | enum | required | {hand-ported, model-generated, human-authored} | S | v2-new |
| meta.provenance.model | prose | optional | ≤120 (generator self-description) | S | v2-new |
| meta.provenance.approved_by[] | list[prose] | optional | each item ≤200, with date form | S | v2-new |
| identity.version | int | required | [1,∞) | S | code-live |
| identity.declared_ok | bool | required | — | S | code-live |
| identity.fingerprints[].id | str | **required (REV2.2)** | kebab, unique within slot (§3.0 reference target) | S | v2-new |
| identity.fingerprints[].pattern | regex | required | ≤512, passes compile | S | code-live |
| identity.fingerprints[].cite | str | required | non-empty; observed-bytes→event id/path form, human-provided→human-given source | S | code-live |
| identity.fingerprints[].source | enum | required | {observed-bytes, human-provided} | S | v2-new (S1) |
| identity.fingerprints[].reviewed_by | list[prose] | conditional-on: non-candidate file and no proof[] (S6 either-or) | each item ≤200 with date | S | v2-new |
| identity.fingerprints[].proof[] | list[str] | conditional-on: the alternate of the same either-or above | each item is a mechanical evidence reference (golden file path/event id/sha form) | S | v2-new (S6) |
| identity.fingerprints[].event_scope | enum | optional | {run_started, run_status, stage_marker, worker_spawned, worker_status, tool_call, tool_result, artifact, message} (VERIFIED: events.py KINDS nine values listed one by one) | S | v2-new |
| grammar.version | int | required | [1,∞) | S | code-live |
| grammar.contract_paths[].id | str | required | kebab | S | v2-new |
| grammar.contract_paths[].pattern | regex | required | ≤512 | S | code-live |
| grammar.contract_paths[].cite | str | required | non-empty | S | code-live |
| grammar.lines[].id | str | required | kebab | S | v2-new |
| grammar.lines[].kind | enum | required | {task-complete, fix-round, ruling, parked, final-review, minor-deferred, ledger-identity} (VERIFIED: LEDGER_LINES seven values listed one by one) | S | code-live |
| grammar.lines[].pattern / cite | regex / str | required / required | ≤512 / non-empty | S | code-live |
| grammar.scripts[].id | str | required | kebab | S | v2-new |
| grammar.scripts[].name | str | required | `^[a-z][a-z0-9-]*$`, unique within file | S | code-live |
| grammar.scripts[].invoke_pattern / task_arg | regex | required / optional | ≤512 | S | code-live |
| grammar.scripts[].cite | str | required | non-empty | S | code-live |
| grammar.claims[].id | str | required | kebab | S | v2-new |
| grammar.claims[].kind | enum | required | same seven-value table as lines.kind (code-live subset: task-complete; shared vocabulary = one enum definition referenced in two places, not a second table) | S | code-live |
| grammar.claims[].pattern / cite | regex / str | required / required | ≤512 / non-empty | S | code-live |
| grammar.checks[].id | str | required | kebab | S | v2-new |
| grammar.checks[].check | str | required | `^[a-z][a-z0-9-]*$` (**tool family name is not a closed enum** — the code-live vocabulary {build,lint,test} is not closed; forcing an enumeration = fake closure; closedness is carried by format + cite) | S | code-live · REV2.2 correction |
| grammar.checks[].tool | str | required | `^[a-z][a-z0-9._-]*$` ≤40 (same naming convention as the 12+ code-live value families) | S | code-live |
| grammar.checks[].pattern | regex | required | ≤512 | S | code-live |
| grammar.checks[].requires_zero_failure | bool | optional | default false | S | code-live |
| grammar.checks[].node | ref | optional | targets={node} (binds the step the validation belongs to) | S | v2-new |
| grammar.checks[].cite | str | required | non-empty | S | code-live (_ROW_SLOTS listed optional→v2 promoted to required, §7-A2 proposal) |
| workflow.version | int | required | [1,∞); v2 files = 2 | S | code-live |
| workflow.nodes[].id | str | required | kebab, unique within slot | S | v2-new |
| workflow.nodes[].kind | enum | optional | {task, gate, fork, join}; default task | S | v2-new |
| workflow.nodes[].label | prose | optional | ≤80 | D | v2-new |
| workflow.nodes[].purpose | prose | optional | ≤300 (the formal landing point of brief §1.3 "step purpose" — §1 row3 ruling) | D | v2-new |
| workflow.nodes[].done_when[] | list[ref] | optional | targets={artifact, check} (completion-condition reference form, free text forbidden) | S | v2-new |
| workflow.nodes[].check_ref[] | list[ref] | conditional-on: kind=gate (≥1) | targets={check}; L6 | S | v2-new |
| workflow.nodes[].requiredness | enum | optional | {required, optional, conditional, unknown}; conditional⇒the condition_ref inside done_when follows the same rule | S | v2-new |
| workflow.edges[].from / to | ref(node) | required | endpoints must exist (L1) | S | v2-new |
| workflow.edges[].kind | enum | required | {sequential, parallel, branch, retry, rollback} | S | v2-new |
| workflow.edges[].on | enum | conditional-on: out-edges of source nodes with kind=gate (L6: every one must carry it); out-edges of non-gates forbidden | {pass, fail} | S | v2-new |
| workflow.edges[].condition_ref | ref | conditional-on: kind=branch | targets={check, quality, node} (§3.0 condition algebra) | S | v2-new |
| workflow.edges[].max_attempts | int | optional | bounds [2,∞) | S | v2-new |
| workflow.artifacts[].id | str | required | kebab | S | v2-new |
| workflow.artifacts[].node | ref | optional | targets={node} | S | v2-new |
| workflow.artifacts[].requiredness | enum | required | {required, optional, conditional, unknown} | S | v2-new |
| workflow.artifacts[].condition_ref | ref | conditional-on: requiredness=conditional | targets={check, quality, node} | S | v2-new |
| workflow.artifacts[].carries | table | required | `fields: {kind: enum{path,line,script,check,claim,event}; ref: judged by kind — row kinds→the id exists in that kind's slot; event→kebab artifact type name (format-closed; code-live ArtifactPayload.kind is non-enum, VERIFIED)}`; keys closed | S | v2-new |
| workflow.artifacts[].purpose | prose | optional | ≤200 | D | v2-new |
| workflow.quality[].id | str | required | kebab | S | v2-new |
| workflow.quality[].statement | prose | required | ≤300 (display text; enforcement semantics live entirely in enforced_by) | D | v2-new |
| workflow.quality[].enforced_by | ref | optional | targets={check, claim} (L8; absent = not enforced, UI marks Unspecified) | S | v2-new |
| workflow.roles[].role | str | required | `^[a-z][a-z0-9-]*$` (role name; UI display name = stated in responsibility) | S | v2-new |
| workflow.roles[].responsibility | prose | optional | ≤200 | D | v2-new |
| workflow.roles[].tools[] | list[str] | required | each item `^[a-z][a-z0-9._-]*$` ≤40, ≤20 items; declarative (produces no matching — attribution always lives on the worker observation plane, same family as the §4c exemption clause) | S | v2-new |
| workflow.completion.requires[] | list[ref] | required (≥1) | targets={artifact, check}; L8 | S | v2-new |
| workflow.completion.note | prose | optional | ≤200 | D | v2-new |
| workflow.phases / phase_order / skill_steps / evidence_classes | v1 slots | forbidden in v2 files (mixing = red) | phases: table[str→str]; phase_order: list[str]; skill_steps: table (code-live StepLayer declaration side); evidence_classes: list enum{skill-marker, declared, tool-call, tool-result, test-run, git-commit, artifact, message, delegation, status} (10 values listed one by one, VERIFIED profiles/superpowers.py) | mixed | code-live · legacy |
| conformance.version | int | required | [1,∞) | S | code-live |
| conformance.pins[].grammar_row | ref | required | v2 form targets={path,line,script,check,claim}; the v1 code form `slot[index]` is legal only in v1 files (derivation rule see the §6.1 generation-chain note) | S | code-live + v2 form |
| conformance.pins[].test_id | str | required | `::`-separated pytest node id form; the test must exist (existing pin law unchanged) | S | code-live |
| conformance.counterexamples[].rule | str | required | `^[A-Z0-9-]+$` (rule id name) | S | code-live |
| conformance.counterexamples[].test_id | str | required | same as above | S | code-live |
| conformance.provenance | prose | optional | ≤2000 (**the only prose-in-S exception, registered**: audit text, never enters matching/presentation logic) | S* | code-live |
| gating.version | int | required | [1,∞) | S | code-live |
| gating.observation_gate | enum | required | {grammar_scoped, identity_scoped} | S | code-live |

## 7. Legal Clauses Requiring OWNER Revision (verbatim proposals, this design entirely suspended until approved)

- **A1** (§19:582-586 + `profiles/__init__.py:35-36` docstring): `"pure-Python carriage"→"pure-Python carriage as the form of built-in Profiles; once external authors exist, data files are imported through the registration gate — the semantics of 'registration-is-lint, zero runtime validator' are kept as-is"`. §19's body is verbatim unchanged (additive-append law), the revision is registered as a new §23 section (§22 precedent form).
- **A2** (§19:604-606): confirm the loader lives in the backend, the leaf directory's stdlib-only cap is maintained — **no text change, belongs to ruling confirmation**.
- **A3** (§21.3 bridge): agree that E4 goes option b, `test_extensibility_fake_runtime.py:181/:377` roster pin changes form per the re-pin procedure (`⊇ {"superpowers"}` + stability gate leg).
- **A4** (new red-line sentence): the declaration face is also subject to the confidence ban (this design §3 already has it built in; registered as one clause sentence to prevent subsequent knives from deviating).
- Current red lines are **all zero-touch**: events/collector/storage/normalizers/ingest, contracts §1–§22 verbatim, golden digest (`1f41b393…` is **provably unchanged** during E1–E3 dark period: empty-directory digests byte-equal leg).

## 8. Complete Example — superpowers Profile (REV2.2: rule-coverage edition)

**This example passes `tomllib` parsing + the rule-coverage harness** (`validate_example.py`: 0 positive violations + all 21 negatives caught — every FIELD_DOMAINS/L law/reference-matrix rule has a must-fail variant;  what is covered is the **rules**, not the example itself). Three files in the evidence directory: generator `gen_example.py`, harness `validate_example.py`, and this section's verbatim `superpowers-example.toml`. From K2 on,  this section's TOML is re-validated single-source from FIELD_DOMAINS. Key points: fingerprint carries `id` (§3.0 referenceable) + `proof[]` (S6 line-level evidence); step = task node (`purpose`/`done_when` reference form);  cross-block references all `kind:id` (`node:plan`, `node:implement`), edge endpoints bare names;  `carries` inline-table form isomorphic in three places; retry/rollback sources are all gates (L4); artifacts bind  grammar rows via carries (path/line/check/claim/event all five appear; the script row is present as the live  `grammar.scripts` object). UI reading: DAG main face + rail summary + worker swim lanes,  all projected from this file, zero methodology vocabulary in code.

```toml
# superpowers Profile — Profile-Spec v1 TOML, REV2.1 normative example.
# Machine-checked by validate_example.py (tomllib + roster + L1-L9/T1-T3).

[meta]
version = 2
id = "superpowers"
stability = "stable"
display_name = "Superpowers"
description = "Skill-driven development: design -> plan -> setup -> TDD -> review -> verification -> finish."
purpose = "Turn the agent development process into an auditable engineering workflow"
applicability = ["multi-step software development", "deliveries requiring review/gate"]
groups = ["bootstrap", "meta"]
view_hints = [{ lane_by = "worker", layout = "dag", emphasize = ["implement", "review-gate"] }]

[meta.provenance]
generated_by = "hand-ported"
approved_by = ["2026-12-07: owner port ruling \"build superpowers out, then compare against the original\""]

[identity]
version = 1
declared_ok = true

[[identity.fingerprints]]
id = "skill-view-hit"
pattern = '''(?i)skill_view\("superpowers:|superpowers:[a-z-]+'''
cite = "argus/adapters/superpowers.py:42@14c58b5"
source = "human-provided"
proof = ["file:docs/evidence/v010-m2/GOLDEN.sha256", "git:1be1da6"]

[grammar]
version = 1
[[grammar.contract_paths]]
id = "plan-doc"
pattern = "docs/superpowers/plans/"
cite = "argus/evidence_grammar.py:102 (SDD_PLAN_ROOT)"

[[grammar.lines]]
id = "ledger-lines"
kind = "task-complete"
pattern = '''Task\s+\d+:\s*complete\b'''
cite = "argus/evidence_grammar.py:166 (LEDGER_LINES task-complete)"

[[grammar.claims]]
id = "commit"
kind = "task-complete"
pattern = '''(?i)(git commit|[0-9a-f]{7})'''
cite = "argus/evidence_grammar.py:470 (CLAIMS)"

[[grammar.scripts]]
id = "task-done"
name = "task-done"
invoke_pattern = '''(?:^|[;&|]\s*)(?:(?:bash|sh|zsh|python3?|uv run)\s+)?(?:[\w./-]*/)?task\-done(?:\.sh)?\b'''
cite = "argus/profiles/superpowers.py _SCRIPT_ROWS (verbatim row)"

[[grammar.checks]]
id = "pytest-board"
check = "test"
tool = "terminal"
pattern = '''pytest( |$)'''
requires_zero_failure = true
cite = "argus/check_grammars.py:201 (CHECK_SUMMARY_GRAMMARS test rows)"

[[grammar.checks]]
id = "review-verdict"
check = "review"
tool = "ledger"
pattern = '''(?i)verdict: *(approved|changes)'''
requires_zero_failure = false
cite = "argus/evidence_grammar.py CLAIMS/R15(2) family"

[workflow]
version = 2
[[workflow.nodes]]
id = "design"
purpose = "produce a form that can be vetoed"

[[workflow.nodes]]
id = "plan"
purpose = "cut into executable blades"

[[workflow.nodes]]
id = "setup"
requiredness = "optional"
purpose = "solidify the repeatable environment steps"

[[workflow.nodes]]
id = "implement"
done_when = ["artifact:ledger"]

[[workflow.nodes]]
id = "review-gate"
kind = "gate"
check_ref = ["check:review-verdict"]

[[workflow.nodes]]
id = "verify-gate"
kind = "gate"
check_ref = ["check:pytest-board"]

[[workflow.nodes]]
id = "finish"
done_when = ["artifact:blade-commit"]

[[workflow.edges]]
from = "design"
to = "plan"
kind = "sequential"

[[workflow.edges]]
from = "plan"
to = "setup"
kind = "sequential"

[[workflow.edges]]
from = "plan"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "setup"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "review-gate"
kind = "sequential"

[[workflow.edges]]
from = "review-gate"
to = "verify-gate"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "review-gate"
to = "implement"
kind = "retry"
on = "fail"

[[workflow.edges]]
from = "verify-gate"
to = "finish"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "verify-gate"
to = "implement"
kind = "rollback"
on = "fail"

[[workflow.artifacts]]
id = "plan-doc"
node = "plan"
requiredness = "conditional"
condition_ref = "node:setup"
carries = { kind = "path", ref = "plan-doc" }

[[workflow.artifacts]]
id = "ledger"
node = "implement"
requiredness = "required"
carries = { kind = "line", ref = "ledger-lines" }

[[workflow.artifacts]]
id = "board-run"
node = "verify-gate"
requiredness = "required"
carries = { kind = "check", ref = "pytest-board" }

[[workflow.artifacts]]
id = "blade-commit"
node = "finish"
requiredness = "required"
carries = { kind = "claim", ref = "commit" }

[[workflow.artifacts]]
id = "run-report"
node = "finish"
requiredness = "optional"
carries = { kind = "event", ref = "report" }

[[workflow.quality]]
id = "gold-law"
statement = "gold must never be a rule self-output"
enforced_by = "check:review-verdict"

[[workflow.quality]]
id = "rerun-law"
statement = "every blade re-runs the committed-state"

[[workflow.roles]]
role = "implementer"
tools = ["terminal", "patch", "write_file"]

[[workflow.roles]]
role = "reviewer"
tools = ["read_file"]

[workflow.completion]
requires = ["artifact:ledger", "artifact:board-run", "artifact:blade-commit"]

[conformance]
version = 1
provenance = "M2 port: rows extracted with zero restated values (semantic-pipeline §20); register replayed byte-identical."

[gating]
version = 1
observation_gate = "identity_scoped"
```

## 9. Blade Recommendations (**Ordered by Risk**, not dependency topology — hot/frozen surfaces first, minimal Diff)

| Knife | Content | Risk face | Dependency |
|---|---|---|---|
| **K0** | Owner approves **A1–A6** (§7 revision proposals A1–A4 + §19 rulings A5/A6 — L10 local topology and format alias table likewise need approval to take effect) + this file enters contracts §23 appendix section (pure append) | Zero code | — |
| **K1** | E4 recognition bridge (steps.py read gate + roster pin change form DECLARED AMENDMENT) — the most frozen surface, minimal diff, do-first-explode-first | **High** (redline-adjacent + owner-frozen pin) | K0 |
| **K2** | E2 workflow/meta v2 slots + graph lint G1–G5 (`profiles/__init__.py` pure extension; built-in Profile coexists by v1 absence law) | Medium (non-red-line, but the read-face three-site pin must run) | K0 |
| **K3** | E1 TOML loader + import-profile CLI + candidate-state gate (development file load does not enter recognition); dark proof leg = empty-directory golden digest byte-equal | Medium (backend new modules ×2) | K2 |
| **K4** | E3 wire additive (steps.graph / profile_meta, dark) + **RE-PIN decision point** | Medium (openapi dual-pin) | K2; approval see §10-B |
| **K5** | UI projector + §4c migration list executed point-by-point (P3 acceptance item closed; SuperpowersWorkflow turns into legacy shell) | Low (web, golden not involved) | K4 |
| **K6** | `argus-profile-forge` skill (prompt = schema derivation + TOML template + import guidance) | Low (outside the repo) | K3 (schema finalized) |

Parallel tracks: K2 ∥ impossible (K3 needs K2 slots); K5 design can be drafted in parallel with K4.
**Explicitly not in this case** (anti-scope-creep): runtime schema validator; profile marketplace/signature distribution;
confidence/fit scores; UI theme engine; automatic learning/auto file-changing; `/api/v1/profiles` endpoint.

## 10. OWNER Pending-Approval Registration (Only Truly Undecided Items)

- **A. Legal revisions and design rulings A1–A6** signed item-by-item (§7 proposals A1–A4 + §19 rulings A5–A6;
  namespace note: §7 = contract law, §19 = design ruling, K0 approval scope = all six. This design is entirely predicated on this).
- **B. K4's RE-PIN authorization** (can be given ahead as "sign-then-immediately-RE-PIN" form like the H4 precedent, to avoid inter-knife waiting stalls).
- **C. forge trigger default**: "ask once when zero fit" (recommended) vs "manually triggerable on every development task".
- **D. Built-in superpowers name display**: keep (recommended, §1 table row 1) vs pure signature-ization.
- **E. (REV2.1 added) whether to simplify stability three states to two jumps**: development state kept
  (transitional observation + candidate badge, §5.5) vs candidate→stable direct upgrade.
  **State = still pending approval** (REV2.2.3 neither ruled nor retracted — the body §5.5/S2's "if kept"
  wording depends on this item, must not silently disappear due to revision rotation; REV2.2.4 restores it explicitly per owner's correction).

## 11. Delivery Requirements Reconciliation (brief four.1–7)

1 Complete Specification = §1–§3 + §8 example; 2 Workflow Representation = §3; 3 UI consumption = §4;
4 Client-side generation = §5; 5 Compatibility analysis = §6–§7 (blocker×10 all have a destination: 4 turned into
legal revision proposals, 6 satisfied by the design along the way); 6 Superpowers example = §8 (name/phase/grammar cite all taken from real code
`superpowers.py:88-109,42`, no invented stars); 7 Knife-splitting and migration = §9 (high-risk first + rollback point: K1 revert
is the whole case dark, from K3 with data files the rollback needs to zero out `$ARGUS_DATA/profiles/` together — reversible-step
order note).

*This knife's code diff = 0. Awaiting owner review.*

---

## 12. REV1 Revision Registration (owner brief 12/11 REV1)

| # | Problem | Ruling | Fix method and location | Reason |
|---|---|---|---|---|
| R1 | development file cannot enter recognition → "non-generating run hit" never obtainable (loop) | **REFRAMED** | §5.5 rewrite: Candidate Evaluation attaches to §18 grammar_scoped parallel face (shadow face), Recognition only reads beta/stable (beta is a misrecording, REV2.1-M1 corrects); upgrade = shadow hit + per-item sign | The loop really exists (v0 oversight). The solution uses **existing legal carriage** (§18 already legislated, K1 was already awaiting wiring), zero new extension — grep first discovers a ready engine, conforming to anti-duplication law |
| R2 | verification same thing two names (workflow.verification vs grammar.checks), completion/artifact reference format inconsistent in three places | **TIGHTENED + admitting fault** | Added §3.0 reference discipline (explicit id, `kind:id`, auto-sequential forbidden); §1 table rows 4/5/9 and §3 example, §8 example unified form change; workflow.verification slot **deleted** (consolidated into grammar.checks' id/node extension) | v0's §8 violated its own §1 table — a design document self-contradiction is the number-one poison source in the implementation period; auto-sequential references silently change semantics when adding rows, an old lesson of signature systems |
| R3 | G1-G5 insufficient to judge DAG/parallel/fork-join/retry/rollback legality, termination semantics blank | **TIGHTENED (expansion not rewrite)** | §3 graph laws expanded L1-L9 + termination laws T1-T3: one fork one join, backward edges only retry/rollback and not counted in reachability, branch default unique, gate must have in/out, isolated island = red; declaration does not guarantee convergence, completion does not synthesize a single judgment, no-path-to-walk observation face silence | All original five laws are correct but leave seams: parallel without a join pairing law cannot draw a graph; branch without a default law would induce "stuck = failure" inference — T laws hard-code the **honest exit** of each seam first |
| R4 | Model-generated fingerprints have no source/authorization boundary | **TIGHTENED** | Added §5.6 S1-S4: source two classes must be marked (no source = load red — imagined fingerprints have no legal birth path), shadow isolation **structurally** guaranteed by the stability gate (K1 adds a no-identity-leak pin), upgrade per-item sign (row-level authorization chain), form cap follows existing lint | "First block birth, then isolate existence, then per-item authorize" — of the three layers only the first is a new rule, the rest is explaining R1/E4's existing mechanism's law to row level, minimal intervention |
| R5 | Prompt/TOML/lint three contracts have no same-source guarantee | **CONFIRMED + EXTERNALIZED** | §2 single same-source section: sole source = `_ROW_SLOTS` (profiles/__init__.py:85 existing), schema machine-generated by script, prompt generated by schema, equivalence pin pytest leg; schema is a docs asset zero RE-PIN | _ROW_SLOTS is already lint's factual source — a third contract if handwritten is a second source of truth; the generation chain turns "the same contract" from slogan into structure |

**Unchanged list** (original design already established, REV1 not one word changed): six blocks and optional/versioning law, TOML finalized, E1–E4 names and boundaries, view_hints externalization + 11 hard-code point dispositions, naming dual rule + structural signature downgrade, risk ordering K0–K6, do-not-do list, §7 revision proposals A1–A4 full text (design rulings see also §19 A5–A6).
**Extension count**: still = 4 (R2's grammar id slot and R4's source field belong to E2 slot details; R1 is E4 gate's second read branch; R5 is K2's script asset — none adds a new E). This knife's code diff = 0.


## 13. Entry Value Constraints (REV2.2 restructure — presence separated from value_domain)

**Principle**: the legal values of every entry in a profile file are **data, not verbal law**; Argus never
fills values, and the client model never crosses boundaries. All rules live in the §6.1 type system + the
single FIELD_DOMAINS table; this section only fixes the verification order and the error interface.

**13.1 Two independent rule groups (REV2.2 structural reorganization)**:
- **Presence rules** (whether the key is there): `required` missing key = red; `optional` missing key =
  unspecified (legal, UI renders a chip); `conditional-on:<pred>` is decided by the pred field
  (other keys of the same row) — the predicate may only reference this table's field values, never external state.
- **Value_domain rules** (whether the value is legal when the key is there): type → enum values → format
  regex → bounds → ref targets (existence gets its own V3 layer). Only after presence passes do
  value_domain checks run — **the two rule groups are never separated on any single field, but each is single-source**.
- The formal definitions of types and nesting structure are in the §6.1 type-system table (the original REV2.1 "four-tuple" merged in:
  type∈nine primitives; requiredness→presence; values/bounds/format/ref-targets
  →value_domain; plane unchanged).

**13.2 unknown semantics (unchanged)**: three states — required missing = red; optional absent =
unspecified (legal); specific enum fields (the requiredness family) include an explicit `unknown` inside their value set.
**Forbidden**: empty string/empty list/null to express unknown; the correct action when the model cannot decide = **omit the entire key**.

**13.3 Generator contract, three sentences (unchanged + one added)**: the forge prompt is generated from the schema and automatically carries
value domains; out-of-bounds is rejected at load time, the error echoes the legal value set; **(REV2.2 addition) the loader's internal rules
must be read from FIELD_DOMAINS — if the value-domain strings of validate()/schema/prompt are
not same-source, equivalence-pin legs (b)(c) go red**.

**13.4 Example three views (three projections of the same FIELD_DOMAINS entry — the carries structure identical in all three places)**:
```python
# source (FIELD_DOMAINS entry)
"workflow.artifacts": {
  "id":            {"type": "str",  "presence": "required", "format": KEBAB, "plane": "S"},
  "node":          {"type": "ref",  "presence": "optional", "targets": ["node"], "plane": "S"},
  "requiredness":  {"type": "enum", "presence": "required", "values": ["required","optional","conditional","unknown"], "plane": "S"},
  "condition_ref": {"type": "ref",  "presence": "conditional-on: requiredness=conditional", "targets": ["check","quality","node"], "plane": "S"},
  "carries":       {"type": "table","presence": "required", "fields": {
      "kind": {"type": "enum", "presence": "required", "values": ["path","line","script","check","claim","event"]},
      "ref":  {"type": "str",  "presence": "required", "format": "slot chosen by kind: row kinds=KEBAB and this id exists in that kind's slot; event=KEBAB artifact type name"}},
      "plane": "S"},
  "purpose":       {"type": "prose","presence": "optional", "max_len": 200, "plane": "D"},
}
```
```toml
# TOML face (verbatim isomorphic with the §8 example and the §3.5 definition)
[[workflow.artifacts]]
id = "plan-doc"
requiredness = "conditional"
condition_ref = "node:setup"
carries = { kind = "path", ref = "sdd-plan-root" }
```
```json
{"$comment": "JSON Schema face — the mechanical projection of the entry above by gen_profile_schema.py (not hand-written)",
 "workflow.artifacts": {"items": {"properties": {
   "id": {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"},
   "node": {"type": "string", "pattern": "^node:[a-z][a-z0-9-]*$"},
   "requiredness": {"enum": ["required","optional","conditional","unknown"]},
   "condition_ref": {"type": "string", "pattern": "^(check|quality|node):[a-z][a-z0-9-]*$"},
   "carries": {"type": "object", "properties": {
       "kind": {"enum": ["path","line","script","check","claim","event"]},
       "ref":  {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"}},
     "required": ["kind","ref"], "additionalProperties": false},
   "purpose": {"type": "string", "maxLength": 200}},
 "required": ["id","requiredness","carries"], "additionalProperties": false}}}
```
(existence checking (the ref target row exists) exceeds JSON Schema's expressive power; it lives in the V3 layer —
schema governs form, the loader governs meaning; this is the §2 primitive "JSON Schema is not a runtime
validator", untouched.)

**Verification order (the load door)**: V1 type + presence → V2 value_domain (enum/format/
bounds) → V3 ref existence + §3.0 matrix (checked only after the whole file is scanned; errors include the suggested set) →
V4 graph laws L1–L9 + L7′ + T laws → V5 plane discipline (D-plane text showing up in S logic = red;
the only exception conformance.provenance is registered) → V6 authorization gate (non-candidate files, item by item
proof[]∨reviewed_by, S6). Only after all six layers pass does the file enter the registry; any layer red = the whole file rejected,
**no partial acceptance**.

## 14. REV2 Revision Register (owner brief 12/11 REV2)

| # | Problem | Ruling | Location | Reason | VERIFIED/INFERRED |
|---|---|---|---|---|---|
| N1 | §8 example did not fully pass L1-L9/T1-T3; "same layer" and gate structure ambiguous | **TIGHTENED** (change example not lower law: review changed to gate = verdict was always a decision point) | §3 L4/L6 rewrite; §8 full rebuild + self-check list | Graph law is contract, example is homework — when the two conflict always change the homework | VERIFIED (superpowers WORKFLOW:88-109 real names) |
| N2 | source/cite/reviewed_by three fields have no unified form; hand-ported files would be forced into an exception | **TIGHTENED** | §5.6 S1 three-field combined force + S5 backfill migration | Backfill = stating a fact (port indeed by human chose regex), exception = law has a hole — choose the former, rules keep zero exceptions | VERIFIED (superpowers.py:12-18 port source ready and usable) |
| N3 | REV1 "candidate attaches to §18 parallel face" through code actual inspection **falsified**: that face does not read fingerprints, the fingerprint face has no bridge connected, rendering fingerprint hits steps on the §18 red line | **REFRAMED** | §5.5 rewrite: carriage changed to offline `profile-evaluate` tool (E1 family), product face fully blind to candidate | A claim overturned by code is retracted — shadow evidence's legal effect comes from a sign-off-able report file, not from runtime rendering; stricter than REV1 and fewer assumptions | VERIFIED: steps.py:1465-1471 closed-plane, test_extensibility_fake_runtime.py:178-181 roster, §21.3 bridge not connected; grammar_scoped branch not wired = migration §7(a) recorded |
| N4 | artifact identification and check/file/non-file product relationship undefined | **TIGHTENED** | New §3.5: carries six-value closed = grammar five families + artifact event, zero new syntax source | Unify the reference name of "expectation", not the source of "evidence" — existence ≠ qualification, production ≠ execution order two lines hard-coded | VERIFIED (_ROW_SLOTS:90-96 five slots, events.py:44) |
| N5 | `_ROW_SLOTS` insufficient to generate a complete schema (three blocks absent, enum/type scattered, regex in a second table) — REV1 same-source claim too strong | **REFRAMED** | §2 R5 section changed to FIELD_DOMAINS single-source design; _ROW_SLOTS/_REGEX_SLOTS demoted to its derived views | Cannot claim single source while relying on reading code in four places to piece together a schema; the new table makes the claim "true because it is a table" | VERIFIED: profiles/__init__.py:85-114 actual read + validate() :277-325 scalar field scattered check |
| — | two.1–7 Entry Value Constraints | **ADDED (new section 13)** | value-domain four-tuple/three-state unknown/generator feedback interface/six-layer validation order | All seven requirements folded into existing E1/E2 carriage (FIELD_DOMAINS is precisely the common value-domain source the 7th clause wants), no new extension | Design inference (pending K2 verification) |

**Extension count**: 4→4 (N1-N5 all within E1/E2 boundaries; profile-evaluate is the 2nd piece of the E1 tool family).
**Architecture unmoved**: six blocks, TOML, EXTERNALIZE, K0-K6 knife order (K3 changed one cell description: load gate adds V1-V6 order). Code diff = 0, did not touch RE-PIN, did not enter K0.

---

## 15. REV2.1 Revision Registration (owner brief 12/11 REV2.1, final round)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| M1 | §5.5 retains REV1 "attaches to §18 parallel face/UI candidate card" fighting the offline plan in the same file; beta is a nonexistent vocabulary value | **CLEANED** | §5.5 residual block deleted; three-stage unified flow; **beta→{candidate,development,stable} full-text correction** | VERIFIED: STABILITIES physical three values profiles/__init__.py:74-80 (the previous two rounds' "beta" is a misrecording, this knife owns it) |
| M2 | FIELD_DOMAINS generation chain has no body text; roster not listed | **ADDED** | New §6.1: chain diagram + six-block per-field table + downstream handwritten-definition ban (K2 grep pin) | roster per-field source = code reality (:85-114/:74-80/evidence_grammar:160-186) or marked design addition |
| M3 | carries three places three forms (string/dot/inline table) | **UNIFIED** | Sole inline-table form §3.5; §13.4 synchronized; §8 is the proof | Design cleanup |
| M4 | requirements slot and node.requiredness dual source; condition_ref value domain undefined; schema lacks example field | **TIGHTENED** | requirements slot **deprecated**→L7'; condition_ref∈{check,quality,node}:id (node meaning = that node has an instance observed, binary); §6.1 roster is the formal superset, example fields all in the table | VERIFIED (dual source = discovered by actual run) + design finalized |
| M5 | Example only has manual self-check | **REPLACED BY MACHINE PROOF** | §8 = generator-produced real file, `validate_example.py` **tomllib parse + 134 checks PASS**; actual run caught two syntax errors on the spot (header same-line inline key illegal; cut-point problem) | VERIFIED (this knife's execution output is in gates) |
| M6 | S5 "continue using the overall ruling sentence" = passing off batch approval as per-item authorization | **REFRAMED** | S5 rewrite + **S6 per-item evidence law**: each non-candidate fingerprint needs row-level proof[] or per-item reviewed_by, missing = refuse upgrade; superpowers row-level evidence actual-inspected to exist (port annotation + GOLDEN.sha256, VERIFIED); kanban if unavailable→demote to development, does not occupy stable | VERIFIED: superpowers.py:12-13,42,67 + docs/evidence/v010-m2/ |

**Architecture zero change** (six blocks/TOML/E1-E4/K order unmoved), **extension still = 4** (S6 and L7' are rule tightening; §6.1 is E2's body text). Code diff = 0, no RE-PIN, does not enter K0.

---

## 16. REV2.2 Revision Registration (owner brief 12/11 REV2.2, design-only)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| P1 | §2 still writes "schema generated from `_ROW_SLOTS` + slot-type annotations" — fighting §6.1 FIELD_DOMAINS single-source chain in the same file | **CLEANED** | §2 generation chain changed to "lint/schema/prompt sole input = FIELD_DOMAINS"; equivalence pin finalized three legs (a)(b)(c) | Text contradiction actual inspection (REV2.1 residual) |
| P2 | presence and value_domain mixed in the "four-tuple"; types have no formal definition | **RESTRUCTURED** | §13 restructure: type system 9 primitives (str/regex/int/bool/enum/ref/prose/list/table) + presence three modifiers (required/optional/conditional-on) + value-domain check only runs when key present; nesting specification block>slot>row>field | Design finalized (roster all fields rearranged accordingly) |
| P3 | Reference kind missing line/script/fingerprint; branch/artifact conditions and general references have no distinction | **COMPLETED** | §3.0 reference matrix: kind closed set 10 values; `edge` **removed** from the referencable set; condition algebra unified condition_ref∈{check,quality,node} (branch and artifact conditional shared); completion/enforcement/carriage each slot value domain listed item-by-item | Design finalized + VERIFIED (events.py KINDS nine values, ArtifactPayload.kind not an enum) |
| P4 | S1 writes "non-candidate required reviewed_by" contradicting S6 "proof∨reviewed_by"; S2/S3 retain "shadow face" | **UNIFIED** | S1 changed to choose-one-of-two + error names missing-evidence rows; S2 "shadow face" term voided (candidate = offline evaluation, development = transitional badge); S3 per-item shows proof/reviewed_by satisfaction form; roster/example synchronized (fp +id +proof[]) | Text contradiction actual inspection + VERIFIED (superpowers wire golden row-level evidence on file) |
| P5 | carries three views not isomorphic (13.4 JSON face still oneOf handwritten form) | **UNIFIED** | Three views all identical `{kind, ref}`; JSON face changed to **machine projection example** (type:object/required/pattern — generated from table, not handwritten) | Design finalized (§13.4 rewrite) |
| P6 | "134 checks" is only example self-check — rules have no must-fail coverage | **UPGRADED** | Rule coverage instrument: positive example 0 violations + 21 negative examples (one variant per rule) **21/21 caught**; coverage matrix is the gates output | VERIFIED (this knife actual run) |
| P7 | Step carriage location not ruled (§1 row3 says skill_steps, roster says nodes — two sources in same file) | **ADJUDICATED** | **Step formal declaration carriage = workflow.nodes[kind=task]** (+purpose ≤300 D, +done_when[] refs); input/output = edges and artifacts' reverse keys, no fields; skill_steps = v1 legacy slot forbidden mixed writing; observation face StepLayer not one word changed | Design ruling + VERIFIED (StepLayer fields actual-inspected step_id/title/status/evidence/observable) |
| P8 | edge id necessity not ruled; referencable row id required-or-not scattered | **ADJUDICATED** | edge **gets no id** (sole legitimate reason = not a reference target — REV2.2.3 correction: the previous "(from,on) unique identifier" is an erroneous claim, that pair is not unique); all referencable slots (fingerprints/grammar five rows/nodes/artifacts/quality) in v2 files **id required**, pointing to a row without id = red; v1 code form `slot[index]` (pins) limited to v1 files (whether roles can be referenced = undecided→REV2.2.1-Q5 ruling: no) | Design ruling + VERIFIED (code rows have no id field, pins use slot[index] form) |

**Correction registration (honesty column)**: REV2.1 roster claimed checks.check closed six values — actual inspection of code reality
shows only {build,lint,test} three values and not a loader enum (open naming domain). REV2.2 re-rules:
`check` = a **name** field with format closure (kebab) + cite required, not impersonating an enum (issue 6 "must not
reference an unlisted external vocabulary"'s correct solution is **to faithfully declare openness**, not to forge closure).
tool/event-ref likewise by format closure.

Architecture six blocks/TOML/E1–E4 unmoved; extension count still 4; code diff 0; no RE-PIN; does not enter K0.

---

## 17. REV2.2.1 Revision Registration (owner brief 12/11 REV2.2.1, consistency closure)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| Q1 | presence's conditional-on only allows row-local predicates, but fp.reviewed_by/edges.on depend on cross-row state | **SPLIT** | presence = pure row-local (schema can project); cross-row/cross-file conditions absorbed into **RC1–RC4 relational table** (§6.1), roster references by RC-n; §13.1 synchronized | Design contradiction actual inspection (§1–§16 full-check product) |
| Q2 | edges.from/to declare ref(node) but write bare names, colliding with §3.0 kind:id grammar | **ADJUDICATED** | New primitive **node-name** (bare-name pointer, existence = L1.name): edge endpoints/artifact.node/checks.node/emphasize all changed to this type; `node:` prefix only allowed to live in condition_ref. Pointer/reference dichotomy enters §3.0 | Actual inspection: roster says ref, example writes bare name, instrument checks `^node:` — three places three contradictory laws |
| Q3 | nodes.requiredness=conditional points to "condition_ref inside done_when" — that field does not exist | **FIXED** | node adds formal field `condition_ref` (targets={check,quality,node}; RC4 bidirectional law); done_when returns to its duty (completion condition, not existence condition) | Empty reference actual inspection |
| Q4 | §13.4 carries ref=sdd-plan-root and §8 row id plan-doc are not the same body; schema/loader division ambiguous | **UNIFIED** | Change ref="plan-doc"; 13.4 tail section precise division: Schema = form (single-field + row-local), Loader V3 = meaning (existence + matrix + RC + graph laws) | Text inconsistency actual inspection |
| Q5 | Whether roles is a reference target not ruled | **CLOSED** | roles is not a reference target: kind set has no role, no id field, role name unique within slot; attempting to reference a role = V3 red | Design ruling (no field in the whole file references role; lane_by=role is a rendering strategy) |
| Q6 | Rule coverage has false positives (RC2 negative example actually topped by L6.out) | **CLOSED** | Coverage instrument rewritten to 26 rule ids × (positive construction + must-fail variant), **46 negative examples all caught**; matrix output enters gates; during the process the instrument itself was caught with two defects (RC2 dead condition, allidx key inversion) — faithfully registered | VERIFIED (this knife actual run: POS 0 + COVERAGE all green) |

**§1–§16 full-text consistency recheck record (this knife)**: kind:id/bare-name mixed writing 9 places finalized (Q2);
presence cross-row claims 3 places absorbed into RC (Q1); §13.4↔§8 same body (Q4); "shadow face" re-scan = 0;
beta re-scan = 0; requirements re-scan = only the deprecation registration clause remains; emphasize/checks.node types
consistent with instrument; §16-P8 outstanding note (Q5). Architecture unmoved, extension still 4, code diff 0, no RE-PIN,
does not enter K0.

---

## 18. REV2.2.2 Revision Registration (owner brief 12/11 REV2.2.2)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| R1 | node-name has no formal value domain; §13.4 JSON face still projects the `^node:` prefix form | **FIXED** | node-name = word form NAME64 (dynamic target set, existence law L1.name lives in loader); JSON face bare form pattern; whole-file id field unified NAME64 | Type definition completed |
| R2 | fp.reviewed_by/proof use "conditional-on cross-file" to describe presence — RC1 also governs the same thing (dual source) | **UNIFIED** | Both fields' presence = **optional** (if key present then ≥1 item + format law); existence obligation **only RC1 executes**; S6 notes the execution point; presence table no longer has cross-file claims | Contract contradiction actual inspection (REV2.2.1-Q1 closure not-clean place) |
| R3 | conditional-on's schema projection is only oral law, no real product | **REALIZED** | `gen_schema_preview.py`→`profile-spec-v1-preview.json` (draft 2020-12, if/then projection row-local conditional-on; x-loader-only declares RC/L do not enter the form layer) + **jsonschema library live-repo self-test PASS**. Self-test caught two presence drifts on the spot (workflow.version/grammar.version example absent) — roster claimed required but both example and instrument missed: instrument adds `grammar.version` etc. four blocks' presence checks, example adds fields | VERIFIED (this knife actual-run output) |
| R4 | Empty list uniformly red (§2) directly fights example pins=[]; EMPTY-OK has no table | **TABLED** | §2 empty-list slot ruling table (EMPTY-OK: fingerprints/grammar five slots/pins/counterexamples/view_hints family; empty forbidden: applicability/groups/approved_by/proof/reviewed_by/done_when/check_ref/tools/requires); instrument V2.empty + negative example; example empty list changed to absence | Text self-contradiction actual inspection |
| R5 | str/proof[]/approved_by[]/emphasize[]/table[str→str] value domains not clean | **CLOSED** | proof = mechanical reference closed four forms (file:/sha256:/git:/event:); approved_by = `^YYYY-MM-DD: text` form; emphasize = NAME64 bare form + existence; labels = **v2 file forbidden to show** (V1.legacy-key); all id = NAME64 | Value domain closed (false openness = false honesty, all closed or faithfully marked dynamic set) |
| R6 | Multi-outgoing/skip/parallel semantics blank — UI forced to guess "are the two edges run-together or either-or" | **LEGISLATED** | New law **L10 outgoing-edge form** (four forms: single sequential/all branch/skip diamond/terminal) + **T4 semantics table** (skipped = rendering word, synthesized-derived from optional + successor confirmation, zero model zero new state field); instrument L10 check + target-only negative example; positive example plan→(setup?)→implement i.e. the legal diamond form | Design blank completed (flowchart unambiguity principle) |
| R7 | §2/§3/§6.1/§8/§13 contract consistency recheck | **AUDITED** | Mixed-writing source scan zero (emphasize/endpoint bare form unified); §13.4 = real-product excerpt; nine laws→ten laws + T4 full-text reference synchronized; §5.5/§5.6/§16/§17 clauses and new table no-conflict recheck | This knife full-text re-read (not just new sections) |

**Coverage honesty registration**: this knife's negative examples from 46→56, but **the increase is not the point** — the point is target-only
audit (each rule one negative example "only catches this one")root out REV2.2.1's 4 false-positive negative examples (L1.uniq/L2/
L5/L6.out variants actually caught first by L7/RC2/L10) — all already transformed into single-rule-hit forms.
Total rules 26→29 (V2.empty/V1.legacy-key/L10). Architecture unmoved, extension still 4,
code diff 0, no RE-PIN, does not enter K0.

---

## 19. REV2.2.3 Revision Registration (owner brief 12/11 REV2.2.3)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| A1 | EventKind/ArtifactKind two terms mixed; carries.event reference target three places three accounts | **SPLIT** | §3.0/§3.5/§6.1 finalized: EventKind = nine-value closed (only lives in fp.event_scope, events.py:36-46 in-code); ArtifactKind = payload.kind product type name (**open set + ID format**, openapi actual inspection no enum — faithfully mark open); `event:` **removed** from the reference kind space (carries' event branch governed by its own table rule, does not open a second path) | VERIFIED (code actual inspection) |
| A2 | "(from,on) unique identifier" is an erroneous claim (two pass edges of the same gate are a counterexample) | **RETRACTED** | edge's sole legitimate reason for no id = not a reference target; two places' original text corrected and retraction registered | This knife's counter-evidence construction |
| A3 | `stated = "unspecified"` has no Schema carriage (roster has no field, cannot be projected) = oral law | **DELETED** | unspecified sole form = key absent; §2 finalized | Contract-implementation gap actual inspection |
| A4 | §13.4 if/then claims to be able to prevent, actual test **three probes all do not prevent** | **FIXED + LESSON** | Two-layer root cause: generator double-nesting bug; jsonschema `if` is **vacuously true** for a key-missing object (fix: if must carry required:[trigger]). must-reject three probes enter self-test: branch/node/artifact all REJECTED. **Lesson**: REV2.2.2's "jsonschema PASS" only verified positive examples, the form-layer's prevention was never proven — PASS count ≠ contract review, this knife's delivery standard changed to "every must-reject has actual-run output" | VERIFIED (this knife actual run, pre-fix NOT CAUGHT recorded) |
| A5 | L10 skip diamond only wrote "through exactly one optional intermediate node" — m's in/out edges, chaining, gate/fork/join, bypass markers all undefined | **COMPLETE** | Local topology finalized (§3 L10(c) note): D(u,m,t) five-tuple conditions + six red-form enumerations; instrument implements complete discrimination + new negative examples ×3 (m multi-outgoing/chaining m2/m is gate) all target-only. **Concomitantly revokes RC2.fail**: L6 explicitly fail set ≥0, "gate must have fail edge" was my earlier private tightening — total rules 29→28, faithfully registered | Design blank completed + over-law self-check retraction |
| A6 | Format claims scattered (kebab/NAME64/`^[a-z]…`/≤512 each written separately) | **ALIASED** | §6.1 format alias table 11 aliases (ID/REF/RE/TOOLNAME/FAMILY/PROOFREF/DPROSE/PROSE(n)/PATHIDX/TESTID/ENUM); roster all fields changed to aliases; nested field recursive reference format finalized | Contract style unified (machine-check friendly) |

**Five rechecks (owner-designated)**:
- §2/§3/§6.1/§8/§13: carries.event reference, unspecified form, format aliases, version presence, EMPTY-OK — five places cross-compared consistent (after A1/A3/A6 landing re-scan: `event:` appearing as a ref 0 times, `stated` 0 times, bare regex inside roster 0 places).
- Reference kind target value domain: 9 kinds each have a unique value-domain definition (row slot/constant set), no field is governed by two rules at once.
- Referencable row id: fingerprints/grammar five rows/nodes/artifacts/quality required id all present (instrument V2.format × all slots); edge/roles faithfully not references.
- Empty set: EMPTY-OK table ↔ schema minItems ↔ instrument V2.empty three per-slot consistent (comparison record in coverage-matrix footnote).
- target-only: 57 negative examples each rule at least one "only hits this rule"; A4/A5 new negative examples are all single-shot.

Architecture unmoved, extension still 4, code diff 0, no RE-PIN, does not enter K0.

---

## 20. REV2.2.4 Revision Registration (owner brief 12/11 REV2.2.4, three-point fixed corrections)

| # | Problem | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| B1 | K0 approval scope stays at A1–A4, §19 rulings A5/A6 float outside the approval chain | **UNIFIED** | §9-K0, §10-A, §11 unchanged list three places synchronized A1–A6; and note the two A namespaces (§7 = contract law/§19 = design ruling), K0 = all six | Scope loophole actual inspection |
| B2 | §13.4 body excerpt still the broken version `properties.properties` (real product REV2.2.3 already fixed, body did not follow-regenerate — "file right ≠ text right") | **FIXED** | Excerpt changed to machine re-extract from the corrected preview: three `if` places all `properties+required:[trigger-field]`; against the real file must-reject three probes REJECTED (Schema body prevention, Loader not the sole defense line); generator annotation finalized projection rule | VERIFIED (this knife actual-run output) |
| B3 | Pending item E (stability three states) did not get a state account in the REV2.2.3 body review | **RESTORED + state-marked** | §10-E explicitly "still pending approval" (not ruled not retracted; §5.5/S2 "if kept" wording depends on this item); establish convention: pending items only allowed to change state, not allowed to silently disappear | owner correction + text check (E clause text was originally there, what was missing was the state marker) |

Scope: three-point fixed + this registration, no other changes. Architecture unmoved, extension 4, code diff 0, no RE-PIN, does not enter K0.

---

## 16. REV2.2 revision register (owner brief 12/11 REV2.2, design-only)

| # | Issue | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| P1 | §2 still wrote "schema generated from `_ROW_SLOTS` + slot-type annotations" — fighting the §6.1 FIELD_DOMAINS single-source chain in the same file | **CLEANED** | §2 generation chain changed to "lint/schema/prompt sole input = FIELD_DOMAINS"; equivalence-pin finalized three legs (a)(b)(c) | text-contradiction live check (REV2.1 residual) |
| P2 | presence and value_domain mixed inside the "four-tuple"; types have no formal definition | **RESTRUCTURED** | §13 restructured: type system 9 primitives (str/regex/int/bool/enum/ref/prose/list/table) + presence three modifiers (required/optional/conditional-on) + value-domain checks run only when the key is present; nesting spec block>slot>row>field | design settled (roster all fields reordered accordingly) |
| P3 | reference kinds missing line/script/fingerprint; branch/artifact conditions indistinguishable from general references | **COMPLETED** | §3.0 reference matrix: kind closed set 10 values; `edge` **removed** from the referenceable set; condition algebra unified condition_ref∈{check,quality,node} (branch and artifact conditional share it); completion/enforcement/carriage slot value-domains listed per row | design settled + VERIFIED (events.py KINDS nine values, ArtifactPayload.kind non-enum) |
| P4 | S1 wrote "non-candidate must have reviewed_by" contradicting S6 "proof∨reviewed_by"; S2/S3 residual "shadow plane" | **UNIFIED** | S1 changed to either-or + the error names the missing-evidence row; S2 "shadow plane" term retired (candidate = offline evaluation, development = transitional badge); S3 presents the proof/reviewed_by satisfaction form item by item; roster/example synced (fp +id +proof[]) | text-contradiction live check + VERIFIED (superpowers wire golden line-level evidence on file) |
| P5 | carries three views not isomorphic (13.4 JSON face still the hand-written oneOf form) | **UNIFIED** | all three views identical `{kind, ref}`; JSON face changed to a **mechanical projection example** (type:object/required/pattern — generated from the table, not hand-written) | design settled (§13.4 rewritten) |
| P6 | "134 checks" is only an example self-check — rules have no must-fail coverage | **UPGRADED** | rule-coverage harness: 0 positive violations + 21 negatives (one variant per rule) **21/21 caught**; the coverage matrix is the gates output | VERIFIED (actually run on this blade) |
| P7 | Step carriage location not adjudicated (§1 row3 says skill_steps, roster says nodes — two sources in the same file) | **ADJUDICATED** | **Step officially declared carriage = workflow.nodes[kind=task]** (+purpose ≤300 D, +done_when[] refs); input/output = reverse keys on edges and artifacts, no fields set; skill_steps = v1 legacy slot, mixing forbidden; observation-face StepLayer untouched word-for-word | design ruling + VERIFIED (StepLayer fields live-checked step_id/title/status/evidence/observable) |
| P8 | edge id necessity not adjudicated; whether referenceable-row id is required scattered | **ADJUDICATED** | edge gets **no id** (no reference target; (from,on) unique identifier, L5/L6 already guarantee no intra-group ambiguity); all referenceable slots (fingerprints/grammar five rows/nodes/artifacts/quality/roles? name-is-id) in v2 files **id required**, pointing at an id-less row = red; the v1 code form `slot[index]` (pins) is limited to v1 files | design ruling + VERIFIED (code rows have no id field, pins use the slot[index] form) |

**Correction register (honesty column)**: the REV2.1 roster claimed checks.check is a closed set of six values — the
live code check shows only {build,lint,test} three values and it is not a loader enum (open naming domain).
REV2.2 re-ruling: `check` = a **name** field, format-closed (kebab) + cite required, not impersonating an enum
(the correct solution to issue 6 "must not reference unlisted external vocabularies" is to **truthfully declare
openness**, not to fabricate closure).
tool/event-ref are likewise format-closed.

Architecture six blocks/TOML/E1–E4 unchanged; extension count still 4; code diff 0; no RE-PIN; not entering K0.
