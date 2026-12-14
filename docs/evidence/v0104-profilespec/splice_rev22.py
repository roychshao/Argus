#!/usr/bin/env python3
"""Splice REV2.2 §6.1 and §13 into the design doc (full-section replacement)."""
import pathlib
P = pathlib.Path("/workspace/artifacts/argus/docs/architecture/profile-specification-v1.md")
doc = P.read_text(encoding="utf-8")

SEC61 = '''## 6.1 FIELD_DOMAINS: the sole generation chain and the complete Entry Roster (REV2.2)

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

'''

SEC13 = '''## 13. Entry Value Constraints (REV2.2 restructure — presence separated from value_domain)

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

'''

i0 = doc.index("## 6.1 FIELD_DOMAINS")
i1 = doc.index("## 7. Legal Clauses Requiring OWNER Revision")
doc = doc[:i0] + SEC61 + doc[i1:]
j0 = doc.index("## 13. Entry Value Constraints")
j1 = doc.index("## 14. REV2 Revision Register")
doc = doc[:j0] + SEC13 + doc[j1:]
P.write_text(doc, encoding="utf-8")
print("spliced; lines:", doc.count("\n"))
print("sec61 len:", len(SEC61), "sec13 len:", len(SEC13))
