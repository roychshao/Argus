"""Methodology Evidence Profiles — the registration mechanism (v0.0.10 M1;
first full profile: superpowers, M2).

What this package is
--------------------
The SPECIFICATION + REGISTRY halves of the owner-ruled pattern (Strategy +
Specification + Registry, SPL variability discipline; owner ruling
2026-12-07, docs/instructions/2026-12-06-v009-owner-decisions.txt). One
``Profile`` is the unified registration unit for EVERYTHING descriptive
about a methodology in Argus — identity carriers, observation grammars,
workflow descriptors, presentation hints, conformance pins, and the
gate declaration — as pure data. Formal spec:
``docs/architecture/methodology-evidence-profile.md`` (六段 contract, §2).
Gate law: ``contracts/semantic-pipeline.md`` §18 (observation gating) and
§19 (profile registration — the law this module implements).

One sentence law (spec §1): 純資料＋純 matcher；它不做判定，判定者讀它.
Profiles carry no judgment. Nothing here reads events, classifies runs,
or touches the identity plane's resolution ladder.

Six blocks, all optional, each independently versioned (owner ruling 3:
「blocks 模組化、可缺席、各自獨立版本化」). A block set to ``None`` is
ABSENT — absence closes that plane (UI column absent, never null/empty —
iron law 2). ``meta`` absent means the profile has no id and MUST NOT be
registered (spec §2).

Carrier ruling (owner 12/07): pure-Python modules
``argus/profiles/<profile-id>.py`` — stdlib imports plus the EXTRACTION
edge §20 legalizes: a ported profile may import the pure grammar leaves
(``argus.evidence_grammar`` / ``argus.check_grammars``) to derive its
grammar rows (extraction, not duplication — no second source of truth
for the same values); zero I/O; MUST NOT import ``argus.backend``/
``argus.runtimes``/``argus.adapters`` (the lint's closed roster — an
``argus.steps`` import from a profile module would PASS the lint and is
forbidden only by this sentence; M1 review minor 4). No YAML/TOML loader
and NO runtime schema validator until an external author exists (phase-2
report §7 item 2; the tests-only-jsonschema separation of
tests/test_contracts.py is load-bearing). M1 shipped the MECHANISM; M2
lands the first full profile (``argus/profiles/superpowers.py``), whose
six blocks are EXTRACTED from the five scattered sources
(docs/architecture/methodology-migration.md §1).

Registration-time validation ("註冊即 lint", spec §4 rule 2) raises
ValueError at ``register()`` — the house precedent is
``runtimes_registry.register`` refusing shadowed fingerprints. After a
successful registration, read faces trust the table: nothing validates
at query time. Trust implies FROZEN: ``register()`` (and the registry's
6th-slice door) run ``freeze()`` right after the lint passes, replacing
every block slot with a read-only view of the SAME data (slot rebind and
row rebind through the Profile raise; the module-level grammar tables
the rows were extracted from stay governed by their own verbatim pins —
§20). The conformance block's test_id EXISTENCE law (spec §4 rule 2's
last clause) is enforced at pytest collection time by the conformance
suite (tests/test_v010_m2_port.py), not by register() — I/O at register
time would break the pure-carrier ruling (M1 review minor 1 deferral,
scoped here per the §20 append).
"""
import re
from dataclasses import dataclass, field, fields as _fields
from types import MappingProxyType

__all__ = [
    "MetaBlock", "IdentityBlock", "GrammarBlock", "WorkflowBlock",
    "ConformanceBlock", "GatingBlock", "Profile", "OBSERVATION_GATES",
    "STABILITIES", "validate", "freeze", "register", "unregister", "get",
    "profile_ids", "PROFILES", "has_grammar", "grammar_profile_ids",
]

# ------------------------------------------------------------ legal rosters

#: §18's two values — the observation_gate slot's closed vocabulary.
OBSERVATION_GATES = frozenset({"identity_scoped", "grammar_scoped"})

#: OTel-style three-level stability marker (spec §2 meta block).
STABILITIES = frozenset({"development", "candidate", "stable"})

#: kebab-string id grammar (spec §2: ``id: <kebab-string>`` = the ADR-0003
#: open value-domain's registration anchor).
_KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

# ------------------------------------------------------- row slot rosters ---
# Grammar rows are dicts; the roster is the law: an unknown key is a typo
# that silently never matches — refuse at registration, not at observation.

_ROW_SLOTS: dict[str, dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = {
    # block -> row-slot -> (required keys, optional keys)
    "identity": {
        "fingerprints": (("pattern", "cite"), ("event_scope",)),
    },
    "grammar": {
        "contract_paths": (("pattern", "cite"), ()),
        "lines": (("kind", "pattern", "cite"), ()),
        "scripts": (("name", "invoke_pattern", "cite"), ("task_arg",)),
        "claims": (("kind", "pattern", "cite"), ()),
        "checks": (("check", "tool", "pattern"), (
            "requires_zero_failure", "cite")),
    },
    "conformance": {
        "pins": (("grammar_row", "test_id"), ()),
        "counterexamples": (("rule", "test_id"), ()),
    },
}

#: which row keys hold a regex that must compile, per block/slot
_REGEX_SLOTS: dict[str, dict[str, tuple[str, ...]]] = {
    "identity": {"fingerprints": ("pattern",)},
    "grammar": {
        "contract_paths": ("pattern",),
        "lines": ("pattern",),
        "scripts": ("invoke_pattern",),
        "claims": ("pattern",),
        "checks": ("pattern",),
    },
}


# ------------------------------------------------------------- the blocks ---

@dataclass(frozen=True)
class MetaBlock:
    """身分與呈現段：id、穩定度、標籤、視圖提示。缺席＝整個 profile 無 id,
    不得註冊（spec §2）。"""
    version: int
    id: str
    stability: str = "development"
    display_name: str | None = None
    labels: dict = field(default_factory=dict)
    view_hints: tuple = ()


@dataclass(frozen=True)
class IdentityBlock:
    """身分載體段：指紋 regex 行＋declared 資格。空 fingerprints ＝無指紋
    方法論（Path B 的合法常態）。只有本段的指紋可餵 methodology 欄
    （spec §3：其他段永不作為身分輸入）。"""
    version: int
    fingerprints: tuple = ()          # rows: {pattern, cite, event_scope?}
    declared_ok: bool = False


@dataclass(frozen=True)
class GrammarBlock:
    """觀測語法段：contract paths / ledger lines / scripts / claims / checks
    —「認行形不讀心」的五族決定性語法行，逐行自帶 cite（法律出處）。"""
    version: int
    contract_paths: tuple = ()        # rows: {pattern, cite}
    lines: tuple = ()                 # rows: {kind, pattern, cite}
    scripts: tuple = ()               # rows: {name, invoke_pattern, task_arg?, cite}
    claims: tuple = ()                # rows: {kind, pattern, cite}
    checks: tuple = ()                # rows: {check, tool, pattern, requires_zero_failure}


@dataclass(frozen=True)
class WorkflowBlock:
    """工作流描述子段：phases、phase_order、skill_steps、evidence_classes。
    無編號步驟者如實 stage-direct，不杜撰（spec §2）。"""
    version: int
    phases: dict = field(default_factory=dict)
    phase_order: tuple = ()
    skill_steps: dict = field(default_factory=dict)
    evidence_classes: tuple = ()


@dataclass(frozen=True)
class ConformanceBlock:
    """一致性釘段：每語法行↔每 pin test（TCK 式 coverage）、每規則≥1條
    近反例、逐字抽取出處。test_id 的 pytest 收集期存在性校驗（spec §4
    rule 2 末項）由 conformance 套件在收集期執行（M1 review minor 1 的
    deferral scope，經 §20 明文）——register() 保持零 I/O。"""
    version: int
    pins: tuple = ()                  # rows: {grammar_row, test_id}
    counterexamples: tuple = ()       # rows: {rule, test_id}
    provenance: str | None = None


@dataclass(frozen=True)
class GatingBlock:
    """觀測閘門宣告段：§18 兩值。缺席＝identity_scoped（現行 §15 法律）。"""
    version: int
    observation_gate: str = "identity_scoped"


@dataclass(frozen=True)
class Profile:
    """The unified registration unit — a dataclass of six optional data
    blocks (spec §2 shape). Pure data: no methods beyond object machinery,
    no I/O, no judgment. Typed slots mirror the RuntimeSpec precedent
    (runtimes_registry.py:199-209)."""
    meta: MetaBlock | None = None
    identity: IdentityBlock | None = None
    grammar: GrammarBlock | None = None
    workflow: WorkflowBlock | None = None
    conformance: ConformanceBlock | None = None
    gating: GatingBlock | None = None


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


def _check_rows(block_name: str, slot: str, rows) -> None:
    required, optional = _ROW_SLOTS[block_name][slot]
    if not isinstance(rows, tuple):
        raise ValueError(
            f"profile block {block_name!r}.{slot}: rows must be a tuple "
            f"of dicts, got {type(rows).__name__}")
    for i, row in enumerate(rows):
        if not isinstance(row, (dict, MappingProxyType)):
            # M2 freeze law: re-validating an ALREADY-REGISTERED profile
            # (the registry door replays the lint on every spec merge)
            # sees the frozen read-only VIEWS — same values, same law.
            raise ValueError(
                f"profile {block_name}.{slot}[{i}]: row must be a dict, "
                f"got {type(row).__name__}")
        missing = [k for k in required if k not in row]
        if missing:
            raise ValueError(
                f"profile {block_name}.{slot}[{i}]: missing required "
                f"slot(s) {missing} — legal roster is "
                f"{sorted(set(required) | set(optional))}")
        unknown = [k for k in row if k not in required and k not in optional]
        if unknown:
            raise ValueError(
                f"profile {block_name}.{slot}[{i}]: unknown slot name(s) "
                f"{unknown} — a typo here silently never matches; legal "
                f"roster is {sorted(set(required) | set(optional))}")
        for key in _REGEX_SLOTS.get(block_name, {}).get(slot, ()):
            pattern = row[key]
            if not isinstance(pattern, str) or not pattern:
                raise ValueError(
                    f"profile {block_name}.{slot}[{i}].{key}: must be a "
                    f"non-empty regex string, got {pattern!r}")
            try:
                re.compile(pattern)
            except re.error as exc:
                raise ValueError(
                    f"profile {block_name}.{slot}[{i}].{key}: regex does "
                    f"not compile: {pattern!r} ({exc})") from None
        if "cite" in required:
            cite = row["cite"]
            if not isinstance(cite, str) or not cite.strip():
                raise ValueError(
                    f"profile {block_name}.{slot}[{i}].cite: must be a "
                    f"non-empty provenance string — every "
                f"grammar row carries its legal source (spec §4 rule 2), "
                f"got {cite!r}")
        if "test_id" in row and (not isinstance(row["test_id"], str)
                                 or not row["test_id"].strip()):
            raise ValueError(
                f"profile {block_name}.{slot}[{i}].test_id: must be a "
                f"non-empty test id string, got {row['test_id']!r}")


def validate(profile: Profile) -> None:
    """Register-time structural lint (spec §4 rule 2). Raises ValueError on
    the first defect; returns None when the profile is legal. This is the
    ONLY validation point — read faces trust the table afterwards (§19:
    zero runtime schema validators)."""
    if not isinstance(profile, Profile):
        raise ValueError(
            f"register() takes a Profile, got {type(profile).__name__}")
    meta = profile.meta
    if meta is None:
        raise ValueError(
            "profile has no meta block — without an id it cannot be "
            "registered (spec §2: absent meta means no id, no registration)")
    _require_int_version("meta", meta.version)
    if not isinstance(meta.id, str) or not _KEBAB_RE.match(meta.id):
        raise ValueError(
            f"profile meta.id must be a kebab-string "
            f"(^[a-z0-9]+(-[a-z0-9]+)*$), got {meta.id!r}")
    if meta.stability not in STABILITIES:
        raise ValueError(
            f"profile {meta.id!r} meta.stability must be one of "
            f"{sorted(STABILITIES)}, got {meta.stability!r}")
    if profile.identity is not None:
        blk = profile.identity
        _require_int_version("identity", blk.version)
        _check_rows("identity", "fingerprints", blk.fingerprints)
        if not isinstance(blk.declared_ok, bool):
            raise ValueError(
                f"profile {meta.id!r} identity.declared_ok must be a bool, "
                f"got {blk.declared_ok!r}")
    if profile.grammar is not None:
        blk = profile.grammar
        _require_int_version("grammar", blk.version)
        for slot in ("contract_paths", "lines", "scripts", "claims",
                     "checks"):
            _check_rows("grammar", slot, getattr(blk, slot))
    if profile.workflow is not None:
        blk = profile.workflow
        _require_int_version("workflow", blk.version)
        if not isinstance(blk.phases, (dict, MappingProxyType)):
            # frozen-view tolerance, same law as _check_rows rows
            raise ValueError(
                f"profile {meta.id!r} workflow.phases must be a dict "
                f"{{name: description}}, got {type(blk.phases).__name__}")
        if not isinstance(blk.phase_order, tuple) or not all(
                isinstance(n, str) for n in blk.phase_order):
            raise ValueError(
                f"profile {meta.id!r} workflow.phase_order must be a "
                f"tuple of phase names (bootstrap/meta are reserved "
                f"groups), got {blk.phase_order!r}")
    if profile.conformance is not None:
        blk = profile.conformance
        _require_int_version("conformance", blk.version)
        for slot in ("pins", "counterexamples"):
            _check_rows("conformance", slot, getattr(blk, slot))
    if profile.gating is not None:
        blk = profile.gating
        _require_int_version("gating", blk.version)
        if blk.observation_gate not in OBSERVATION_GATES:
            raise ValueError(
                f"profile {meta.id!r} gating.observation_gate must be one "
                f"of §18's two values {sorted(OBSERVATION_GATES)}, "
                f"got {blk.observation_gate!r}")


# ------------------------------------------------------------- freeze ------
# Trust-after-register (contracts §19) presumes the registered object is
# actually immutable where it matters: every block slot becomes a
# read-only VIEW of the same data (M1 review minor 3, closed here). No
# copies of grammar row dicts — MappingProxyType wraps the ORIGINAL dict,
# so the extraction's single-source law holds (the values seen through
# the profile are literally the values in the module tables); slot
# rebind and row rebind through the Profile raise TypeError. Lists in
# tuple slots convert to tuples (an immutable sequence of the same
# elements); lists nested INSIDE shared row dicts are module data,
# governed by their own verbatim pin tests. Idempotent.

def _freeze_value(v):
    if isinstance(v, MappingProxyType):
        return v                            # already frozen (idempotent)
    if isinstance(v, dict):
        return MappingProxyType(v)          # a view, not a copy
    if isinstance(v, list):
        return tuple(v)
    if isinstance(v, tuple):
        return tuple(_freeze_value(x) for x in v)
    return v


def freeze(profile: Profile) -> Profile:
    """Replace every block slot with a read-only view (§19 trust law /
    contracts §20; run by BOTH registration doors right after the lint).
    Returns the SAME Profile object — object identity across doors is
    the M1 seam law and must not be disturbed."""
    if not isinstance(profile, Profile):
        raise ValueError(
            f"freeze() takes a Profile, got {type(profile).__name__}")
    for blk in (profile.meta, profile.identity, profile.grammar,
                profile.workflow, profile.conformance, profile.gating):
        if blk is None:
            continue
        for f in _fields(blk):
            current = getattr(blk, f.name)
            frozen = _freeze_value(current)
            if frozen is not current:
                object.__setattr__(blk, f.name, frozen)
    return profile


# ------------------------------------------------------------ the registry ---

#: profile id -> Profile. THE live table (same object across accessor
#: calls — same binding mechanics as _FINGERPRINTS/_WORKFLOWS in
#: runtimes_registry.py; that registry's per-runtime ``profiles`` slice
#: merges into THIS one table: one source of truth, §19).
PROFILES: dict[str, Profile] = {}


def register(profile: Profile, *, runtime_id: str | None = None) -> None:
    """Public registration API (the direct door; runtime-carried profiles
    join through the registry's 6th slice, which lands in the SAME table).
    Validates at registration time — a defect raises ValueError before
    anything is stored. Re-registering the identical object under its own
    id is a no-op; a DIFFERENT profile claiming a live id is refused
    (shadowing is the birthplace of attribution bugs — the house rule
    from fingerprints/workflows, spec §4 rule 1; the registry's slice
    path carries the richer owner-attribution message).

    VALIDATE -> FREEZE -> STORE (the §19 order: a defect raises before the
    object is touched; a stored profile is always frozen).

    ``runtime_id`` is a provenance stamp in the error text only — the
    id is the single key, the carrier runtime is never a second axis."""
    validate(profile)
    freeze(profile)
    pid = profile.meta.id
    existing = PROFILES.get(pid)
    if existing is not None and existing is not profile:
        raise ValueError(
            f"profile id {pid!r} is already registered to a different "
            f"profile"
            + ("" if runtime_id is None else f" (registering runtime "
               f"{runtime_id!r} slice)")
            + " — pick a distinct profile id")
    PROFILES[pid] = profile


def unregister(profile_id: str) -> Profile | None:
    """Remove one profile (test seam for mutation proofs — mirrors
    runtimes_registry.unregister; honest degradation after removal is the
    §18/§19 law, not an error). Returns the profile or None."""
    return PROFILES.pop(profile_id, None)


def get(profile_id: str) -> Profile | None:
    """Lookup by id. None means NOT REGISTERED — callers degrade honestly
    (§18: an unregistered profile's grammar_scoped face renders nowhere);
    never guess, never raise."""
    return PROFILES.get(profile_id)


def profile_ids() -> list[str]:
    return sorted(PROFILES)


def has_grammar(profile: "Profile") -> bool:
    """THE grammar-capability predicate (v0.0.10 M7, DEBT.md pool 1): a
    profile claims an evidence face exactly when its grammar block is
    present. Single home of the predicate — the gate face
    (steps.evidence_plane_open, contracts §20) and the derived roster
    below read the SAME law, so the two lanes can never drift."""
    return profile.grammar is not None


def grammar_profile_ids() -> frozenset[str]:
    """Derived view over the LIVE table (M7 「註冊即出欄」): the ids of
    REGISTERED profiles whose grammar block is present. Computed at
    every call — registration appears, withdrawal disappears, no
    hand-maintained list exists anywhere. This is the successor of the
    retired static ``EVIDENCE_METHODOLOGIES`` frozenset (kept as the
    compatibility face via ``argus/evidence_grammar.py`` module
    __getattr__); the grammar_scoped extension lane (P-091) reads it."""
    return frozenset(pid for pid, prof in PROFILES.items()
                     if has_grammar(prof))
