"""FIELD_DOMAINS — the single source of truth for profile value domains.

Profile-Spec §6.1 (REV2.2): the generation chain —
``lint (validate())`` → ``JSON Schema`` → ``Client-Agent prompt`` →
``equality pins`` — all read THIS table. Downstream code MUST NOT maintain
a second value-domain table (the single-source law). K2 lands the ``meta``
and ``workflow`` blocks; the roster grows as later knives wire the
identity / grammar / conformance / gating blocks onto the same table.

Type system (§6.1, formal): presence rules and value_domain rules are
SEPARATE and orthogonal.

  primitive   value_domain carrier
  ----------- ---------------------------------------------------------------
  str         ``format`` (regex, required) + ``max_len``
  regex       must ``re.compile`` + ``max_len=512``
  int         ``bounds [min, max]`` (required; ``None`` = unbounded)
  bool        — (no third state: unknown == key absent)
  enum        ``values`` (must be listed value-by-value, no external table)
  ref         ``targets`` (§3.0 matrix kinds + existence law)
  node-name   lexeme ``NAME64``; value domain is DYNAMIC (the file's own
              declared node ids; existence law L1.name checked by loader)
  prose       ``max_len`` (required) + ``plane=display`` (never matched)
  list<T>     ``items`` (T) + ``max_items``
  table<T>    ``fields`` (recursive; closed keys, additionalProperties:false)

presence modifiers (orthogonal to value_domain, REV2.2.1 row-local only):
  ``required`` (absent == red) / ``optional`` (absent == unspecified, legal)
  / ``conditional-on:<pred>`` (pred may reference OTHER COLUMNS OF THE SAME
  row only, e.g. ``requiredness=conditional``). Cross-row / cross-file
  conditions are relational constraints (RC table), NOT presence.

Format aliases (§6.1 REV2.2.3) — the ONLY home for these regexes; the
roster's format/length columns may only use aliases, never loose regexes.
"""
from __future__ import annotations

import re
from types import MappingProxyType

# ------------------------------------------------------- format aliases ---

#: ID — every row id, groups, meta.id, pointer value (≤64).
ID = r"^[a-z][a-z0-9-]{0,63}$"
#: NAME64 — node-name lexeme (bare, never ``node:`` prefixed).
NAME64 = r"^[a-z][a-z0-9-]{0,63}$"
#: TOOLNAME — checks.tool, roles.tools[] (≤40).
TOOLNAME = r"^[a-z][a-z0-9._-]{0,39}$"
#: RE — any compilable regex, ≤512.
RE_MAX_LEN = 512
#: DPROSE — provenance.approved_by[] decision text.
DPROSE = r"^\d{4}-\d{2}-\d{2}: .{1,180}$"
#: TESTID — pytest node id shape (``::`` separated).
TESTID = r".+::.+"

# Alias -> compiled, for the equality-pin leg (schema/prompt read the same).
ALIAS_PATTERNS: dict[str, re.Pattern] = {
    "ID": re.compile(ID),
    "NAME64": re.compile(NAME64),
    "TOOLNAME": re.compile(TOOLNAME),
    "DPROSE": re.compile(DPROSE),
    "TESTID": re.compile(TESTID),
}

# ------------------------------------------------------- enum value sets ---
# Listed value-by-value (§6.1: enum must enumerate, never name an external
# table). These mirror the code's actual state where marked VERIFIED.

NODE_KINDS = ("task", "gate", "fork", "join")
EDGE_KINDS = ("sequential", "parallel", "branch", "retry", "rollback")
ON_VALUES = ("pass", "fail")
REQUIREDNESS = ("required", "optional", "conditional", "unknown")
GENERATED_BY = ("hand-ported", "model-generated", "human-authored")
CARRIES_KINDS = ("path", "line", "script", "check", "claim", "event")
# §3.0 condition algebra — the closed three-kind value domain shared by
# branch edges and conditional artifacts.
CONDITION_TARGETS = ("check", "quality", "node")
# §3.0 reference matrix — which kind each ref slot may point at.
CHECK_REF_TARGETS = ("check",)
DONE_WHEN_TARGETS = ("artifact", "check")
COMPLETION_REQUIRES_TARGETS = ("artifact", "check")
QUALITY_ENFORCED_BY_TARGETS = ("check", "claim")
# K5 (§4a dead-field activation, roster :469) — the view_hints CLOSED
# vocabulary, listed value-by-value like every other enum (single source;
# the wire restates OPEN strings pointing here, never a second table).
LANE_BY_VALUES = ("worker", "role")
LAYOUT_VALUES = ("rail", "dag", "strip")
TONE_VALUES = ("ok-first", "risk-first")
#: emphasize cap (roster :469: <=16 items each).
EMPHASIZE_MAX = 16

# ---------------------------------------------------------- field spec -----
# A field spec is a frozen mapping: {"type", "presence", ...constraints}.
# ``presence`` is one of "required" / "optional" / "conditional-on:<pred>".


def _fs(type_: str, presence: str, **constraints) -> MappingProxyType:
    return MappingProxyType({"type": type_, "presence": presence,
                             **constraints})


# ------------------------------------------------------- FIELD_DOMAINS -----
# block -> slot -> field -> field-spec. Array-of-table slots (nodes/edges/
# artifacts/quality/roles) key their ROW fields under the slot name; inline
# tables (completion) do the same. v1 slots (phases/phase_order/skill_steps/
# evidence_classes) are marked legacy — forbidden in v2 files (mixed == red).

FIELD_DOMAINS: dict[str, dict[str, dict[str, MappingProxyType]]] = {
    "meta": {
        "version": _fs("int", "required", bounds=(1, None)),
        "id": _fs("str", "required", format=ID, max_len=64),
        "stability": _fs("enum", "required", values=("candidate",
                                                      "development", "stable")),
        "display_name": _fs("prose", "optional", max_len=80),
        "description": _fs("prose", "optional", max_len=300),
        "purpose": _fs("prose", "optional", max_len=300),
        "applicability": _fs("list", "optional", items="prose",
                             max_items=8, item_max_len=120),
        "groups": _fs("list", "optional", items="str",
                     format=r"^[a-z][a-z0-9-]*$"),
        # K5 (§4c migration row): reserved DESCRIPTOR GROUP labels the
        # profile declares (steps.py's reserved names stay the runtime
        # mirror — the wire adds the group-name list field). Same name
        # domain as groups; the profile side only STATES them.
        "reserved_groups": _fs("list", "optional", items="str",
                               format=r"^[a-z][a-z0-9-]*$"),
        # v0.0.13 (Run Project Grouping Task 1): the run-grouping label a
        # profile declares — optional prose (NO pattern: names like
        # "my-project_v2" must work, plan Review Focus), ≤120. Absent ==
        # ungrouped (the absence law); the query layer derives each run's
        # project through run_profile_bind → this slot (first-wins,
        # append-only — the profile is the declaration home).
        "project": _fs("prose", "optional", max_len=120),
        # K5 (§4a dead-field activation): view_hints rows — CLOSED keys,
        # value domains from THIS table (the single source; the frontend
        # projector consumes the declared values and never re-types the
        # vocabulary). Array-of-table slot: row fields nested here.
        "view_hints": {
            "lane_by": _fs("enum", "optional", values=LANE_BY_VALUES),
            "layout": _fs("enum", "optional", values=LAYOUT_VALUES),
            "tone": _fs("enum", "optional", values=TONE_VALUES),
            "emphasize": _fs("list", "optional", items="node-name",
                             format=NAME64, max_items=EMPHASIZE_MAX),
        },
        # meta.provenance (inline table)
        "provenance": {
            "generated_by": _fs("enum", "required", values=GENERATED_BY),
            "model": _fs("prose", "optional", max_len=120),
            "approved_by": _fs("list", "optional", items="prose",
                               format=DPROSE),
        },
    },
    "workflow": {
        "version": _fs("int", "required", bounds=(1, None)),
        # --- workflow.nodes[] (array of tables) ---
        "nodes": {
            "id": _fs("str", "required", format=ID, max_len=64),
            "kind": _fs("enum", "optional", values=NODE_KINDS),  # default task
            "label": _fs("prose", "optional", max_len=80),
            "purpose": _fs("prose", "optional", max_len=300),
            "done_when": _fs("list", "optional", items="ref",
                            targets=DONE_WHEN_TARGETS),
            "check_ref": _fs("list", "optional", items="ref",
                            targets=CHECK_REF_TARGETS),  # RC3: gate => >=1
            "requiredness": _fs("enum", "optional", values=REQUIREDNESS),
            "condition_ref": _fs("ref", "conditional-on:requiredness=conditional",
                                targets=CONDITION_TARGETS),  # RC4 bidir
        },
        # --- workflow.edges[] (array of tables; no id — not a ref target) ---
        "edges": {
            "from": _fs("node-name", "required", format=NAME64),
            "to": _fs("node-name", "required", format=NAME64),
            "kind": _fs("enum", "required", values=EDGE_KINDS),
            "on": _fs("enum", "optional", values=ON_VALUES),  # RC2: gate only
            "condition_ref": _fs("ref", "conditional-on:kind=branch",
                               targets=CONDITION_TARGETS),
            "max_attempts": _fs("int", "optional", bounds=(2, None)),
            # L5 (spec §3:193): branch out-edges may carry ``default = true``;
            # at most one per branch group. The §6.1 roster omits this field —
            # GAP recorded: roster/L5 inconsistency, field spec added here per
            # the task's "extend domains.py if a field spec is missing" rule.
            "default": _fs("bool", "optional"),
        },
        # --- workflow.artifacts[] (array of tables) ---
        "artifacts": {
            "id": _fs("str", "required", format=ID, max_len=64),
            "node": _fs("node-name", "optional", format=NAME64),
            # Observation-face blade (Task 1): the verbatim file path the row
            # binds to evidence — the machine-matchable binding (verbatim path
            # equality, no normalization; the matcher reads THIS field, not
            # carries.ref — controller ruling R6). Optional presence keeps
            # every existing legal row legal (absence law); "" is DOOR-LEGAL
            # (the non-empty law is prose-only, pre-flight ruling R1 — the
            # derivation ignores empty paths).
            "path": _fs("str", "optional", max_len=255),
            "requiredness": _fs("enum", "required", values=REQUIREDNESS),
            "condition_ref": _fs("ref",
                               "conditional-on:requiredness=conditional",
                               targets=CONDITION_TARGETS),
            "carries": _fs("table", "required",
                          fields={"kind": _fs("enum", "required",
                                              values=CARRIES_KINDS),
                                  # §3.5/§6.1: ref is an ID-format lexeme for
                                  # BOTH branches — row kinds → the row id of
                                  # that grammar slot; event → ArtifactKind
                                  # name (open set, ID format, observation-side
                                  # existence). Format pinned here so the
                                  # single-source table carries it (K2 gap fix:
                                  # roster line 524 demands ID format, the
                                  # pre-K2 table had bare str).
                                  "ref": _fs("str", "required", format=ID)}),
            "purpose": _fs("prose", "optional", max_len=200),
        },
        # --- workflow.quality[] (array of tables) ---
        "quality": {
            "id": _fs("str", "required", format=ID, max_len=64),
            "statement": _fs("prose", "required", max_len=300),
            "enforced_by": _fs("ref", "optional",
                              targets=QUALITY_ENFORCED_BY_TARGETS),
        },
        # --- workflow.checks[] (array of tables) ---
        # The check family is minimally RESTORED (Roy ruling, after the
        # 12/12 full-cut): the check family's id-carrying rows return to
        # the declaration face — L6's gate check_ref thereby has a
        # resolution target (L8 resolves check: against THESE rows). The
        # remaining observation families (claim/path/line/script) stay
        # CUT. Row shape mirrors the quality rows (id+statement), PLUS
        # the optional ``match`` anchor (check-evidence-progress Task 2):
        # the profile-declared flat token list IS the effective matcher —
        # the collector (Task 3) matches it inline against tool-call args
        # (argus/check_tokens.py is a reference-only vocabulary, never
        # imported at runtime). The item domain is plain str: no runner
        # vocabulary is enforced at the declaration door.
        "checks": {
            "id": _fs("str", "required", format=ID, max_len=64),
            "statement": _fs("prose", "required", max_len=300),
            "match": _fs("list", "optional", items="str", max_items=20),
        },
        # --- workflow.roles[] (array of tables; NOT a ref target) ---
        "roles": {
            "role": _fs("str", "required", format=ID, max_len=64),
            "responsibility": _fs("prose", "optional", max_len=200),
            "tools": _fs("list", "required", items="str",
                        format=TOOLNAME, max_items=20),
        },
        # --- workflow.completion (inline table) ---
        "completion": {
            "requires": _fs("list", "required", items="ref",
                           targets=COMPLETION_REQUIRES_TARGETS),  # >=1, L8
            "note": _fs("prose", "optional", max_len=200),
        },
    },
}

#: v1 legacy slots — forbidden in v2 files (mixed write == red). Present so
#: the loader can reject them explicitly rather than silently accept.
#: NOTE: skill_steps and evidence_classes have been REMOVED entirely (Roy 12/17:
#: client agent actively reports progress, so observation-related fields are unnecessary).
#: The remaining v1 workflow slots are phases/phase_order.
V1_LEGACY_WORKFLOW_SLOTS = frozenset(
    {"phases", "phase_order"})

#: v1 legacy META slots — forbidden in v2 meta files (roster §6.1 line 468:
#: ``meta.labels`` — forbidden in v2 files, key appearing == red V1.legacy-key; all of its
#: content has migrated to the named v2 fields). Same home-and-why as the
#: workflow legacy frozenset above (single source for the v1/v2 boundary).
V1_LEGACY_META_SLOTS = frozenset({"labels"})


def field_domain(block: str, slot: str, field: str) -> MappingProxyType | None:
    """Look up one field's spec. None == not in the table (v1 slot or
    unknown — the caller decides whether that is an error)."""
    blk = FIELD_DOMAINS.get(block)
    if blk is None:
        return None
    slot_spec = blk.get(slot)
    if slot_spec is None:
        return None
    # inline-table slots (meta.provenance, workflow.completion) nest fields
    # directly; array-of-table slots also nest row fields directly. Both are
    # dict-of-field-spec here, so a plain get works for both shapes.
    return slot_spec.get(field)
