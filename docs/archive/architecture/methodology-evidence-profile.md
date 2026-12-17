# Methodology Evidence Profile — Contract Specification (formal spec)

> Status: **Design basis (future version)** — this file does not occupy v0.0.9
> scope, no version is scheduled;
> Superordinate law = `docs/adr/0006-identity-observation-inference.md`
> (**Accepted**,
> owner 2026-12-06 six rulings: `docs/instructions/2026-12-06-v009-owner-decisions.txt`);
> Gate clause = `contracts/semantic-pipeline.md` §18 (the clause content has been
> approved into law by ruling 2;
> formalizing the file-header PROPOSED annotation belongs to a subsequent contract
> knife).
> Source: research report §3, §4 (the owner has adopted its backbone). For the
> current-state inventory see
> `docs/architecture/methodology-migration.md`.

## 1. Definition and Positioning

**Methodology Evidence Profile** = the single registration unit for **all
descriptive data** of one methodology in Argus: identity carrier (fingerprint
regex / none), observation grammar
(contract paths, ledger lines, scripts, claims, check rows), workflow descriptors
(phases, skill steps, evidence classes), presentation hints (labels, views,
vocabulary),
consistency pins (pin tests, counterexamples, provenance citations), observation
gate declaration.

One-sentence law: **it is pure data + pure matcher; it makes no judgments, the
judges read it.**

Aligned with three existing laws:

| Existing law | profile's relationship |
|---|---|
| ADR-0002 | profile is the superset container of "fingerprint table + declared value domain" — the identity layer only reads its `identity` section |
| ADR-0003 ruling 1+5 | profile is the belated implementation of "registration anchor for the open-string value domain + presentation profile column" (Q3 main question already ruled = ruling 3 "unified registration unit; blocks modular, optional, independently versioned"; for the residual acceptance-item registration see migration §6 Q3) |
| R15 placement law | profile consolidates the registration data tables scattered across `evidence_grammar.py`/`check_grammars.py`/`superpowers.py` into one per-methodology booklet — "extension seam = one row" is upgraded to "extension = one profile" |

**Not an Agent Card**: the A2A-style self-describing manifest is held by the
observed side, belonging to self-assertion; Argus law (ADR-0002 ruling 5, §15
owner law) stipulates that assertions do not constitute a judgment.
The profile is always **observer-side (this installation) registry data**, same
positioning as the `EVIDENCE_METHODOLOGIES`
seam.

## 2. Carriage Form (shape specification, carrier freedom)

The normative shape is **six optionally-absent YAML-shaped data
sections**; each module is
**independently versioned** (carrying its own `version` integer, the read side
reads leniently according to its own understood version — adding columns does not
bump major, changing meaning must bump major). The implementation carrier is
recommended to first go with pure Python modules
(`argus/profiles/<id>.py`: stdlib-only, zero I/O, zero backend import — the same
discipline as the three existing grammar modules; regex and cite strings would be
ugly in TOML, and pin tests need to
import); `profiles/<id>.toml` + loader is left for the future stage of external
author contributions.

```yaml
# Example shape (illustrates structure only, not any real profile)
meta:
  version: 1
  id: <kebab-string>              # = the registration id in the ADR-0003 value domain
  stability: development|candidate|stable   # OTel three-level marker (research report §2.1)
  display_name: <string>
  labels: {<key>: <string>}
  view_hints: [<string>]          # the legal form of the ADR-0003 ruling-5 presentation-profile column (Q3 already ruled — ruling 3)
identity:
  version: 1
  fingerprints:                   # empty array = fingerprint-free methodology (a legal normal state)
    - pattern: <regex>
      cite: <string>              # legal source (contract section / official docs URL)
      event_scope: <string>
  declared_ok: <bool>             # id ∈ declared value domain (SP-STRONG-02 path)
grammar:
  version: 1
  contract_paths: [{pattern, cite}]        # unlisted path = not recognized
  lines: [{kind, pattern, cite}]           # recognize line forms, do not read minds
  scripts: [{name, invoke_pattern, task_arg?, cite}]
  claims: [{kind, pattern, cite}]          # prose is only a claim (claim-only)
  checks: [{check, tool, pattern, requires_zero_failure}]
workflow:
  version: 1
  phases: {<name>: <desc>}
  phase_order: [<name>]                    # bootstrap/meta are the reserved set
  skill_steps: {<skill>: [{step_id, title, observable, evidence[]}]}
                                           # unnumbered-step cases: stage-direct as-is, no fabrication
  evidence_classes: [<string>]             # closed observation vocabulary (not per-run claims)
conformance:
  version: 1
  pins: [{grammar_row, test_id}]           # each grammar row ↔ each pin test (TCK-style coverage)
  counterexamples: [{rule, test_id}]       # ≥1 near-counterexample per rule
  provenance: <string>                     # verbatim extraction record + drift-check convention
gating:
  version: 1
  observation_gate: identity_scoped|grammar_scoped   # §18 two values, default identity_scoped
```

**All six sections are optional; absence = that plane/that face is closed**
(corresponding to the UI column being entirely absent, not null,
not an empty array — iron law 2). If `meta` is absent then the whole profile has
no id, must not register.

## 3. Negative Space Clauses (Must series, all following existing syntax)

- The profile **MUST NOT** carry any compliance/confidence/intent-inference
  columns
  (inference plane red line, ADR-0002 ruling 3, ADR-0005, ADR-0006 decision 3).
- Any section other than `identity.fingerprints` is **never** an input to the
  `methodology`
  column (grammar hit is not a third type of evidence — ADR-0006 decision 1; the
  red line is double-pinned by contract explicit text +
  `test_contracts` lint, R-9).
- Derived code **MUST** iterate profile rows and source code has zero methodology
  vocabulary (R15 scan pinning stays the same,
  target changed to `argus/profiles/`).
- grammar rows **MUST** be compatible with existing same-family laws: path
  requires contract root (R-2 filename
  collision mitigation), command matching must go through `_mask_shell_text`-style
  grammar view (R-1 costume
  bytes), judgment is based on raw full text, not taking excerpt (§Full-Text,
  R-6).
- A run hitting ≥2 profiles' identity strong carriers → `ambiguous` (C4 law
  copied over, identity
  plane); hitting ≥2 **grammar-only** profiles → two observation columns listed
  side by side,
  both honestly annotated, zero arbitration (§18 co-occurrence law; Q5 already
  ruled = ruling 4, verbatim consistent).
- **Pure matcher**: functions inside profile modules can only be decisive pure
  functions of "bytes/events → hit rows"; any cross-section synthesized judgment
  (e.g. "grammar hit count ≥3 then declare methodology") is a violation of the
  three-plane method.

## 4. Registration and Validation Rules

1. **Registration seam**: `runtimes_registry.RuntimeSpec` adds a sixth slice
   `profile`
   (adapter id → frozen dict); `profiles()` accessor and
   `fingerprints()`/`workflows()` same-style bridging; import-direction lint
   untouched.
   Registration conflict rules carried over (same id different pattern →
   ValueError, shadowing is the birthplace of attribution bugs).
2. **Registration is lint**: structural validation at registration — id kebab and
   globally unique; stability ∈ three values;
   regex can compile; cite non-empty; `gating.observation_gate` ∈ §18 two values;
   every `test_id` in the conformance section must exist at pytest collection
   time (coverage matrix
   missing one row = not ready, refuse registration or mark degraded — details
   left to implementation knife).
3. **Validation is the golden**: any "consolidating existing scattered data into
   profile" refactor, acceptance = RunDetail columns byte-identical before and
   after refactor (golden pin), `classify_recognition` old call-site golden
   carried over.
4. **Degradation matrix**: one test per "section absent" combination — descriptor
   absent → column absent (§11),
   profile absent → two columns in-out together, `grammar_scoped` hit but identity
   unresolved → observation column present
   while `methodology=unrecognized` (§18 new gate's key case).
5. **Out-of-order replay**: event out-of-order input → output byte-identical (§16
   already-pinned property, promoted to profile general rule).
6. **Dual-arm asymmetry registered as-is, not smoothed over** (builder-check #7):
   any newly derived import/live arm difference documented as-is, must not be
   smoothed over by "fixing" the normalizer.

## 5. Relationship with the Existing superpowers Adapter Descriptor (profile-vs-descriptor)

- `argus/adapters/superpowers.py`'s `WORKFLOW` (:127) + `PHASE_ORDER` (:149)
  + `SKILL_STEPS` (:255) + `STAGE_DIRECT_SKILLS` (:450) = today's `workflow`
  section's
  **de facto prototype**: the `RuntimeSpec.workflows` slice feeds `steps()`
  read-time derivation.
- **descriptor ≠ profile**: descriptor only covers the workflow section among the
  six (plus the `fingerprints` slice = one column of the identity section);
  profile is the superset —
  `argus/evidence_grammar.py` full table = grammar section,
  `argus/check_grammars.py`
  = grammar.checks, RULES table's counterexample convention = conformance section,
  §15 gate = gating section, ADR-0003's owed presentation profile = meta section.
- **Migration posture (no new mechanisms)**: Path C (full adapter) after
  profile-ization =
  "one profile with all six sections filled"; superpowers adapter ported into the
  first complete profile
  (byte-identical-behavior golden as acceptance, see migration file).
  During transition the adapter stays as-is continuing to serve (legacy until
  migration completes), the read side connects via a
  **single adaptation point** of "profile priority, descriptor fallback" or
  reverse fallback —
  the adaptation point itself belongs to implementation knife decision, this file
  only pins "no second source of truth may appear".
- **New profile's observation column naming family**: `<profile_id>_evidence`
  (RunDetail optional READ key, additive); superpowers' `sdd_evidence` keeps its
  original name to avoid breaking the contract.
  Presence law carried over verbatim from §15/§18.

## 6. Three Integration Paths and Their Correspondence to Profile Sections (research report §5 adopted)

| Path | Applies to | Which sections to fill | methodology column | Observation column |
|---|---|---|---|---|
| **Path A** declared-only | zero self-carried carrier (e.g. TDD) | meta (+display) | declared only then has value, otherwise `unrecognized` | only general hints level |
| **Path B** grammar-profile | no runtime marker, has file-landing conventions (e.g. Kiro-style SDD, Spec Kit) | meta+grammar (+workflow/conformance optional) +gating=grammar_scoped | same as above (fingerprint empty) | `grammar_scoped`: grammar hit emits the column |
| **Path C** full adapter | has fingerprint carrier (currently the only resident: superpowers) | all six sections filled | fingerprint ∪ declared | identity_scoped (frozen) |

The selection criterion depends on "what carrier that methodology **has**", read
together with this file's §3 red lines: the difference among the three paths is
only "where identity comes from", the observation face shares the same profile
mechanism.

## 7. Red Line Summary (this spec's non-negotiable face)

1. Identity plane zero change: `evidence[].type` two types; comparison tuple
   `(methodology, dev_activity, recognition)`; grammar hit is not a third type.
2. Observation only states, does not evaluate behavior: this file and §18 both
   contain no conformance-judgment wording;
   "claim ≠ verification" on screen (wording law §11/§14 language-agnostic
   carried over).
3. Inference plane permanently closed: before ADR-0005 trigger conditions hold,
   "multi-signal weighting → looks like Y" must not restart.
4. Pure read plane: events/collector/storage DDL/ingest/normalizer zero diff.

## 8. External SDD Data Availability Evaluation — GitHub Spec Kit vs OpenSpec (evaluation required by ruling 6, 2026-12-06)

> Legal status: this section is **input material for the Q6 residual item
> (first-launch decision)**, not a registration action — per §6 selection
> criterion and migration §4.3 "fame does not exchange for coverage", both are
> **not yet registered** here; this section only answers ruling 6's question:
> "which of these has actually obtainable data".
> All structural statements are taken from the following real sources (2026-12-06
> online capture); anything not personally seen is marked UNVERIFIED line by
> line, zero fabrication.

**Source list (all actually captured successfully)**:

| # | URL | Used for |
|---|---|---|
| S1 | https://github.com/github/spec-kit (README) | command family, process table |
| S2 | https://github.github.io/spec-kit/overview/artifacts.html | `.specify/` structure, `.specify/` project criterion, `speckit.<stem>` naming |
| S3 | https://github.com/github/spec-kit/blob/main/spec-driven.md | `specs/NNN-*/` artifact tree, `memory/constitution.md` |
| O1 | https://github.com/Fission-AI/OpenSpec (README) | `openspec/` shape, Requirement/Scenario line syntax |
| O2 | https://github.com/Fission-AI/OpenSpec/tree/main/openspec | dogfood repo actual directory (changes/explorations/initiatives/specs/work/config.yaml) |
| O3 | https://github.com/Fission-AI/OpenSpec/blob/main/openspec/specs/cli-init/spec.md | `openspec init` canonical artifact tree |
| O4 | https://openspec.dev/docs/setup | `openspec/config.yaml`, skills landing points (`.agents/skills/`, `openspec-*`) |
| O5 | https://openspec.dev/docs/installation | `specs/`+`changes/archive/` persistence semantics, `.openspec-target` |
| O6 | https://github.com/Fission-AI/OpenSpec/tree/main/openspec/changes/add-tool-command-surface-capabilities | single change folder actual file list |

### 8.1 GitHub Spec Kit (S1–S3)

**Board data (verified)**:
- `.specify/` directory = the initialization criterion body itself — official
  error string: "not a Spec Kit project: no
  `.specify/` directory found" (S2); substructure: `.specify/templates/overrides/`,
  `.specify/presets/<id>/preset.yml`, `.specify/extensions.yml` (S2).
- Artifact tree: inside `specs/<NNN-feature>/`: `spec.md`, `plan.md`,
  `research.md`,
  `data-model.md`, `contracts/`, `quickstart.md`, `tasks.md` (S3 instance
  `specs/003-chat-system/…`).
- Constitution: `memory/constitution.md` (S3 explicit text).
- Command face: `/speckit-constitution`, `/speckit-specify`, `/speckit-plan`,
  `/speckit-tasks`, `/speckit-implement`, `/speckit-converge` (S1); artefact
  id spelling `speckit.<stem>` and skill path
  `.github/skills/speckit-specify/SKILL.md`
  (S2) — **both separators (`-` and `.`) appear in official sources**, grammar
  rows must pin the actually observed variants, must not merge-infer.
- `specify` CLI (`specify extension search` etc., S1).

**git collectability**: all are in-repo plain text files + paths — written within
a run they enter the event stream, collectable.
**Decisive identity carrier**: `.specify/` path existence (official self-proving
criterion) and `speckit` command
token are both highly decisive; declared_ok is also true (Path B + declarable).
**Line-level syntax**: templates content (checklist line forms etc.)
**UNVERIFIED** — this knife did not capture
`templates/` body text, so line syntax can only be supported by official docs'
quoted fragments.
**Observation floor**: constitution/specs files are often created outside the
run — subject to §7(c) (migration)
in-run write restriction, same as above not counted as visible.

**Profile block sketch (illustrative only, not registration)**:

| Section | Rows |
|---|---|
| meta | id `spec-kit`; display_name "GitHub Spec Kit"; stability development |
| identity | fingerprints: path `(^\|/)\.specify/` (cite S2) + command token `speckit[-.](constitution\|specify\|plan\|tasks\|implement\|analyze\|converge)` (cite S1/S2, spelling variants listed side by side as-is); declared_ok true |
| grammar | contract_paths: `specs/\d{3}-[\w-]+/(spec\|plan\|research\|data-model\|quickstart\|tasks)\.md`, `…/contracts/`, `memory/constitution\.md` (all cite S3; R-2 mitigation: must co-load with `.specify/` in same run or path contains `specs/\d{3}-` numbered root); checks: UNVERIFIED (template-level line syntax not personally seen) |
| workflow | phases listed as-is per S1 command family (README self-notes "independent entry points, not mandatory phases" — `phase_order` must not write them as mandatory sequence); skill_steps not applicable → as-is stage-direct, no fabrication |
| gating | observation_gate: grammar_scoped (ruling 2) |

### 8.2 OpenSpec (O1–O6)

**Board data (verified)**:
- The `openspec init` canonical artifact tree (O3, OpenSpec's own spec file
  verbatim):
  `openspec/├── config.yaml ├── specs/ └── changes/ └── archive/`.
- Each change = one folder `openspec/changes/<kebab-id>/`; one actually captured
  example
  (O6) contains `proposal.md`, `tasks.md`, `openspec.yaml`; README (O1) claims in
  prose
  "proposal, specs, design, and tasks" — among them `design.md` is
  **not observed** in that example folder, marked UNVERIFIED (and per §3 layering
  law, README prose itself is only claim-only carriage for Argus).
- Capability spec: `openspec/specs/<capability>/spec.md` (O2 directory listing +
  O3 real file).
- Line syntax decisiveness extremely high (O1/O3 dual-source personally seen):
  `### Requirement: <name>`,
  `#### Scenario: <name>`, `- **WHEN** …`/`- **THEN** …`, body-text literal
  `SHALL`.
- Tool-face markers (O4/O5): project-level skills `.agents/skills/openspec-*` +
  `.openspec-target` + tool folder links (e.g. `.claude/skills/`); legacy residue
  `AGENTS.md`/`CLAUDE.md` marker blocks and `openspec/project.md` (O4 migration
  section).
- CLI token: `openspec` (O3/O4/O5 throughout).

**git collectability**: same as Spec Kit — pure Markdown/YAML into repo;
machine-level skills
(`~/.agents/skills/`) are outside repo, Argus both arms cannot observe (registered
as residual face, not smoothed over).
**Decisive identity carrier**: `openspec/config.yaml` path (init must produce,
O3/O4) and `openspec.yaml`
inside change folder (O6 personally seen) are strong path fingerprints;
`openspec` command token next
(prose collision risk → must land on command carriage, via
`_mask_shell_text`-style grammar view, §3).
**Observation floor**: same as §7(c) — an `openspec/` tree existing before the run
is invisible to the event stream.

**Profile block sketch (illustrative only, not registration)**:

| Section | Rows |
|---|---|
| meta | id `openspec`; display_name "OpenSpec"; stability development |
| identity | fingerprints: path `(^\|/)openspec/(config\.yaml\|changes/\|specs/)` (cite O3/O6); declared_ok true |
| grammar | scripts: command token `\bopenspec\b` (cite O3–O5); contract_paths: `openspec/config\.yaml`, `openspec/(specs/[\w-]+/)?spec\.md` form (per O2/O3 as-is: `specs/<capability>/spec.md`), `openspec/changes/[^/]+/(proposal\.md\|tasks\.md\|openspec\.yaml)` (cite O6), `openspec/changes/archive/` (cite O5), `.openspec-target` (cite O5); lines: `^### Requirement: `, `^#### Scenario: `, `^## (ADDED\|MODIFIED\|REMOVED) Requirements` (among the latter three delta words only `ADDED` personally seen in O1, MODIFIED/REMOVED variants marked UNVERIFIED), `^\- \*\*(WHEN\|THEN)\*\*` (cite O1/O3); claims: README/plan prose rows → claim-only layering |
| workflow | phases: `propose (create change) → apply → archive` (cite O4 "creation, apply, and archive" + O5 archive directory); skill_steps not applicable → stage-direct, no fabrication |
| conformance | pins: each lines row pinned with one verbatim golden (source file + URL into cite) |
| gating | observation_gate: grammar_scoped (ruling 2) |

### 8.3 Comparison Conclusion (for Q6 decision, not self-ruled)

| Dimension | Spec Kit | OpenSpec |
|---|---|---|
| On-board decisive marker | strong (`.specify/` official criterion, S2) | strong (`openspec/config.yaml` + `openspec.yaml` inside change, O3/O6) |
| Line-level syntax density | weak–medium (line syntax UNVERIFIED, only path/command strong) | **strong** (Requirement/Scenario/WHEN/THEN line forms dual-source personally seen, O1/O3) |
| Command-level syntax | strong (`speckit-*` family, but spelling variants await actual measurement) | medium (single `openspec` token, high prose-collision risk → must use command carriage) |
| In-run observation hit rate | limited by §7(c) (init artifacts mostly outside run) | same; but change files (proposal/tasks) more likely rewritten in apply run (archive action itself is in-run file moving) |
| git collectability | all plain text, yes | all plain text, yes |
| Official citability (cite quality) | high (docs site file-by-file) | high (dogfood repo + docs dual source) |

**Evaluation verdict** (per ruling 6 "do not fabricate evidence" + §4.3
fame-does-not-exchange-for-coverage): both
"have actually obtainable data", both have Path B registration qualification; on
the **line-level decisive syntax**
dimension, OpenSpec's evidence density is clearly higher (the same bytes can be
pinned on both path + line axes); Spec Kit's
strong axes are on the path/command axes. **The first-launch decision still
belongs to the owner** (Q6 residual):
whichever's carrier is observed first in real workflows registers first — this
section only supplies material, does not rank registration order. Every UNVERIFIED
row in both sketches must, in the implementation knife, first have cite
supplemented with actual bytes from the owner workflow before going live.

## 9. Plane Attribution Law (owner ruled 12/07)

"Is this a test execution" belongs to the **Activity plane's global vocabulary**
(language/framework axis), **not** the Methodology plane — a methodology profile
**must not** carry a test-runner identification table, otherwise observation and
tech stack become mutually bound (the same pytest fact must be synonymous under
all methodologies). The profile may only **reference** global grammar rows through
`conformance.pins`; it may not copy or override their identification semantics.
The global table itself keeps expanding (the more languages/frameworks the
better); expansion lives in the `check_grammars` registration family (R15 law
carried over).

> **INVENTORY (M8, 12/07 expansion)**:
> `argus/check_grammars.CHECK_SUMMARY_GRAMMARS`
> = **19 rows** (R15(2) starter 7 rows + M8 cite-verified 12 rows: rspec,
> phpunit,
> dotnet, maven-surefire, gradle, gtest, ctest, prove, mix, unittest, nose2,
> mocha). Since M8 every row must carry `cite` (official doc URL + capture date)
> — **a runner whose output format cannot be cited does not go live** (an honest
> gap beats fabricated syntax); each runner's three-piece pin set (positive
> cite / false-green zero-test negative / costume near-miss negative) lives in
> `tests/test_v010_m8_runners.py` + R15(3) parameterized pins; citation-quality
> board = `docs/evidence/v010-m8/JOURNAL.md`.
