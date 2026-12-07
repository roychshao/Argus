"""argus/profiles/hermes_kanban.py — the HERMES KANBAN Methodology Evidence
Profile (v0.0.11 K1; the second full profile, Path C data half).

Six blocks, every row cited to REAL corpus (contracts §21, the vocabulary
finalization owned by this knife). Provenance per block:

* identity      <- the Hermes kanban tool contract: mutating tool names of
                   ``tools/kanban_tools_schemas.py`` (VERIFIED@hermes-src
                   git.14c58b59 probe 2026-12-07, file roster :47-551).
                   Q2 (owner ruling 12/07, v0.0.11 design §8): ONLY
                   mutating calls carry methodology identity — read-only
                   ``kanban_list`` / ``kanban_show`` / ``kanban_attachments``
                   are ABSENT from the pattern ("checked the board ≠ uses
                   the kanban methodology", design §4(c)).
                   ``event_scope: "tool_call"`` marks the runtime slice the
                   names live in (design §2.2-O2, OWNER-ruling Q1:
                   ``kanban_*`` = RUNTIME vocabulary; the profile row
                   references the names only to CITE them — the names'
                   lawful home for classification is the runtime slice:
                   ``maps/hermes.toml`` v2 rows, C8).
* grammar       <- lifecycle fact shapes over canonical surfaces (design
                   §2.2-O2: "key the args CONTENT + canonical kind +
                   artifact path, never a tool-name match in grammar
                   lines"): the §21 nine-state status vocabulary
                   (``hermes_cli/kanban_workflow.py``:114-139 DEFAULT_
                   WORKFLOW columns + :28 ARCHIVED), the ``t_`` + 8-hex
                   task-id shape (``kanban_db.py``:992
                   ``"t_" + secrets.token_hex(4)``), the typed block-kind
                   roster (``kanban_db.py``:112 VALID_BLOCK_KINDS), the
                   per-call ``board`` slug parameter present on EVERY
                   kanban schema (``kanban_tools_schemas.py``:35-41), the
                   board manifest (``kanban_boards.py``:1), and the
                   create/complete args facts (schemas :386-522/:89-120).
* workflow      <- the declared board vocabulary: ``phase_order`` = the
                   eight DEFAULT_WORKFLOW columns IN ORDER; ``archived``
                   is in ``phases`` (a state every task can rest in) but
                   NOT in ``phase_order`` — ``kanban_workflow.py``:98-99
                   refuses ARCHIVED as a column; it is the restore/reserve
                   state (same grammar as bootstrap/meta being reserved
                   groups, §2 note).
* conformance   <- tests/test_v011_k1_profile.py (pins + counterexamples)
* gating        <- ``identity_scoped`` (design §1-S3: kanban rides Path C
                   identity, does NOT bet on P-091).

HONEST STATE (v0.0.11 K1, recorded not bypassed): this profile REGISTERS —
it is not yet SURFACED. No ``hermes-kanban_*`` wire key exists (K2 owns
the wire, design §6); and identity fingerprints are NOT fed to the
decision plane: ``interpretation.FINGERPRINTS`` still aggregates only
``RuntimeSpec.fingerprints`` (interpretation.py:75). K1 ATTEMPTED the
lawful registry-side derivation (compile profile identity rows into the
aggregate at the built-in seam, design §1-S1 "registry tail may add a
legal bridge"); it was PROTOTYPED and it turns the frozen
fake-runtime/fakeflow extensibility suites RED (their builtins-roster
pins ``set(FINGERPRINTS) == {"superpowers"}`` are owner-frozen for
v0.0.11: "fakeflow/fake-runtime symmetry tests must maintain original
results" + design §5 regression promise 2 "零 diff"). Per the owner's
acceptance law — gaps get RECORDED, not bypassed with kanban-specific
core edits — the bridge is NOT shipped; ``kanban`` stays ``not_observed``
on the identity plane until K2 lands the lawful fix (contracts §21-annex
S1-K1, DEBT note). That is the ADR-0002 honest state, by design.

The board data surface (K2) will read this profile's ``workflow`` (declared
columns) and ``grammar`` (fact shapes) through the same profile-table
single source; this module registers NOTHING by itself (pure data leaf,
§19) and imports stdlib only (the extraction edge has nothing to extract:
kanban grammar tables exist nowhere else — this file is their first home).
"""
import re

from . import (ConformanceBlock, GatingBlock, GrammarBlock, IdentityBlock,
               MetaBlock, Profile, WorkflowBlock)

__all__ = ["PROFILE", "STATUS_VOCABULARY", "PHASE_ORDER", "COLUMNS",
           "MUTATING_TOOLS", "READONLY_TOOLS", "MARKER_PATTERN",
           "_MARKER_RE"]

# ------------------------------------------------------------ identity ----

#: the §21 nine-state status vocabulary (design §8 Q6: "the state
#: vocabulary is finalized by K1's real-schema audit and §21 updated").
#: FINAL basis, verbatim, in this order:
#:   * ``tools/kanban_tools_schemas.py``:79 — the tool contract's status
#:     filter enum: ``[*DEFAULT_WORKFLOW.keys(), ARCHIVED]``; and
#:   * ``hermes_cli/kanban_workflow.py``:114-139 — DEFAULT_WORKFLOW
#:     columns triage/todo/scheduled/ready/running/blocked/review/done,
#:     + :28 ``ARCHIVED = "archived"``.
#: VERIFIED@hermes-src git.14c58b59 (probe 2026-12-07). The live host
#: board DB (``~/.hermes/kanban.db``, 0 rows today) agrees vacuously;
#: the design brief's competing 6-state (ROADMAP:346) / 8-state (brief)
#: guesses are SUPERSEDED by this schema audit — recorded, not invented.
STATUS_VOCABULARY = ("triage", "todo", "scheduled", "ready", "running",
                     "blocked", "review", "done", "archived")

#: the eight ordered board columns (kanban_workflow.py:115-124;
#: ``archived`` is deliberately absent — :98-99 validates "archived" as
#: reserved, never a column; it rides ``phases`` as the restore state).
COLUMNS = ("triage", "todo", "scheduled", "ready", "running", "blocked",
           "review", "done")

#: mutating tool roster — every name that CHANGES board state (design
#: §4(c): "only mutating words trigger identity"; Q2 owner ruling).
#: VERIFIED@hermes-src tools/kanban_tools_schemas.py file roster
#: (:47-551) read 2026-12-07: read-only members are EXCLUDED (below).
MUTATING_TOOLS = ("kanban_create", "kanban_complete", "kanban_block",
                  "kanban_unblock", "kanban_comment", "kanban_attach",
                  "kanban_attach_url", "kanban_link", "kanban_heartbeat",
                  "kanban_request_review", "kanban_request_changes",
                  "kanban_schedule")

#: read-only members of the same roster — present in the activity map
#: (runtime plane, C8), ABSENT from the fingerprint by Q2 ruling.
READONLY_TOOLS = ("kanban_list", "kanban_show", "kanban_attachments")

#: the identity carrier: a kanban_* MUTATING name appearing in a
#: ``tool_call``-scoped raw payload (superpowers precedent — the marker
#: "rides the runtime"; design §2.1: methodology-native carriers are the
#: FACT plane, not runtime dependencies). ``request_review`` before
#: ``request_changes`` and the full alternation order keep the regex
#: unambiguous; ``[a-z_]`` lookahead-free tail is bounded by the
#: alternation itself (longest-first ordering handles
#: ``attach_url``/``attach``, ``unblock``/``block``).
#:
#: KNOWN FALSE-POSITIVE SOURCE (recorded §21-annex, honest): the
#: raw-payload sweep is name-anywhere (contracts §Evidence law) — a run
#: merely WRITING ABOUT a kanban tool name in file contents hits it,
#: exactly like the superpowers marker in prose. ``event_scope`` is a
#: DATA SLOT the scanner does not yet filter on (the S1 seam); measured
#: corpus impact of the K1 bridge attempt: ZERO attribution drift on the
#: golden fixture corpus and the replay home (fixture grep: no
#: ``kanban_*`` name strings present; content LIKE hits resolve to 0
#: name matches) — the risk is documented for the corpus that DOES
#: contain kanban prose.
MARKER_PATTERN = (
    r'kanban_(?:create|complete|unblock|block|attach_url|attach|comment'
    r'|link|heartbeat|request_review|request_changes|schedule)'
    r'(?![a-z_])')

_MARKER_RE = re.compile(MARKER_PATTERN)

# ------------------------------------------------------------ grammar ----
# Every row keys a NEUTRAL canonical surface (args content, artifact
# path, command text) — design §2.2-O2 / §2 law: NO tool-name regex
# lives in the grammar block. cite = VERIFIED@hermes-src git.14c58b59
# (kanban_tools_schemas.py / kanban_workflow.py / kanban_db.py paths,
# probe 2026-12-07) unless stated otherwise.

_CONTRACT_PATH_ROWS = (
    {"pattern": r"kanban/boards/[^/\\]+/board\.json",
     "cite": "board manifest path shape — hermes_cli/kanban_boards.py:1 "
             "(\"board directories, the current pointer and board.json\")"
             " + kanban_db.py:564-567 kanban_db_path(board=...) per-board "
             "directory layout; artifact-path surface (design §2.2-O2)"},
)

_LINE_ROWS = (
    {"kind": "task-status",
     "pattern": r'"status": *"(?:triage|todo|scheduled|ready|running|'
                r'blocked|review|done|archived)"',
     "cite": "the §21 FINAL nine-state vocabulary — kanban_workflow.py:"
             "114-139 DEFAULT_WORKFLOW columns + :28 ARCHIVED, surfaced "
             "verbatim through the tool contract kanban_tools_schemas.py"
             ":79 status enum; args/result content surface (Q1: names "
             "are runtime vocabulary, the STATE VALUES are the "
             "methodology's semantics)"},
    {"kind": "task-id",
     "pattern": r'"(?:task_id|id)": *"t_[0-9a-f]{8}"',
     "cite": "task id shape — kanban_db.py:992 \"t_\" + "
             "secrets.token_hex(4); task_id is the required/first arg of "
             "every mutating schema (kanban_tools_schemas.py:199/:523-"
             "551) — live scratch-board trial2 probe 2026-12-07 "
             "confirmed t_7e95b1ea (kanban_create result + per-step "
             "kanban_show captures: docs/evidence/v011-k1/trial2/)"},
    {"kind": "block-kind",
     "pattern": r'"block_kind": *"(?:dependency|needs_input|capability|'
                r'transient)"|"(?:kind|block_kind)": *"(?:dependency|'
                r'needs_input|capability|transient)"',
     "cite": "typed block reasons — kanban_db.py:112 VALID_BLOCK_KINDS = "
             "{dependency, needs_input, capability, transient}; the "
             "block_task schema kind prop kanban_tools_schemas.py:188; "
             "tasks.block_kind column (kanban.db PRAGMA probe 12/07). "
             "OBSERVED: kind is optional — supplied, it lands verbatim "
             "(trial2 03-block.txt: \"block_kind\": \"needs_input\" + "
             "blocked-event payload \"kind\": \"needs_input\"); omitted, "
             "the record holds \"kind\": null (first 12/07 probe, "
             "schema-recon.txt — honestly recorded, not narrated)"},
    {"kind": "board-slug",
     "pattern": r'"board": *"[a-z0-9][a-z0-9_-]*"',
     "cite": "the optional trailing ``board`` parameter injected into "
             "EVERY kanban tool schema — kanban_tools_schemas.py:30-42 "
             "(_board_schema_prop / _schema); multi-board normality "
             "design §4(d) (per-board DB path, kanban_db.py:564-567)"},
    {"kind": "task-created",
     # both key orders: args_excerpt preserves CALLER key order
     "pattern": r'(?:"title": *"[^"]+", *"(?:assignee|body)"'
                r'|"(?:assignee|body)": *"[^"]+", *"title")',
     "cite": "create-args shape — kanban_tools_schemas.py:394-402 "
             "(title required + assignee/body properties in schema "
             "declaration order); canonical tool_call args_excerpt "
             "surface; the create event payload also carries "
             "{\"assignee\":…, \"status\":…} (trial2 01-create.txt "
             "created-event + kanban_show task dict, verbatim)"},
    {"kind": "task-completed",
     "pattern": r'"(?:summary|result)": *"[^"]{20,}"',
     "cite": "completion handoff content — kanban_tools_schemas.py:94-97 "
             "(\"At least one of summary or result is required\"); the "
             "completed task_events payload shape {result_len, summary} "
             "(trial2 05-complete.txt: summary 80 chars — plus the "
             "block-attempt run summary 26 chars in 03-block.txt; the "
             "20-char floor is a content-vs-ack heuristic ABOVE the "
             "trivial-ack band, margin-PROVEN by these corpus lengths, "
             "the shape alone schema-backed; the first 12/07 probe's "
             "11-char \"done corpus\" sits below the floor BY DESIGN "
             "— honestly noted, schema-recon.txt)"},
)

_SCRIPT_ROWS = (
    {"name": "hermes-kanban-cli",
     "invoke_pattern": r"\bhermes kanban\b",
     "cite": "the operator CLI face — hermes_cli/kanban_boards.py:1 "
             "(\"``hermes kanban boards …``\" command docs) and the "
             "kanban subcommand family in kanban_boards.py dispatch "
             "(:16-53); command-text surface (neutral)"},
)

_CLAIM_ROWS: tuple = ()   # honest absence: no kanban prose-claim shape is
                          # cited by K1 (a board comment is OBSERVED
                          # content, not a methodology claim)

_CHECK_ROWS: tuple = ()   # honest absence: kanban observes no framework
                          # check-summary grammar; checks stay the
                          # superpowers-shaped service table (spec §2)

# ------------------------------------------------------------ workflow ----

#: phase -> one-line description, each cited to the DEFAULT_WORKFLOW
#: column it names (no invented prose).
PHASES = {
    "triage": "unfit work; specifier profile fleshes out the body "
              "(kanban_create triage=True, schemas:447-451)",
    "todo": "waiting on parent done / scheduling (schemas:425-429, "
            "kanban_schedule:202-205)",
    "scheduled": "parked until a time or external event (schemas:205)",
    "ready": "assignable, dispatcher picks it up (kanban_workflow.py:117)",
    "running": "a worker run is live on the card "
               "(task_runs.status=running, kanban.db schema probe)",
    "blocked": "needs human ops (block_task, schemas:167-199)",
    "review": "awaiting review handoff (request_review, schemas:221+)",
    "done": "terminal success — completed_task with result "
            "(schemas:89-120)",
    "archived": "out of the board but retained — restore transitions "
                "exist (kanban_workflow.py:28/:76/:90/:136); NOT a "
                "column (:98-99) and NOT in phase_order",
}

#: board column order — the declared vocabulary design §3.1 points the
#: board UI at (columns declared, cells fact-filled; "archived" rides
#: ``phases`` only).
PHASE_ORDER = COLUMNS

# skill_steps: DELIBERATELY the empty default — kanban stages are board
# columns, not numbered steps; the honest absence (never invention, spec §2).

#: the canonical kinds a kanban step may cite (closed §Evidence classes,
#: argus/events.py:36-45 — comments/attachments ride tool_call +
#: tool_result; the board manifest rides artifact; declared rides the
#: §Declared channel, declared_ok False below so identity never uses it).
EVIDENCE_CLASSES = ("tool-call", "tool-result", "artifact", "declared")

# --------------------------------------------------------- conformance ----

_PIN_TESTS = {
    "contract_paths": "tests/test_v011_k1_profile.py::"
                      "test_kanban_contract_path_row_positive",
    "lines": "tests/test_v011_k1_profile.py::"
             "test_kanban_grammar_lines_rows_positive",
    "scripts": "tests/test_v011_k1_profile.py::"
               "test_kanban_cli_script_row_positive",
}

_PINS = tuple({"grammar_row": f"{slot}[{i}]", "test_id": _PIN_TESTS[slot]}
              for slot, rows in (("contract_paths", _CONTRACT_PATH_ROWS),
                                 ("lines", _LINE_ROWS),
                                 ("scripts", _SCRIPT_ROWS))
              for i, _ in enumerate(rows))

_COUNTEREXAMPLES = (
    {"rule": "KANBAN-IDENT-01",
     # read-only kanban_* names must NOT trigger identity (Q2): the
     # fingerprint excludes them; a list/show-only run never resolves.
     "test_id": "tests/test_v011_k1_profile.py::"
                "test_readonly_names_never_fingerprint"},
    {"rule": "KANBAN-VOCAB-01",
     # the §21 vocabulary is EXACTLY nine states — a 10th or a 6/8-state
     # guess is refused (Q6 finalization law).
     "test_id": "tests/test_v011_k1_profile.py::"
                "test_status_vocabulary_is_the_final_nine"},
    {"rule": "KANBAN-SCOPE-01",
     # grammar rows carry no tool-NAME regex (Q1: names are runtime
     # vocabulary) — every pattern is name-free.
     "test_id": "tests/test_v011_k1_profile.py::"
                "test_grammar_lines_key_content_not_names"},
    {"rule": "KANBAN-INERT-01",
     # K1 registration must not reach the decision plane: the identity
     # bridge attempt is NOT shipped; FINGERPRINTS keeps the builtins
     # roster (S1 annex; owner law "record gaps, do not bypass").
     "test_id": "tests/test_v011_k1_profile.py::"
                "test_identity_not_wired_to_resolution_plane"},
)

# ----------------------------------------------------------- the PROFILE ---

PROFILE = Profile(
    meta=MetaBlock(version=1, id="hermes-kanban",
                   stability="development",
                   display_name="Hermes Kanban",
                   labels={"column:" + c: c.title() for c in COLUMNS}),
    identity=IdentityBlock(
        version=1,
        fingerprints=({"pattern": MARKER_PATTERN,
                       "event_scope": "tool_call",
                       "cite": "mutating-name roster from the Hermes "
                               "kanban tool contract "
                               "tools/kanban_tools_schemas.py:47-551 "
                               "(VERIFIED@hermes-src git.14c58b59, probe "
                               "2026-12-07); Q2 owner ruling: mutating-"
                               "only identity; event_scope = the "
                               "runtime-slice home per Q1 (§2.2-O2); "
                               "NOT yet fed to the decision plane — "
                               "contracts §21-annex S1-K1"},),
        declared_ok=False),
    grammar=GrammarBlock(
        version=1,
        contract_paths=_CONTRACT_PATH_ROWS,
        lines=_LINE_ROWS,
        scripts=_SCRIPT_ROWS,
        claims=_CLAIM_ROWS,
        checks=_CHECK_ROWS),
    workflow=WorkflowBlock(
        version=1,
        phases=PHASES,
        phase_order=PHASE_ORDER,
        skill_steps={},  # honest absence (see above)
        evidence_classes=EVIDENCE_CLASSES),
    conformance=ConformanceBlock(
        version=1,
        pins=_PINS,
        counterexamples=_COUNTEREXAMPLES,
        provenance="all rows cited to the Hermes kanban source probe "
                   "VERIFIED@hermes-src git.14c58b59 (tools/"
                   "kanban_tools_schemas.py, hermes_cli/kanban_workflow"
                   ".py, hermes_cli/kanban_db.py, hermes_cli/"
                   "kanban_boards.py) + the live scratch-board "
                   "throwaway pipeline, re-run 2026-12-07 as trial2 "
                   "(isolated HERMES_KANBAN_HOME scratch home, explicit "
                   "board slug; create→comment→block(kind recorded "
                   "needs_input)→unblock→complete→ARCHIVE; every step "
                   "attached as kanban_show/tool-call transcript under "
                   "docs/evidence/v011-k1/trial2/ — instance cites "
                   "re-grounded there per fix round 1; task_events "
                   "kinds created/commented/blocked/unblocked/completed "
                   "observed directly) + the host board DB probe (0 "
                   "rows today, vocabulary therefore finalized from the "
                   "tool CONTRACT + workflow module, honestly recorded)"),
    gating=GatingBlock(
        version=1,
        observation_gate="identity_scoped"),  # design §1-S3: Path C, no
        # bet on P-091; identity-plane surfacing waits for the S1 bridge
        # (K2) — until then the whole profile is honest-inert (design §6).
)
