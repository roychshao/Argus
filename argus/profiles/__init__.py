"""Declarative Profile leaf — MetaBlock + WorkflowBlock + Profile + validate().

The new-direction core after the 12/12 Roy ruling "full-cut, zero backward
compatibility" (knives 2+3 merged): the methodology identification face
(identity/grammar/conformance/gating blocks, register/freeze machinery,
fingerprint matching) is removed entirely; the profile keeps ONLY the two
"declaration data" blocks — meta (identity and presentation) + workflow
(workflow description, incl. the K2 v2 graph declaration slots). The
declaration file is TOML (loaded by ``argus.backend.profile_files`` + CLI
import); the value domains live single-source in ``domains.py``
(FIELD_DOMAINS — this leaf does NOT stand up a second value-domain table).

validate() is the ONE declaration door: the meta structure laws
(version/id/stability, stability's value domain read from the domains
single source) + the v2 declaration-slot table laws (§6.1) + the L9
declaration-binary law + the graph laws L1–L10 (§3). RECORDED: L8's check:
family is minimally RESTORED (Roy ruling, after the full-cut) — the
workflow.checks rows are id carriers, so a gate's check_ref resolves (the
gate is thereby declarable); the claim/path/line/script families stay CUT
(12/12 full-cut), and refs of those kinds are RED at L8.

Contract anchor: ``contracts/semantic-pipeline.md`` §23 (FROZEN — only the
implementation moves, not the contract text); §23-A3 Roy 12/11 ruling: "no
longer caring which methodology it is — just render the workflow per the
profile definition".
"""
import re
from dataclasses import dataclass, field
from types import MappingProxyType

# K2 (Profile-Spec §6.1 single-source law): the v2 declaration slots are
# validated against FIELD_DOMAINS in the sibling leaf ``domains.py`` — there
# is NO second value-domain table in this module. domains.py is stdlib-only
# (re/types/__future__), zero I/O; the scoped relative import is pinned in
# tests/test_v0081_evidence.py (the M7 in-package-exception precedent).
from .domains import (ALIAS_PATTERNS, FIELD_DOMAINS, ID,
                      V1_LEGACY_META_SLOTS, V1_LEGACY_WORKFLOW_SLOTS)

__all__ = ["MetaBlock", "WorkflowBlock", "Profile", "validate"]
#: kebab-string id grammar (spec §2: ``id: <kebab-string>`` = the ADR-0003
#: open value-domain's registration anchor).
_KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# ------------------------------------------------------------- the blocks ---
@dataclass(frozen=True)
class MetaBlock:
    """The identity-and-presentation block: id, stability, labels, view
    hints. Absent == the whole profile has no id and must NOT be registered
    (spec §2).

    K2 (Profile-Spec §6.1) adds the v2 declaration slots as OPTIONAL fields
    with absence-neutral defaults: ``description``/``purpose`` (prose),
    ``applicability``/``groups`` (lists), ``provenance`` (inline table). An
    absent v2 slot (``None``/``()``) means "not declared" — it is NEVER
    rendered as empty/none (the absence law, spec §2 no-empty/EMPTY-OK). The v1
    slots (``labels``/``view_hints``) are untouched; ``labels`` is forbidden
    in a v2 meta file (version >= 2) and refused at the door.

    K5 (Profile-Spec §4a/§4c) ACTIVATES ``view_hints`` as a CLOSED
    vocabulary (roster :469): rows are tables with closed keys
    (lane_by/layout/tone/emphasize), value domains from
    domains.FIELD_DOMAINS — the single source, never re-typed downstream;
    a loose scalar row is the retired v1 placeholder form -> red.
    ``reserved_groups`` is the §4c migration destination for the frontend
    literal groups (the wire carries it, additive+dark)."""
    version: int
    id: str
    stability: str = "development"
    display_name: str | None = None
    labels: dict = field(default_factory=dict)
    view_hints: tuple = ()
    # --- K2 v2 declaration slots (all optional, absence-neutral) ---
    description: str | None = None
    purpose: str | None = None
    applicability: tuple = ()
    groups: tuple = ()
    # K5 (§4c migration row): reserved descriptor group labels — the
    # frontend literal groups moved to the profile side; the wire carries
    # only this declaration list, additive+dark: absent == not declared ==
    # key does not exist (absence law, after the 12/12 full-cut there is no
    # runtime mirror).
    reserved_groups: tuple = ()
    # v0.0.13 (Run Project Grouping Task 1): run grouping label — optional
    # prose (<=120, no pattern; names like "my-project_v2" are legal; plan
    # Review Focus). Absent == ungrouped == None (absence law); the loader
    # rides the generic _V2_META_SCALARS mapping, and the query layer
    # derives it via run_profile_bind (first-wins).
    project: str | None = None
    provenance: dict | None = None
@dataclass(frozen=True)
class WorkflowBlock:
    """The workflow-description block: v1 = phases, phase_order,
    skill_steps, evidence_classes. Runs without numbered steps stay
    stage-direct as stated, never fabricated (spec §2).

    K2 (Profile-Spec §3/§6.1) adds the typed workflow graph as OPTIONAL
    slots: ``nodes``/``edges`` (the registered graph, lint laws L1–L10),
    ``artifacts``/``quality``/``checks``/``roles`` (declaration rows —
    ``checks`` is the minimally RESTORED check family, Roy ruling) and
    ``completion`` (inline table). Absent (``()``/``None``) == not
    declared — the absence law. The v1 slots stay; in a v2 workflow file
    (version >= 2) the four v1 legacy slots are FORBIDDEN (mixed write
    == red, roster §6.1:534)."""
    version: int
    phases: dict = field(default_factory=dict)
    phase_order: tuple = ()
    skill_steps: dict = field(default_factory=dict)
    evidence_classes: tuple = ()
    # --- K2 v2 declaration slots (all optional, absence-neutral) ---
    nodes: tuple = ()                 # rows: {id, kind?, label?, purpose?,
                                      #        done_when?, check_ref?,
                                      #        requiredness?, condition_ref?}
    edges: tuple = ()                 # rows: {from, to, kind, on?,
                                      #        condition_ref?, max_attempts?,
                                      #        default?}
    artifacts: tuple = ()             # rows: {id, node?, requiredness,
                                      #        condition_ref?, carries, purpose?}
    quality: tuple = ()               # rows: {id, statement, enforced_by?}
    checks: tuple = ()                # rows: {id, statement, match?}
    roles: tuple = ()                 # rows: {role, responsibility?, tools}
    completion: dict | None = None    # {requires: (ref…), note?}
@dataclass(frozen=True)
class Profile:
    """The declaration unit — the meta + workflow blocks (the new direction
    after the 12/12 full-cut: only declaration data remains). Pure data: no
    methods beyond object machinery, no I/O, no judgment. The carrier is a
    TOML declaration file (loaded by backend/profile_files.py)."""
    meta: MetaBlock | None = None
    workflow: WorkflowBlock | None = None

# ------------------------------------------------------------ validation ---

def _require_int_version(block_name: str, version) -> None:
    if isinstance(version, bool) or not isinstance(version, int):
        raise ValueError(
            f"profile block {block_name!r}: version must be an int "
            f"(read-side tolerant versioning starts at a real integer), "
            f"got {version!r}")
    if version < 1:
        raise ValueError(
            f"profile block {block_name!r}: version must be >= 1, "
            f"got {version!r}")
# ===========================================================================
# K2 — the v2 declaration door (Profile-Spec §3 graph laws + §6.1 single source)
# ===========================================================================
# ``validate()`` grows a v2 face WITHOUT touching the v1 law above: the v2
# slots are optional, absence-neutral (spec §2 no-empty/EMPTY-OK — an absent slot
# is "not declared", never rendered empty/none), and every value domain is
# READ from ``domains.FIELD_DOMAINS`` (no second table — §6.1:381-389). The
# registered-graph laws L1–L10 (§3:177-218) run as named functions at the
# same door; register() inherits them through validate() (VALIDATE→FREEZE→
# STORE). T1–T3 (§3:232-240) are observation-side termination laws — they
# carry NO register-time lint face (recorded: T1's loop exclusion is already
# structural via L2+L4; T2/T3 are render/observe semantics).

#: backward edge kinds — the ONLY edges excluded from the forward graph
#: (§3 L2:180-181: "retry/rollback are the only legal backward edges").
_BACKWARD_EDGE_KINDS = frozenset({"retry", "rollback"})

#: structural (traversal) edge kinds. L10's four out-edge forms (§3:209-216)
#: enumerate ONLY sequential/branch; ``parallel`` is a same-layer MARKER
#: governed by L3 (§3:158, §3 L3:185). RECORDED interpretation: a parallel
#: marker on a branch node inside a fork group must NOT trip L10 — L3 owns
#: its placement — so L10 counts structural edges only.
_STRUCTURAL_EDGE_KINDS = frozenset({"sequential", "branch"})

#: the forward edge set for L2 (DAG) and L7 (reachability + terminal): every
#: edge that is not backward. RECORDED: L2's parenthetical "(sequential/
#: branch/join/fork-out edge set)" is read with its defining clause — a fork's
#: out-edges may BE parallel markers (L3), so the forward set must include
#: parallel or branch nodes would be unreachable from the entry (L7). L10 is
#: the sole law that narrows to _STRUCTURAL_EDGE_KINDS.


def _is_forward(edge) -> bool:
    """Forward graph membership: every edge except the backward kinds."""
    return edge["kind"] not in _BACKWARD_EDGE_KINDS


def _v2_id_domain():
    """The ID format alias, compiled once from the single source (domains)."""
    return ALIAS_PATTERNS["ID"]


def _check_v2_ref(pid: str, path: str, value, targets) -> None:
    """A ``ref`` value: ``<kind>:<id>`` where kind ∈ targets and id is an
    ID-format lexeme (§3.0 matrix + §6.1 REF(kind…) alias). The ``node:``
    prefix is legal ONLY inside the condition algebra (targets incl. "node");
    edge endpoints use the node-name primitive and never reach here."""
    if not isinstance(value, str):
        raise ValueError(
            f"profile {pid!r} {path}: ref must be a string '<kind>:<id>', "
            f"got {type(value).__name__}")
    kind, sep, rest = value.partition(":")
    if not sep or kind not in targets:
        raise ValueError(
            f"profile {pid!r} {path}: ref {value!r} must be "
            f"<kind>:<id> with kind in {sorted(targets)} "
            f"(§3.0 reference matrix)")
    if not _v2_id_domain().match(rest):
        raise ValueError(
            f"profile {pid!r} {path}: ref {value!r} id part must be an "
            f"ID-format lexeme ({ID!r})")


def _v2_item_spec(spec):
    """Build the per-item spec for a ``list<T>`` field: the item type plus
    the carrier constraints that apply to each entry (format / targets /
    max_len). ``item_max_len`` (roster: each applicability entry ≤120) maps
    to the item's ``max_len``."""
    item = {"type": spec["items"], "presence": "required"}
    for key in ("format", "targets", "max_len"):
        if key in spec:
            item[key] = spec[key]
    if "item_max_len" in spec:
        item["max_len"] = spec["item_max_len"]
    return item


def _check_v2_value(pid: str, path: str, value, spec) -> None:
    """Value-domain check for ONE declared v2 field, driven ENTIRELY by the
    FIELD_DOMAINS spec (single source — §6.1). Raises ValueError on the first
    defect. Presence is orthogonal (checked by the caller)."""
    t = spec["type"]
    if t == "str":
        if not isinstance(value, str):
            raise ValueError(
                f"profile {pid!r} {path}: must be a string, got "
                f"{type(value).__name__}")
        fmt = spec.get("format")
        if fmt is not None and not re.compile(fmt).match(value):
            raise ValueError(
                f"profile {pid!r} {path}: {value!r} does not match the "
                f"required format {fmt!r}")
        max_len = spec.get("max_len")
        if max_len is not None and len(value) > max_len:
            raise ValueError(
                f"profile {pid!r} {path}: must be at most {max_len} chars, "
                f"got {len(value)}")
    elif t == "prose":
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"profile {pid!r} {path}: prose must be a non-empty string "
                f"(empty string == V2.empty red, §2), got {value!r}")
        fmt = spec.get("format")
        if fmt is not None and not re.compile(fmt).match(value):
            raise ValueError(
                f"profile {pid!r} {path}: prose {value!r} does not match "
                f"the required format {fmt!r}")
        max_len = spec.get("max_len")
        if max_len is not None and len(value) > max_len:
            raise ValueError(
                f"profile {pid!r} {path}: prose must be at most {max_len} "
                f"chars, got {len(value)}")
    elif t == "enum":
        if not isinstance(value, str) or value not in spec["values"]:
            raise ValueError(
                f"profile {pid!r} {path}: must be one of "
                f"{sorted(spec['values'])}, got {value!r}")
    elif t == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"profile {pid!r} {path}: must be an int, got {value!r}")
        lo, hi = spec.get("bounds", (None, None))
        if lo is not None and value < lo:
            raise ValueError(
                f"profile {pid!r} {path}: must be >= {lo}, got {value}")
        if hi is not None and value > hi:
            raise ValueError(
                f"profile {pid!r} {path}: must be <= {hi}, got {value}")
    elif t == "bool":
        if not isinstance(value, bool):
            raise ValueError(
                f"profile {pid!r} {path}: must be a bool (no third state — "
                f"unknown == key absent, §6.1), got {value!r}")
    elif t == "ref":
        _check_v2_ref(pid, path, value, tuple(spec["targets"]))
    elif t == "node-name":
        if not isinstance(value, str):
            raise ValueError(
                f"profile {pid!r} {path}: node-name must be a string, got "
                f"{type(value).__name__}")
        fmt = spec.get("format")
        # NAME64 lexeme excludes ':' — a ``node:``-prefixed value can never
        # match, enforcing §3.0:129-134 (pointers never enter the ref space).
        if fmt is not None and not re.compile(fmt).match(value):
            raise ValueError(
                f"profile {pid!r} {path}: {value!r} is not a bare node-name "
                f"(lexeme {fmt!r}; never ``node:``-prefixed, §3.0)")
    elif t == "list":
        if not isinstance(value, (list, tuple)):
            raise ValueError(
                f"profile {pid!r} {path}: must be a list, got "
                f"{type(value).__name__}")
        max_items = spec.get("max_items")
        if max_items is not None and len(value) > max_items:
            raise ValueError(
                f"profile {pid!r} {path}: must be at most {max_items} "
                f"items, got {len(value)}")
        item_spec = _v2_item_spec(spec)
        for i, item in enumerate(value):
            _check_v2_value(pid, f"{path}[{i}]", item, item_spec)
    elif t == "table":
        if not isinstance(value, (dict, MappingProxyType)):
            raise ValueError(
                f"profile {pid!r} {path}: must be an inline table (dict), "
                f"got {type(value).__name__}")
        fields = spec["fields"]
        unknown = [k for k in value if k not in fields]
        if unknown:
            raise ValueError(
                f"profile {pid!r} {path}: unknown key(s) {sorted(unknown)} "
                f"— inline table keys are CLOSED (§6.1 table<T>)")
        missing = [f for f, s in fields.items()
                   if s["presence"] == "required" and f not in value]
        if missing:
            raise ValueError(
                f"profile {pid!r} {path}: missing required key(s) "
                f"{sorted(missing)}")
        for fname, fspec in fields.items():
            if fname in value:
                _check_v2_value(pid, f"{path}.{fname}", value[fname], fspec)
    else:
        raise ValueError(
            f"profile {pid!r} {path}: unknown v2 field type {t!r} — a "
            f"domains.py spec error, not a profile defect")


def _check_v2_row_table(pid: str, block: str, slot: str, value,
                        row_slot: bool) -> None:
    """Structure + presence + conditional-presence + value domains for one
    v2 row-slot (nodes/edges/artifacts/quality/roles: a tuple of row dicts)
    or one inline table (meta.provenance / workflow.completion: a dict).
    Row/table field specs come from FIELD_DOMAINS (single source)."""
    field_specs = FIELD_DOMAINS[block][slot]
    if row_slot:
        if not isinstance(value, tuple):
            raise ValueError(
                f"profile {pid!r} {block}.{slot}: rows must be a tuple of "
                f"dicts, got {type(value).__name__}")
        items = list(enumerate(value))
    else:
        if not isinstance(value, (dict, MappingProxyType)):
            raise ValueError(
                f"profile {pid!r} {block}.{slot}: must be an inline table "
                f"(dict), got {type(value).__name__}")
        items = [(None, value)]
    for idx, row in items:
        where = f"{block}.{slot}" + (f"[{idx}]" if idx is not None else "")
        if not isinstance(row, (dict, MappingProxyType)):
            # M2 freeze-law tolerance: re-validating a registered profile sees
            # the frozen read-only views — same values, same law.
            raise ValueError(
                f"profile {pid!r} {where}: row must be a dict, got "
                f"{type(row).__name__}")
        missing = [f for f, s in field_specs.items()
                   if s["presence"] == "required" and f not in row]
        if missing:
            raise ValueError(
                f"profile {pid!r} {where}: missing required field(s) "
                f"{sorted(missing)} — legal roster is "
                f"{sorted(field_specs)}")
        unknown = [k for k in row if k not in field_specs]
        if unknown:
            # L9 declaration-binary face: the roster is closed, so a weight/
            # probability/confidence key can never land (spec §3 L9:207-208).
            raise ValueError(
                f"profile {pid!r} {where}: unknown slot name(s) "
                f"{sorted(unknown)} — L9 declaration binary: edges and slots "
                f"carry only declared/undeclared states (no weights, no "
                f"probabilities, no confidence); legal roster is "
                f"{sorted(field_specs)}")
        # conditional-on presence (row-local only, §6.1:408-414) + RC4-style
        # bidirectionality: pred holds <=> the conditional field is present.
        for fname, fspec in field_specs.items():
            pres = fspec["presence"]
            if not pres.startswith("conditional-on:"):
                continue
            pred = pres[len("conditional-on:"):]
            pred_field, _, pred_val = pred.partition("=")
            pred_holds = row.get(pred_field) == pred_val
            present = fname in row
            if pred_holds and not present:
                raise ValueError(
                    f"profile {pid!r} {where}.{fname}: required when "
                    f"{pred_field}={pred_val!r} (§6.1 conditional-on, RC4)")
            if present and not pred_holds:
                raise ValueError(
                    f"profile {pid!r} {where}.{fname}: present but "
                    f"{pred_field}={pred_val!r} does not hold — the "
                    f"conditional column and its predicate are bidirectional "
                    f"(RC4)")
        # id uniqueness within the slot (§6.1:507/520/526/529 slot-unique)
        if "id" in row and not row_slot:
            pass  # inline tables have no id-uniqueness law
        for fname, fspec in field_specs.items():
            if fname in row:
                _check_v2_value(pid, f"{where}.{fname}", row[fname], fspec)


def _check_v2_id_uniqueness(pid: str, block: str, slot: str, rows) -> None:
    """Slot-unique id for the v2 row slots that carry one —
    duplicate ids would make L1/L8 resolution ambiguous."""
    seen = set()
    for i, row in enumerate(rows):
        rid = row.get("id") if isinstance(row, (dict, MappingProxyType)) \
            else None
        if rid is None:
            continue
        if rid in seen:
            raise ValueError(
                f"profile {pid!r} {block}.{slot}[{i}]: duplicate id {rid!r} "
                f"— ids are slot-unique (§6.1 referenceability)")
        seen.add(rid)


def _lint_l9(profile: Profile, pid: str) -> None:
    """L9 declaration-binary law (§3:207-208): edges and slots carry only
    the two states declared/undeclared — NO weights, NO probabilities, NO
    confidence. The declaration surface admits discrete values only
    (str/int/bool); any continuous (float) quantity is a smuggled weight/
    probability/confidence and is red. Runs BEFORE the value-domain pass so
    a float names L9, not a generic type error. Recursive over every
    declared v2 value (rows, nested carries, list items, inline tables, the
    meta v2 scalars)."""
    def walk(value, path):
        if isinstance(value, float):
            raise ValueError(
                f"profile {pid!r} {path}: L9 declaration binary — no "
                f"weights, no probabilities, no confidence on the "
                f"declaration surface; continuous (float) value "
                f"{value!r} found")
        if isinstance(value, (dict, MappingProxyType)):
            for k, v in value.items():
                walk(v, f"{path}.{k}")
        elif isinstance(value, (list, tuple)):
            for i, v in enumerate(value):
                walk(v, f"{path}[{i}]")

    meta = profile.meta
    if meta is not None:
        for fname in ("description", "purpose", "applicability", "groups",
                      "provenance"):
            walk(getattr(meta, fname), f"meta.{fname}")
    wf = profile.workflow
    if wf is not None:
        for slot in ("nodes", "edges", "artifacts", "quality", "checks",
                     "roles", "completion"):
            walk(getattr(wf, slot), f"workflow.{slot}")
# ------------------------------------------------------- graph laws L1–L10 ---
# Each law is a named function invoked at register time (through validate()).
# They read the declared graph only; a missing/!declared slot is the absence
# law's business, never a law's. Forward set = _is_forward (see above).

def _wf_node_ids(wf) -> set:
    return {row["id"] for row in wf.nodes
            if isinstance(row, (dict, MappingProxyType)) and "id" in row}


def _wf_node_kinds(wf) -> dict:
    return {row["id"]: row.get("kind", "task") for row in wf.nodes
            if isinstance(row, (dict, MappingProxyType)) and "id" in row}
def _law_l1_endpoints(profile: Profile, pid: str) -> None:
    """L1 (§3:179 + §3.0 matrix:127): edge endpoints AND every node-pointer
    (artifact.node, AND — K5 §4a activation —
    meta.view_hints[].emphasize) must be a declared node id. A pointer to
    a non-existent node = red. The v1 loose rows are retired at the door
    (_lint_v2_declarations reds them for v2); only declared table rows
    carry emphasize."""
    wf = profile.workflow
    ids = _wf_node_ids(wf)
    for i, e in enumerate(wf.edges):
        for key in ("from", "to"):
            endpoint = e.get(key)
            if endpoint is not None and endpoint not in ids:
                raise ValueError(
                    f"profile {pid!r} workflow L1: edge[{i}].{key} "
                    f"{endpoint!r} is not a declared node id (node ids: "
                    f"{sorted(ids)})")
    for i, a in enumerate(wf.artifacts):
        node = a.get("node")
        if node is not None and node not in ids:
            raise ValueError(
                f"profile {pid!r} workflow L1: artifacts[{i}].node {node!r} "
                f"is not a declared node id")
    # K5 (§4a): emphasize entries are node pointers — L1.name law: the
    # target must be a declared node. Only declared table rows carry
    # emphasize; the law runs under the has_graph gate like every other
    # endpoint check (the node-id space exists then).
    meta = profile.meta
    if meta is not None:
        for i, row in enumerate(meta.view_hints):
            if not isinstance(row, (dict, MappingProxyType)):
                continue
            for j, name in enumerate(row.get("emphasize") or ()):
                if name not in ids:
                    raise ValueError(
                        f"profile {pid!r} L1: meta.view_hints[{i}]"
                        f".emphasize[{j}] {name!r} is not a declared node "
                        f"id (node ids: {sorted(ids)})")
def _law_l2_forward_dag(wf, pid: str) -> None:
    """L2 (§3:180-181): the FORWARD graph (every edge except retry/rollback)
    must be a DAG. retry/rollback are the only legal backward edges and are
    excluded from cycle detection. RECORDED: a pure cycle also trips L7
    (entry/terminal); L2 is ordered BEFORE L7 so the cycle names L2, not L7
    (anti-interception, §8:554)."""
    forward = [e for e in wf.edges if _is_forward(e)]
    adj = {}
    for e in forward:
        adj.setdefault(e["from"], []).append(e["to"])
    nodes = _wf_node_ids(wf)
    # iterative DFS with colors: 0=unvisited 1=in-stack 2=done
    color = {n: 0 for n in nodes}

    def has_cycle(start):
        stack = [(start, iter(adj.get(start, [])))]
        color[start] = 1
        while stack:
            node, it = stack[-1]
            advanced = False
            for nxt in it:
                c = color.get(nxt, 0)
                if c == 1:
                    return True
                if c == 0:
                    color[nxt] = 1
                    stack.append((nxt, iter(adj.get(nxt, []))))
                    advanced = True
                    break
            if not advanced:
                color[node] = 2
                stack.pop()
        return False

    for n in sorted(nodes):
        if color.get(n, 0) == 0 and has_cycle(n):
            raise ValueError(
                f"profile {pid!r} workflow L2: the forward graph "
                f"(sequential/branch/parallel edges) must be a DAG — a cycle "
                f"was found; retry/rollback are the only legal backward "
                f"edges (§3 L2)")


def _law_l3_fork_join(wf, pid: str) -> None:
    """L3 (§3:182-185): fork/join pairing. A kind=fork node has >=2 forward
    out-edges; its branches must converge to the SAME kind=join node (in-edges
    >=2); no cross-edges/merges between branches; one fork one join (no second
    join converging early on a branch). parallel marker edges may exist ONLY
    within a single fork→join group."""
    nodes = _wf_node_ids(wf)
    kinds = _wf_node_kinds(wf)
    forward = [e for e in wf.edges if _is_forward(e)]

    def fwd_out(nid):
        return [e for e in forward if e["from"] == nid]

    def fwd_in(nid):
        return [e for e in forward if e["to"] == nid]

    forks = sorted(n for n in nodes if kinds.get(n) == "fork")
    groups = []  # (fork_id, group_node_set, [branch_region,...])
    for f in forks:
        outs = fwd_out(f)
        if len(outs) < 2:
            raise ValueError(
                f"profile {pid!r} workflow L3: fork {f!r} must have >=2 "
                f"forward out-edges, got {len(outs)} (§3 L3)")
        regions = []
        joins_per_branch = []
        for e in outs:
            b = e["to"]
            # BFS over forward edges; do NOT expand through a join node (the
            # convergence point) — collect it as a hit instead.
            region, joins, visited = set(), set(), {b}
            stack = [b]
            while stack:
                cur = stack.pop()
                if cur != b and kinds.get(cur) == "join":
                    joins.add(cur)
                    continue
                region.add(cur)
                for ee in forward:
                    if ee["from"] == cur and ee["to"] not in visited:
                        visited.add(ee["to"])
                        stack.append(ee["to"])
            regions.append(region)
            joins_per_branch.append(joins)
        if any(len(j) == 0 for j in joins_per_branch):
            raise ValueError(
                f"profile {pid!r} workflow L3: fork {f!r} has a branch that "
                f"never converges to a join node (§3 L3)")
        if any(len(j) > 1 for j in joins_per_branch):
            raise ValueError(
                f"profile {pid!r} workflow L3: fork {f!r} has a branch "
                f"converging to a second join early — one fork one join "
                f"(§3 L3)")
        common = set(joins_per_branch[0])
        for j in joins_per_branch[1:]:
            common &= set(j)
        if len(common) != 1:
            raise ValueError(
                f"profile {pid!r} workflow L3: fork {f!r} branches converge "
                f"to different join nodes — they must converge to the SAME "
                f"join (§3 L3)")
        j = next(iter(common))
        if kinds.get(j) != "join":
            raise ValueError(
                f"profile {pid!r} workflow L3: convergence node {j!r} is not "
                f"kind=join (§3 L3)")
        if len(fwd_in(j)) < 2:
            raise ValueError(
                f"profile {pid!r} workflow L3: join {j!r} must have >=2 "
                f"forward in-edges, got {len(fwd_in(j))} (§3 L3)")
        # branches must be node-disjoint and edge-disjoint (no cross-edges)
        for i in range(len(regions)):
            for k in range(i + 1, len(regions)):
                if regions[i] & regions[k]:
                    raise ValueError(
                        f"profile {pid!r} workflow L3: fork {f!r} branches "
                        f"interconnect/merge (shared nodes) — cross-edges "
                        f"between branches are forbidden (§3 L3)")
                for e in wf.edges:
                    if (e["from"] in regions[i] and e["to"] in regions[k]) \
                            or (e["from"] in regions[k]
                                and e["to"] in regions[i]):
                        raise ValueError(
                            f"profile {pid!r} workflow L3: fork {f!r} branch "
                            f"cross-edge {e['from']!r}->{e['to']!r} "
                            f"(§3 L3)")
        group = {f, j} | set().union(*regions)
        groups.append((f, group, regions))
    # parallel markers must live inside ONE fork→join group
    for e in wf.edges:
        if e["kind"] == "parallel":
            inside = any(e["from"] in g and e["to"] in g
                         for (_, g, _) in groups)
            if not inside:
                raise ValueError(
                    f"profile {pid!r} workflow L3: parallel edge "
                    f"{e['from']!r}->{e['to']!r} is outside every fork→join "
                    f"group — parallel markers exist only within a group "
                    f"(§3 L3)")


def _law_l4_backward_edges(wf, pid: str) -> None:
    """L4 (§3:186-192): a backward edge (retry/rollback) — source MUST be
    kind=gate; target MUST have a forward path to the source; target end MUST
    NOT be a gate. retry vs rollback differ only in semantic claim (T1), not
    topology, so both are linted identically here."""
    kinds = _wf_node_kinds(wf)
    forward = [e for e in wf.edges if _is_forward(e)]
    for i, e in enumerate(wf.edges):
        if e["kind"] not in _BACKWARD_EDGE_KINDS:
            continue
        src, dst = e["from"], e["to"]
        if kinds.get(src) != "gate":
            raise ValueError(
                f"profile {pid!r} workflow L4: backward edge[{i}] "
                f"({e['kind']}) {src!r}->{dst!r} source must be kind=gate "
                f"(a task node has no authority to declare a way back, "
                f"§3 L4)")
        if kinds.get(dst) == "gate":
            raise ValueError(
                f"profile {pid!r} workflow L4: backward edge[{i}] "
                f"({e['kind']}) {src!r}->{dst!r} target must NOT be a gate "
                f"(rolling back to a gate has no re-execute semantics, "
                f"§3 L4)")
        # target must have a forward path to the source
        visited, stack = {dst}, [dst]
        while stack:
            cur = stack.pop()
            if cur == src:
                break
            for ee in forward:
                if ee["from"] == cur and ee["to"] not in visited:
                    visited.add(ee["to"])
                    stack.append(ee["to"])
        if src not in visited:
            raise ValueError(
                f"profile {pid!r} workflow L4: backward edge[{i}] "
                f"({e['kind']}) {src!r}->{dst!r} target {dst!r} has no "
                f"forward path back to source {src!r} (§3 L4)")


def _law_l5_branch_conditions(wf, pid: str) -> None:
    """L5 (§3:193-194): every branch out-edge carries condition_ref (the
    presence rule also enforces this row-locally); AT MOST ONE ``default =
    true`` per branch group (the out-edges of one source node); a group with
    no default at all is legal (T3 silence). RECORDED: ``default`` on a
    non-branch edge is not addressed by the spec — left un-red (no invention)."""
    by_source = {}
    for e in wf.edges:
        if e["kind"] == "branch":
            by_source.setdefault(e["from"], []).append(e)
    for src, edges in by_source.items():
        defaults = [e for e in edges if e.get("default") is True]
        if len(defaults) > 1:
            raise ValueError(
                f"profile {pid!r} workflow L5: branch group from {src!r} has "
                f"{len(defaults)} default=true edges — at most one per group "
                f"(§3 L5)")
        for e in edges:
            if "condition_ref" not in e:
                raise ValueError(
                    f"profile {pid!r} workflow L5: branch out-edge "
                    f"{src!r}->{e['to']!r} must carry condition_ref (§3 L5)")


def _law_l6_gates(profile: Profile, wf, pid: str) -> None:
    """L6 (§3:195-201) + RC2/RC3: a gate node needs >=1 check_ref; every
    gate out-edge carries on=pass|fail (pass set >=1, fail set >=0); fail
    edges kind ∈ {retry,rollback,branch}, pass edges kind ∈ {sequential,
    branch}; on= appears ONLY on gate out-edges (a non-gate must not borrow
    pass/fail). A gate with in but no out, or empty check_ref = red."""
    kinds = _wf_node_kinds(wf)
    for nid, kind in sorted(kinds.items()):
        if kind != "gate":
            continue
        node = next(r for r in wf.nodes
                    if isinstance(r, (dict, MappingProxyType))
                    and r.get("id") == nid)
        check_ref = node.get("check_ref") or ()
        if len(check_ref) < 1:
            raise ValueError(
                f"profile {pid!r} workflow L6: gate {nid!r} must carry >=1 "
                f"check_ref (RC3, §3 L6)")
        outs = [e for e in wf.edges if e["from"] == nid]
        if not outs:
            raise ValueError(
                f"profile {pid!r} workflow L6: gate {nid!r} has no out-edges "
                f"(in-but-no-out gate = red, §3 L6)")
        pass_edges = fail_edges = 0
        for e in outs:
            on = e.get("on")
            if on not in ("pass", "fail"):
                raise ValueError(
                    f"profile {pid!r} workflow L6: gate {nid!r} out-edge "
                    f"{nid!r}->{e['to']!r} must carry on=pass|fail (§3 L6)")
            if on == "pass":
                pass_edges += 1
                if e["kind"] not in ("sequential", "branch"):
                    raise ValueError(
                        f"profile {pid!r} workflow L6: pass edge "
                        f"{nid!r}->{e['to']!r} kind {e['kind']!r} must be "
                        f"sequential|branch (§3 L6)")
            else:
                fail_edges += 1
                if e["kind"] not in ("retry", "rollback", "branch"):
                    raise ValueError(
                        f"profile {pid!r} workflow L6: fail edge "
                        f"{nid!r}->{e['to']!r} kind {e['kind']!r} must be "
                        f"retry|rollback|branch (§3 L6)")
        if pass_edges < 1:
            raise ValueError(
                f"profile {pid!r} workflow L6: gate {nid!r} must have >=1 "
                f"on=pass out-edge (pass set >=1, §3 L6)")
    # RC2: on= only on gate out-edges — a non-gate out-edge carrying on is red
    for e in wf.edges:
        if "on" in e and kinds.get(e["from"]) != "gate":
            raise ValueError(
                f"profile {pid!r} workflow L6/RC2: out-edge "
                f"{e['from']!r}->{e['to']!r} carries on= but its source is "
                f"not a gate — on= is only allowed on gate out-edges (§3 L6)")


def _law_l7_reachability(wf, pid: str) -> None:
    """L7 (§3:202-204): exactly one entry (node with no forward in-edges);
    every node reachable from the entry; every node reaches some terminal (no
    forward out-edges; backward edges not counted). An island = red. RECORDED:
    a single isolated node with no edges is a legal one-node graph (it is its
    own entry AND terminal); an island only arises as a SECOND entry or an
    unreachable node, both red here."""
    nodes = _wf_node_ids(wf)
    forward = [e for e in wf.edges if _is_forward(e)]
    has_in = {e["to"] for e in forward}
    entries = sorted(n for n in nodes if n not in has_in)
    if len(entries) != 1:
        raise ValueError(
            f"profile {pid!r} workflow L7: expected exactly one entry node "
            f"(no forward in-edges), got {len(entries)}: {entries} — an "
            f"island/multi-entry graph cannot draw a path (§3 L7)")
    entry = entries[0]
    # reachability from entry
    visited, stack = {entry}, [entry]
    while stack:
        cur = stack.pop()
        for e in forward:
            if e["from"] == cur and e["to"] not in visited:
                visited.add(e["to"])
                stack.append(e["to"])
    unreachable = sorted(nodes - visited)
    if unreachable:
        raise ValueError(
            f"profile {pid!r} workflow L7: nodes unreachable from entry "
            f"{entry!r}: {unreachable} — island nodes are red (§3 L7)")
    # every node reaches some terminal (no forward out-edges)
    has_out = {e["from"] for e in forward}
    terminals = nodes - has_out
    # a node reaches a terminal iff it can forward-reach some terminal; in a
    # DAG every reachable node does, but check explicitly (faithful to text).
    adj = {}
    for e in forward:
        adj.setdefault(e["from"], []).append(e["to"])
    for n in sorted(nodes):
        seen, st = {n}, [n]
        reaches = False
        while st:
            cur = st.pop()
            if cur in terminals:
                reaches = True
                break
            for nxt in adj.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    st.append(nxt)
        if not reaches:
            raise ValueError(
                f"profile {pid!r} workflow L7: node {n!r} cannot reach any "
                f"terminal (no forward out-edges) (§3 L7)")
def _law_l8_ref_integrity(profile: Profile, pid: str) -> None:
    """L8 (§3:205-206, =G5 expanded): every ref in the v2 declaration must
    point at an EXISTING, id-carrying row (§3.0 matrix). RECORDED: the verbatim
    names completion/quality/artifact, but "=G5 expanded" + the §3.0 matrix give
    every ref slot an existence law — so L8 resolves ALL ref-carrying slots
    (node.check_ref/done_when/condition_ref, edge.condition_ref,
    artifact.condition_ref/carries, quality.enforced_by, completion.requires).
    carries kind=event → ArtifactKind name (ID format, OPEN set): format-only,
    no existence check (observation-side confirmation, §3.0:108-114).
    RECORDED: the check family is RESTORED minimally (Roy ruling, after
    the 12/12 full-cut): check: refs resolve against the workflow.checks
    id-carrying rows — L6's gate check_ref thereby has a resolution
    target. The remaining grammar observation families
    (claim/path/line/script) stay CUT — no id-carrying rows remain for
    them; refs of those kinds are red at this law.
    """
    wf = profile.workflow
    node_ids = _wf_node_ids(wf)
    artifact_ids = {r["id"] for r in wf.artifacts
                    if isinstance(r, (dict, MappingProxyType)) and "id" in r}
    quality_ids = {r["id"] for r in wf.quality
                   if isinstance(r, (dict, MappingProxyType)) and "id" in r}
    check_ids = {r["id"] for r in wf.checks
                 if isinstance(r, (dict, MappingProxyType)) and "id" in r}
    def resolves(kind: str, rid: str) -> bool:
        if kind == "node":
            return rid in node_ids
        if kind == "artifact":
            return rid in artifact_ids
        if kind == "quality":
            return rid in quality_ids
        # The check family is minimally RESTORED (Roy ruling): check:
        # resolves to the workflow.checks rows.
        if kind == "check":
            return rid in check_ids
        # the remaining grammar families are CUT (12/12 full-cut): claim:/
        # path:/line:/script: refs have no id-carrying rows left ->
        # unresolvable.
        return False

    def check_ref(ref, where):
        kind, _, rid = ref.partition(":")
        if not resolves(kind, rid):
            raise ValueError(
                f"profile {pid!r} workflow L8: {where} ref {ref!r} does not "
                f"point at an existing id-carrying row (§3.0/§3 L8)")

    def check_carries(row, where):
        carries = row.get("carries")
        if not isinstance(carries, (dict, MappingProxyType)):
            return  # value-domain pass already reds a malformed carries
        kind = carries.get("kind")
        ref = carries.get("ref")
        if kind == "event":
            return  # ArtifactKind name: open set, observation-side existence
        if not resolves(kind, ref):
            raise ValueError(
                f"profile {pid!r} workflow L8: {where} carries "
                f"{kind!r}:{ref!r} does not point at an existing id-carrying "
                f"row (§3.5/§3 L8)")

    for i, n in enumerate(wf.nodes):
        if not isinstance(n, (dict, MappingProxyType)):
            continue
        for ref in n.get("done_when", ()) or ():
            check_ref(ref, f"nodes[{i}].done_when")
        for ref in n.get("check_ref", ()) or ():
            check_ref(ref, f"nodes[{i}].check_ref")
        if "condition_ref" in n:
            check_ref(n["condition_ref"], f"nodes[{i}].condition_ref")
    for i, e in enumerate(wf.edges):
        if isinstance(e, (dict, MappingProxyType)) and "condition_ref" in e:
            check_ref(e["condition_ref"], f"edges[{i}].condition_ref")
    for i, a in enumerate(wf.artifacts):
        if not isinstance(a, (dict, MappingProxyType)):
            continue
        if "condition_ref" in a:
            check_ref(a["condition_ref"], f"artifacts[{i}].condition_ref")
        check_carries(a, f"artifacts[{i}]")
    for i, q in enumerate(wf.quality):
        if isinstance(q, (dict, MappingProxyType)) and "enforced_by" in q:
            check_ref(q["enforced_by"], f"quality[{i}].enforced_by")
    completion = wf.completion
    if isinstance(completion, (dict, MappingProxyType)):
        for ref in completion.get("requires", ()) or ():
            check_ref(ref, "completion.requires")
def _law_l10_out_shapes(wf, pid: str) -> None:
    """L10 (§3:209-218): a non-gate/fork node's FORWARD out-edges (structural
    = sequential|branch; parallel markers are L3's, recorded) must match one
    of four forms: (a) exactly one sequential; (b) >=1 all branch; (c) the
    skip diamond D(u,m,t) — exactly two sequential outs u→m and u→t where m
    is kind=task, requiredness=optional, has exactly one forward in-edge (from
    u) and exactly one forward out-edge (m→t, unmarked sequential), t∉{u,m},
    and none of the three diamond edges carries on=/condition_ref. Any other
    multi-out shape (implicit branch / AND-convergence confusion) = red. fork
    → L3, gate → L6."""
    nodes = {r["id"]: r for r in wf.nodes
             if isinstance(r, (dict, MappingProxyType)) and "id" in r}
    kinds = {nid: r.get("kind", "task") for nid, r in nodes.items()}

    def structural_outs(nid):
        return [e for e in wf.edges
                if e["from"] == nid
                and e["kind"] in _STRUCTURAL_EDGE_KINDS]

    def forward_edges(nid, key):
        return [e for e in wf.edges if _is_forward(e) and e[key] == nid]

    for u in sorted(nodes):
        if kinds.get(u) in ("gate", "fork"):
            continue
        outs = structural_outs(u)
        n = len(outs)
        if n == 0:
            continue  # terminal — legal
        ks = [e["kind"] for e in outs]
        if n == 1 and ks[0] == "sequential":
            continue  # (a)
        if all(k == "branch" for k in ks):
            continue  # (b)
        if n == 2 and all(k == "sequential" for k in ks):
            targets = [e["to"] for e in outs]
            diamond = False
            for m in targets:
                others = [x for x in targets if x != m]
                if not others:
                    continue
                t = others[0]
                if u in (m, t):
                    continue
                mn = nodes.get(m)
                if mn is None or mn.get("kind", "task") != "task":
                    continue
                if mn.get("requiredness") != "optional":
                    continue
                m_in = forward_edges(m, "to")
                if len(m_in) != 1 or m_in[0]["from"] != u:
                    continue
                m_out = forward_edges(m, "from")
                if (len(m_out) != 1 or m_out[0]["to"] != t
                        or m_out[0]["kind"] != "sequential"):
                    continue
                diamond_edges = [e for e in outs if e["to"] in (m, t)]
                diamond_edges.append(m_out[0])
                if any("on" in e or "condition_ref" in e
                       for e in diamond_edges):
                    continue
                diamond = True
                break
            if diamond:
                continue  # (c)
        raise ValueError(
            f"profile {pid!r} workflow L10: node {u!r} (kind="
            f"{kinds.get(u)!r}) has {n} structural forward out-edge(s) "
            f"{[(e['from'], e['to'], e['kind']) for e in outs]} — must match "
            f"one of: (a) one sequential, (b) all branch, (c) skip diamond "
            f"D(u,m,t); fork→L3, gate→L6 (§3 L10)")


def _lint_v2_graph(profile: Profile, pid: str) -> None:
    """Driver: run the registered-graph laws at the register door. The shape
    laws (L1–L7, L10) need a DECLARED graph (nodes or edges); L8 needs any
    declared ref surface. Absent slots are the absence law's, never a law's
    (spec §2). Law order is numeric with L2 before L7 (cycle names L2)."""
    wf = profile.workflow
    if wf is None:
        return
    has_graph = bool(wf.nodes or wf.edges)
    has_refs = bool(wf.nodes or wf.edges or wf.artifacts or wf.quality
                    or wf.completion)
    if has_graph:
        _law_l1_endpoints(profile, pid)
        _law_l2_forward_dag(wf, pid)
        _law_l3_fork_join(wf, pid)
        _law_l4_backward_edges(wf, pid)
        _law_l5_branch_conditions(wf, pid)
        _law_l6_gates(profile, wf, pid)
        _law_l7_reachability(wf, pid)
        _law_l8_ref_integrity(profile, pid)
        _law_l10_out_shapes(wf, pid)
    elif has_refs:
        _law_l8_ref_integrity(profile, pid)


#: v2 workflow row-slots (array-of-tables) validated against FIELD_DOMAINS.
_V2_ROW_SLOTS = ("nodes", "edges", "artifacts", "quality", "checks", "roles")

#: v2 meta scalar/list slots validated against FIELD_DOMAINS (the inline
#: provenance table is handled separately as a row-slot-style table).
_V2_META_SCALARS = ("description", "purpose", "applicability", "groups",
                    "reserved_groups", "project")


def _lint_v2_declarations(profile: Profile, pid: str) -> None:
    """The v2 declaration face of validate(): v1-forbidden-in-v2, the
    table-driven slot validation (structure→presence→value, single source),
    the L9 float scan, then the graph laws. Pure extension — the v1 law above
    is untouched and built-ins (v1 slots, absent v2) pass unchanged."""
    meta = profile.meta
    wf = profile.workflow

    # --- v1-forbidden-in-v2 (mixed write == red) ---
    if meta is not None and meta.version >= 2:
        leaked = sorted(s for s in V1_LEGACY_META_SLOTS
                        if getattr(meta, s, None))
        if leaked:
            raise ValueError(
                f"profile {pid!r} meta: v1 legacy slot(s) {leaked} are "
                f"FORBIDDEN in a v2 meta file (version >= 2) — mixed write "
                f"== red (roster §6.1:468)")
    if wf is not None and wf.version >= 2:
        leaked = sorted(s for s in V1_LEGACY_WORKFLOW_SLOTS
                        if getattr(wf, s, None))
        if leaked:
            raise ValueError(
                f"profile {pid!r} workflow: v1 legacy slot(s) {leaked} are "
                f"FORBIDDEN in a v2 workflow file (version >= 2) — mixed "
                f"write == red (roster §6.1:534)")

    # --- L9 declaration-binary float scan: runs BEFORE every value-domain
    # pass so a continuous (float) quantity names L9, not a generic type
    # error (the declaration surface admits only discrete str/int/bool). ---
    _lint_l9(profile, pid)

    # --- meta v2 scalar/list slots (table-driven, single source) ---
    if meta is not None:
        for slot in _V2_META_SCALARS:
            value = getattr(meta, slot)
            if value is None or value == ():
                continue  # absence law: not declared
            spec = FIELD_DOMAINS["meta"][slot]
            _check_v2_value(pid, f"meta.{slot}", value, spec)
        if meta.provenance is not None:
            _check_v2_row_table(pid, "meta", "provenance",
                                meta.provenance, row_slot=False)
        # K5 (§4a): view_hints rows — the DECLARED form is a table with
        # CLOSED keys (FIELD_DOMAINS meta.view_hints, single source).
        # Table rows are validated field-by-field; a loose scalar row is
        # the RETIRED v1 placeholder form: tolerated in v1 files (the
        # pure-extension law — the M1 fixture shape), RED in v2 files
        # (version >= 2 must declare the activated table form).
        if meta.view_hints:
            loose = [r for r in meta.view_hints
                     if not isinstance(r, (dict, MappingProxyType))]
            if loose and meta.version >= 2:
                raise ValueError(
                    f"profile {pid!r} meta.view_hints: v2 rows must be "
                    f"tables with closed keys (lane_by/layout/tone/"
                    f"emphasize) — the §4a activation closed the "
                    f"vocabulary; loose scalar rows are the retired v1 "
                    f"placeholder, got {loose!r}")
            tables = tuple(r for r in meta.view_hints
                           if isinstance(r, (dict, MappingProxyType)))
            if tables:
                _check_v2_row_table(pid, "meta", "view_hints", tables,
                                    row_slot=True)

    # --- workflow v2 row slots + inline completion (table-driven) ---
    if wf is not None:
        for slot in _V2_ROW_SLOTS:
            rows = getattr(wf, slot)
            if not rows:
                continue  # absence law
            _check_v2_row_table(pid, "workflow", slot, rows, row_slot=True)
            _check_v2_id_uniqueness(pid, "workflow", slot, rows)
        if wf.completion is not None:
            _check_v2_row_table(pid, "workflow", "completion",
                                wf.completion, row_slot=False)
            # completion.requires is required AND >=1 (roster §6.1:532)
            req = wf.completion.get("requires")
            if isinstance(req, (list, tuple)) and len(req) == 0:
                raise ValueError(
                    f"profile {pid!r} workflow.completion.requires: must "
                    f"carry >=1 ref (§6.1:532)")

    # --- registered-graph laws L1–L10 ---
    _lint_v2_graph(profile, pid)
def validate(profile: Profile) -> None:
    """The declaration-door lint (spec §4 rule 2, narrowed after the 12/12
    full-cut): the meta structure laws + the v2 declaration-slot table laws
    + the graph laws L1–L10. Raises ValueError on the first defect;
    returns None when the profile is legal. The identity/grammar/conformance/
    gating blocks are CUT — the Profile carries only meta + workflow."""
    if not isinstance(profile, Profile):
        raise ValueError(
            f"validate() takes a Profile, got {type(profile).__name__}")
    meta = profile.meta
    if meta is None:
        raise ValueError(
            "profile has no meta block — without an id it cannot be "
            "declared (spec §2: absent meta means no id)")
    _require_int_version("meta", meta.version)
    if not isinstance(meta.id, str) or not _KEBAB_RE.match(meta.id):
        raise ValueError(
            f"profile meta.id must be a kebab-string "
            f"(^[a-z0-9]+(-[a-z0-9]+)*$), got {meta.id!r}")
    stab_values = FIELD_DOMAINS["meta"]["stability"]["values"]
    if meta.stability not in stab_values:
        raise ValueError(
            f"profile {meta.id!r} meta.stability must be one of "
            f"{sorted(stab_values)}, got {meta.stability!r}")
    if profile.workflow is not None:
        blk = profile.workflow
        _require_int_version("workflow", blk.version)
        if not isinstance(blk.phases, (dict, MappingProxyType)):
            raise ValueError(
                f"profile {meta.id!r} workflow.phases must be a dict "
                f"{{name: description}}, got {type(blk.phases).__name__}")
        if not isinstance(blk.phase_order, tuple) or not all(
                isinstance(n, str) for n in blk.phase_order):
            raise ValueError(
                f"profile {meta.id!r} workflow.phase_order must be a "
                f"tuple of phase names (bootstrap/meta are reserved "
                f"groups), got {blk.phase_order!r}")
    # K2 (Profile-Spec §9 K2): the v2 declaration face — workflow/meta v2
    # slots + the registered-graph laws L1–L10.
    _lint_v2_declarations(profile, meta.id)
