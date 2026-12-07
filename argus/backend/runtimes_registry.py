"""The RuntimeRegistry — single dispatch point for per-runtime integrations
(v0.0.4 blade 1/5, Task 1; design spec §1 ruling: Strategy + Registry ONLY).

What this module is
-------------------
``runtime_id -> RuntimeSpec``: one explicit registration table for the four
things a runtime integration provides (design spec §1's inventory made
callable):

1. a READER   — ``read(home, dataset_id)`` streams raw event dicts (the
   historical-import shape; storage-policy §1 keeps payloads verbatim),
2. a NORMALIZER — ``canonicalize(raw)`` derives 0..n canonical events per raw
   row (the CanonicalEvent dict shape frozen by contracts/; event_id/seq are
   assigned by the importer, rulings R1/R4),
3. an ACTIVITY MAP — ``maps/<runtime>.toml``-shaped data plus its
   ``mapping_version`` (§Mapping closed-vocabulary rules live HERE, in the
   registry, because they are contract rules, not runtime code),
4. a FINGERPRINT slice — adapter-id -> marker regex, contributed to
   ``interpretation.FINGERPRINTS`` (§Evidence of semantic-pipeline.md; the
   patterns ride the runtime that hosts the methodology markers),
5. a WORKFLOW slice — adapter-id -> methodology workflow descriptor
   (skill -> phase dict), contributed to ``workflows()`` (v0.0.6 §5.1;
   the descriptor rides the runtime that hosts the methodology, exactly
   like the fingerprint, and query-time derivation reads it there).
6. a PROFILE slice — profile-id -> Methodology Evidence Profile
   (v0.0.10 M1; the unified registration unit of
   docs/architecture/methodology-evidence-profile.md, contracts §19).
   Same merge/conflict/withdraw mechanics as 4 and 5, keyed by the
   profile's own ``meta.id``; structural validation happens at register
   time through ``argus.profiles.validate`` (零 runtime schema validator)
   and the live table is ``argus.profiles.PROFILES`` — one source of
   truth, this file only merges into it.

Plus the deterministic helpers the import door needs to stay runtime-agnostic
(``native_type_of``, ``context_from_raws``, ``row_order``, ``warn``).

What the registry is NOT
------------------------
No template method, no plugin framework, no entry-point scanning (design §1
pattern ruling — the pipeline stages are frozen by contracts/; a registry
lookup is the whole pattern). No dynamic discovery: registration is an
explicit ``register(spec)`` call. The built-in Hermes integration registers
through the SAME public API a third party uses: ``argus/backend/normalizers/
hermes.py`` calls ``register()`` at its module tail (self-registration).
Chosen OVER explicit wiring inside this file for one reason: wiring here
would make the registry import its registrants, which (a) inverts the
dependency the import-direction lint exists to protect and (b) creates a
module-import cycle between registry and normalizer. The bottom ``import``
of ``.normalizers`` is the only concession, and it triggers registration —
it never touches registry-internal names.

Import direction (tests/test_import_direction.py enforces)
----------------------------------------------------------
This file is the ONLY module under ``argus/backend/`` allowed to import
``argus.runtimes.*`` / ``argus.adapters.*`` (the two crossing imports below).
Core pipeline modules (ingest, importer, interpretation, query, app) route
every runtime-specific question through ``lookup()`` / ``tool_map_for()`` /
``fingerprints()`` / ``workflows()``; per-runtime bridge modules
(normalizers/<runtime>.py)
reach runtime internals only through the accessor bridges below
(``runtime_module``, ``adapter_marker``, ``adapter_workflow``) so the
crossing stays in one file.

Honest degradation: an unregistered runtime id never crashes the pipeline.
Ingest stores canonical facts as received (raw_ref/dataset planes are
runtime-free), ``_assign_activity`` skips (no map), fingerprint resolution
sees no slice (methodology -> ``unrecognized``), the API surfaces the runs
as facts without interpretation. Only the historical-import door
(``importer.import_home``) needs a reader and refuses with a clear
ValueError — import cannot invent rows it has no reader for.
"""
import re
import tomllib
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

# ---------------------------------------------- THE single crossing point ---
# tests/test_import_direction.py: no other module under argus/backend/ may
# import these packages; everything below this line is bridge or mechanism.
from ..adapters.superpowers import WORKFLOW, _MARKER_RE
from ..runtimes import hermes as _hermes_runtime_module
# --------------------------------------------------------------------------

# --------------------------------------------------------- profile seam ---
# argus.profiles is a PURE-DATA LEAF (stdlib-only; the lint in
# tests/test_import_direction.py guards the reverse direction — profiles
# may never import backend). Crossing here is the legal direction: the
# registry merges runtime-carried profile slices into the ONE live table
# owned by that package (§19: single source of truth).
from .. import profiles as _profiles_pkg
# --------------------------------------------------------------------------

__all__ = ["RuntimeSpec", "RUNTIMES", "register", "unregister", "lookup",
           "spec_ids", "fingerprints", "workflows", "profiles",
           "tool_map_for", "read_map_file", "runtime_module",
           "adapter_marker", "adapter_workflow", "skill_steps",
           "TOOL_ACTIVITY_KINDS", "CATEGORIES"]

#: canonical kinds whose payload.name indexes into activity_index (ruling R-J;
#: vocabulary-wide, not runtime-specific — any runtime's tool events index).
TOOL_ACTIVITY_KINDS = ("tool_call", "tool_result")

#: contracts/activity-taxonomy.md §Vocabulary closed set — an out-of-vocab
#: map value is treated as unlisted (=> UNKNOWN), contracts/activity-
#: taxonomy.md §Mapping. Lives here (was normalizers/hermes.py) because the
#: registry now owns generic map loading; §Mapping failure is identical to
#: unlisted — classification is enhancement, never a precondition.
CATEGORIES = frozenset({
    "READ", "WRITE", "EXECUTE", "TEST", "VCS", "SPAWN", "REVIEW",
    "COMMUNICATE", "META", "UNKNOWN"})

#: adapter id -> marker regex, from the adapter crossing import above. The
#: registry never re-compiles: the object identity of _MARKER_RE is pinned
#: by tests/test_backend_interpretation.py (single source of truth).
#: M7 (DEBT.md pool 2): this bridge and the _ADAPTER_WORKFLOWS one below
#: are the ONLY hand-keyed rows left here, PROVEN to stay: the profile
#: row roster (contracts §19/§20) carries the marker as a PATTERN STRING,
#: while the identity plane binds the COMPILED OBJECT (M-3 pin:
#: interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE) and the
#: consumer normalizers/hermes.py:594-595 is the pure-read-plane red
#: line (spec §7.4 — a registration knife may not edit it). Deriving
#: either dict from PROFILES would recompile/rebuild a DIFFERENT object
#: and redden those pins — so these two rows are a documented minimal
#: artifact bridge, not a maintained list. The THIRD bridge (the step
#: table) lost its hand row in M7: the profile's workflow block carries
#: that very object, so skill_steps() reads the live table (註冊即出欄).
_ADAPTER_MARKERS = {"superpowers": _MARKER_RE}

#: adapter id -> workflow descriptor (skill -> phase dict), from the same
#: adapter crossing import. Object identity of WORKFLOW is pinned by
#: tests/test_superpowers_adapter.py + test_steps_pure.py (single source of
#: truth, v0.0.6 §5.1) — the registry never re-states the table. The
#: profile carries PHASES (phase -> description, derived from this dict)
#: but never the skill->phase table itself (§19 block roster), so this
#: bridge rides the same M7 proof as _ADAPTER_MARKERS above.
_ADAPTER_WORKFLOWS = {"superpowers": WORKFLOW}

#: adapter id -> the SKILL_STEPS step table. RETIRED AT M7 (DEBT.md
#: pool 2): the profile workflow block carries the SAME module object,
#: so skill_steps() below derives the mapping from the live profile
#: table — no hand row. The table itself still lives in the profile
#: module and is crossed nowhere else (test_v0071_detection's inertness
#: scan holds a fortiori: no shipped module names it anymore).

#: runtime id -> the bridge module object (reader hint). Third-party
#: runtimes have no entry here — the bridge exists only so the core's
#: crossing (Hermes's verified state.db probe internals) stays in this file.
_RUNTIME_MODULES: dict[str, object] = {"hermes": _hermes_runtime_module}


def runtime_module(runtime_id: str):
    """Bridge accessor: the ``argus.runtimes.<runtime_id>`` module object for
    a BUILT-IN runtime (used by normalizers/hermes.py instead of a forbidden
    direct import). KeyError for anything not crossing here by design."""
    return _RUNTIME_MODULES[runtime_id]


def adapter_marker(adapter_id: str):
    """Bridge accessor: the methodology adapter's marker regex object."""
    return _ADAPTER_MARKERS[adapter_id]


def adapter_workflow(adapter_id: str):
    """Bridge accessor: the methodology adapter's workflow descriptor
    (skill -> phase dict). v0.0.6 §5.1: mirrors adapter_marker — the table
    lives in the adapter seam and is crossed exactly once, here."""
    return _ADAPTER_WORKFLOWS[adapter_id]


@dataclass(frozen=True)
class RuntimeSpec:
    """The four-piece integration surface plus the import-door helpers.

    Field contract (docs/runtime-integration-guide.md walks a third party
    through each). A field may be None only where noted — None is a
    DELIBERATE opt-out ("this runtime has no history plane / no map / no
    fingerprints"), never a placeholder the pipeline fills in: where a stage
    would have used it, the pipeline degrades exactly as documented at
    module top. ``ingest_events`` itself never consults the reader/canonical
    fields (they belong to the importer); a live POST only needs the runtime
    id to match ``source.runtime`` for the activity hook.

    runtime_id
        string written verbatim into ``source.runtime``; every pipeline
        lookup keys on it.
    read(home, dataset_id) -> iterable of raw dicts | None
        historical reader (Strategy fn); None => this runtime declares NO
        history plane, ``import_home`` refuses it honestly. Raw dicts carry
        provisional ``raw_id`` (``raw://<dataset_id>/<fresh-id>``),
        ``received_at``, ``dataset_id``, ``native_id``, ``payload``
        (verbatim) and optional private ``context``. ``home`` is an opaque
        locator the runtime defines (a Hermes home dir; a fake may ignore it).
    canonicalize(raw) -> list of CanonicalEvent dicts (no event_id/seq)
        the raw->canonical map (§Mapping/R3 caps are the runtime's duty).
        Required whenever ``read`` is set (the importer canonicalizes every
        row it reads); may be None for a live-only runtime.
    native_type_of(payload) -> str | None
        the manifest key's type part, ``<native_type>:<native_id>`` (R1);
        None => the runtime does not use the manifest id-determinism path
        (its ``import_home`` cannot assign stable ids and must say so).
    context_from_raws(raws) -> dict
        rebuild canonicalize's cross-row context from raw rows alone —
        REQUIRED for the replay equation derive_all(raw) == canonical (RF3).
    row_order(raw) -> tuple
        R4 tiebreak rank; MUST return the comparable shape (int, float, str)
        so mixed-runtime sort keys never TypeError.
    warn(message) -> None
        the runtime's honest WARNINGS ledger (reliability-spec: refusals are
        logged, never swallowed).
    maps_dir / mapping_version
        activity map data (Strategy + data): ``maps_dir/<runtime_id>.toml``
        with ``[tool]`` + optional ``mapping_version``; ``mapping_version``
        is the fallback stamp when the toml carries none (activity-taxonomy
        §Version).
    fingerprints
        this runtime's slice of the methodology marker namespace, adapter id
        -> compiled regex (dict-slice). Registering an adapter id that
        already exists with a DIFFERENT pattern is refused (silently
        shadowing a fingerprint is how attribution bugs get born).
    workflows
        this runtime's slice of the methodology WORKFLOW namespace, adapter
        id -> descriptor dict (skill -> phase; v0.0.6 §5.1, additive). Same
        conflict rule as fingerprints, object-identity on the dict: an
        adapter id already owned by a DIFFERENT dict object is refused.
    profiles
        this runtime's slice of the METHODOLOGY PROFILE namespace, profile
        id -> argus.profiles.Profile (v0.0.10 M1, contracts §19 — the 6th
        piece, additive: runtimes that carry no profile simply have an
        empty dict here and the pipeline is byte-for-byte unchanged).
        Same conflict rule as the other slices, object-identity on the
        Profile: a profile id already owned by a DIFFERENT object is
        refused. Register-time structural validation runs through
        ``argus.profiles.validate`` — a malformed profile never lands.
    reader_hint
        provenance/debug string only — never used for dispatch (the runtime
        id is the single dispatch key; there is no second axis).
    """
    runtime_id: str
    canonicalize: Callable[[dict], list[dict]]
    read: Callable[[object, str], Iterable[dict]] | None = None
    native_type_of: Callable[[dict], str] | None = None
    context_from_raws: Callable[[list[dict]], dict] | None = None
    row_order: Callable[[dict], tuple] | None = None
    warn: Callable[[str], None] | None = None
    maps_dir: Path | None = None
    mapping_version: str = "v0"
    fingerprints: dict = field(default_factory=dict)
    workflows: dict = field(default_factory=dict)
    profiles: dict = field(default_factory=dict)
    reader_hint: str | None = None   # provenance string ONLY — never dispatch


RUNTIMES: dict[str, RuntimeSpec] = {}

#: aggregate of every registered spec's fingerprints slice — THE live object
#: interpretation.FINGERPRINTS is bound to (identity pinned by tests).
_FINGERPRINTS: dict[str, re.Pattern] = {}

#: aggregate of every registered spec's workflows slice (adapter id -> the
#: LIVE descriptor dict), same binding mechanics as _FINGERPRINTS: query-time
#: derivation reads it through workflows() and never re-imports adapters.
_WORKFLOWS: dict[str, dict] = {}

#: the LIVE profile table — NOT a second dict: this name binds the SAME
#: object argus.profiles.PROFILES owns (§19 single-source law: the direct
#: register() door and the runtime-slice door land in one table).
_PROFILES: dict[str, "_profiles_pkg.Profile"] = _profiles_pkg.PROFILES

#: maps/<runtime>.toml are pure data; one process-wide read per runtime
#: (the v0.0.3 cache, moved with the behavior).
_TOOL_MAP_CACHE: dict[str, tuple[dict[str, str], str]] = {}


def register(spec: RuntimeSpec) -> None:
    """Public registration API — the ONLY way a runtime joins the pipeline
    (built-ins and third parties call this SAME function). Re-registering a
    runtime_id replaces the spec atomically: every slice is validated
    first (fingerprints/workflows conflict roster, then the profiles
    slice: argus.profiles.validate + key/meta.id match + shadowing
    refusal — a malformed profile raises BEFORE any mutation), the old
    slices are withdrawn second (IDENTITY-GUARDED pops, contracts §20:
    an entry a foreign door took over stays and warns), then the new
    slices merge. Raises ValueError on a fingerprint/workflow/profile id
    owned by a DIFFERENT object outside that replacement flow."""
    prior = RUNTIMES.get(spec.runtime_id)
    for adapter_id, pattern in spec.fingerprints.items():
        existing = _FINGERPRINTS.get(adapter_id)
        if (existing is not None and existing is not pattern
                and (prior is None or adapter_id not in prior.fingerprints)):
            raise ValueError(
                f"fingerprint adapter id {adapter_id!r} is already registered "
                f"to a different pattern by runtime "
                f"{_owner_of(adapter_id)!r} — pick a distinct adapter id")
    for adapter_id, wf in spec.workflows.items():
        existing = _WORKFLOWS.get(adapter_id)
        if (existing is not None and existing is not wf
                and (prior is None or adapter_id not in prior.workflows)):
            raise ValueError(
                f"workflow adapter id {adapter_id!r} is already registered "
                f"to a different descriptor by runtime "
                f"{_owner_of_workflow(adapter_id)!r} — pick a distinct "
                f"adapter id")
    for profile_id, profile in spec.profiles.items():
        # register-time lint (§19): validate BEFORE any mutation, so a
        # malformed profile can never leave the registry half-merged.
        _profiles_pkg.validate(profile)
        if profile.meta.id != profile_id:
            raise ValueError(
                f"profile slice key {profile_id!r} does not match the "
                f"profile's own meta.id {profile.meta.id!r} — the id is "
                f"the single key (spec §2)")
        existing = _PROFILES.get(profile_id)
        if (existing is not None and existing is not profile
                and (prior is None or profile_id not in prior.profiles)):
            raise ValueError(
                f"profile id {profile_id!r} is already registered to a "
                f"different profile by runtime "
                f"{_owner_of_profile(profile_id)!r} — pick a distinct "
                f"profile id")
    if prior is not None:
        _withdraw_fingerprints(prior)
        _withdraw_workflows(prior)
        _withdraw_profiles(prior)
        _TOOL_MAP_CACHE.pop(spec.runtime_id, None)
    RUNTIMES[spec.runtime_id] = spec
    for adapter_id, pattern in spec.fingerprints.items():
        _FINGERPRINTS[adapter_id] = pattern
    for adapter_id, wf in spec.workflows.items():
        _WORKFLOWS[adapter_id] = wf
    for profile_id, profile in spec.profiles.items():
        # trust-after-register presumes the frozen slots (§19/§20): the
        # direct door freezes inside profiles.register(); this door
        # freezes here, after the validate above already passed.
        _profiles_pkg.freeze(profile)
        _PROFILES[profile_id] = profile


def unregister(runtime_id: str) -> RuntimeSpec | None:
    """Remove one runtime (test seam for mutation proofs; the pipeline must
    then degrade exactly as documented at module top). Returns the spec or
    None. The historical CLI/importer keep working from stored rows — only
    NEW imports for that runtime are refused."""
    spec = RUNTIMES.pop(runtime_id, None)
    if spec is None:
        return None
    _withdraw_fingerprints(spec)
    _withdraw_workflows(spec)
    _withdraw_profiles(spec)
    _TOOL_MAP_CACHE.pop(runtime_id, None)
    return spec


def _owned_elsewhere(slice_attr: str, key: str, obj) -> bool:
    """M-C: a co-carrier still names this exact object in its slice —
    the withdrawing spec is not the entry's only owner, so the table
    entry must survive (spec is already out of RUNTIMES on the
    unregister path; on the replacement path the merge loop re-writes
    the entry right after, so skipping is invisible either way)."""
    return any(key in getattr(other, slice_attr)
               and getattr(other, slice_attr)[key] is obj
               for other in RUNTIMES.values())


def _withdraw_slice(spec: RuntimeSpec, table: dict, slice_attr: str,
                    kind: str) -> None:
    """THE withdraw law (contracts §20), shared by all three slices —
    closing M-C AND M-D: pop only when (a) the live table still maps the
    key to THIS object (identity guard: a door-cross replacement leaves
    the foreign entry and warns — M-D), and (b) no other registered
    spec carries the same object under the same key (co-owner guard: a
    shared-object slice's other carrier keeps the entry — M-C)."""
    for key, obj in getattr(spec, slice_attr).items():
        if table.get(key) is not obj:
            if key in table:
                _warn_withdraw(kind, key, spec.runtime_id)
            continue
        if _owned_elsewhere(slice_attr, key, obj):
            continue
        table.pop(key, None)


def _withdraw_fingerprints(spec: RuntimeSpec) -> None:
    _withdraw_slice(spec, _FINGERPRINTS, "fingerprints", "fingerprint")


def _withdraw_workflows(spec: RuntimeSpec) -> None:
    _withdraw_slice(spec, _WORKFLOWS, "workflows", "workflow")


def _withdraw_profiles(spec: RuntimeSpec) -> None:
    _withdraw_slice(spec, _PROFILES, "profiles", "profile")


def _warn_withdraw(slice_kind: str, key: str, runtime_id: str) -> None:
    """The §20 withdraw-law channel: loud, deterministic, never fatal —
    an entry under a foreign object survives and the table stays honest
    about who owns it (mirrors the pipeline's 'refusals are logged,
    never swallowed' discipline)."""
    warnings.warn(
        f"runtimes_registry: {slice_kind} slice withdraw for runtime "
        f"{runtime_id!r} skipped key {key!r} — the live table holds a "
        f"DIFFERENT object under that key (door-cross replacement); the "
        f"entry stays registered to its current owner",
        stacklevel=3)


def _owner_of(adapter_id: str) -> str | None:
    for spec in RUNTIMES.values():
        if adapter_id in spec.fingerprints:
            return spec.runtime_id
    return None


def _owner_of_workflow(adapter_id: str) -> str | None:
    for spec in RUNTIMES.values():
        if adapter_id in spec.workflows:
            return spec.runtime_id
    return None


def _owner_of_profile(profile_id: str) -> str | None:
    for spec in RUNTIMES.values():
        if profile_id in spec.profiles:
            return spec.runtime_id
    return None


def lookup(runtime_id: str) -> RuntimeSpec | None:
    """The single runtime-id dispatch answer. None == 'not integrated':
    callers degrade per the module docstring, never guess."""
    return RUNTIMES.get(runtime_id)


def spec_ids() -> list[str]:
    return sorted(RUNTIMES)


def fingerprints() -> dict[str, re.Pattern]:
    """The LIVE aggregate fingerprint table (same object across calls —
    registrations are visible without re-import). interpretation.py binds
    FINGERPRINTS to this object."""
    return _FINGERPRINTS


def skill_steps() -> dict:
    """adapter id -> its step table, DERIVED from the live profile table
    (v0.0.10 M7, DEBT.md pool 2 — replaces the retired hand-keyed
    ``_ADAPTER_SKILL_STEPS`` bridge): a registered profile contributes
    exactly when its workflow block carries a non-empty skill_steps
    mapping (註冊即出欄 — registering a workflow-bearing profile surfaces
    its steps with NO edit here; withdrawing it degrades the row away).

    Methodology-neutral read face unchanged: a methodology WITHOUT a
    step table simply has no entry — the steps projection degrades to
    stage-direct, never invents steps. The contributed object is the
    profile's frozen VIEW over the same rows the profile module owns
    (§19/§20 freeze law — the values are literally the module table,
    single source preserved)."""
    return {pid: prof.workflow.skill_steps
            for pid, prof in _PROFILES.items()
            if prof.workflow is not None and prof.workflow.skill_steps}


def workflows() -> dict[str, dict]:
    """The LIVE aggregate workflow-descriptor table (adapter id -> the
    descriptor dict; same object across calls — registrations are visible
    without re-import). v0.0.6 §5.1: query-time derivation (argus/steps.py
    via query.py) reads descriptors through this accessor, mirroring
    fingerprints()."""
    return _WORKFLOWS


def profiles() -> dict:
    """The LIVE aggregate profile table (profile id -> Profile; the SAME
    object argus.profiles.PROFILES — both registration doors land here,
    §19 single-source law). Same binding mechanics as fingerprints()/
    workflows(): registrations are visible without re-import, and lookup
    misses return None from dict.get — honest degradation, never a raise."""
    return _PROFILES


def superpowers_profile():
    """Bridge accessor (M2 port): the canonical superpowers Profile
    object, defined by ``argus/profiles/superpowers.py`` — the ONE
    crossing of the registry into a profile MODULE (the §19 import law:
    the registry holds the only legal edge into ``argus/profiles/``; a
    normalizer's RuntimeSpec carries the slice by reference to THIS
    object, never by re-importing the module)."""
    from ..profiles import superpowers as _superpowers_profile_module
    return _superpowers_profile_module.PROFILE


# --------------------------------------------------------------- activity map

def read_map_file(path: Path, *, default_version: str) -> tuple[dict[str, str], str]:
    """One maps/<runtime>.toml -> ([tool] table filtered to the closed
    §Vocabulary, mapping_version). Missing file / bad TOML -> ({}, default):
    §Mapping — a map failure is enhancement-absent, never a precondition."""
    version = default_version
    try:
        with Path(path).open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return {}, default_version
    if isinstance(data.get("mapping_version"), str):
        version = data["mapping_version"]
    table = data.get("tool") if isinstance(data.get("tool"), dict) else {}
    return ({str(name): val for name, val in table.items()
            if isinstance(val, str) and val in CATEGORIES}, version)


def tool_map_for(runtime_id: str) -> tuple[dict[str, str], str] | None:
    """Cached ([tool] table, mapping_version) for a REGISTERED runtime;
    None for an unregistered runtime id (nothing to load, honest skip).
    Keeps the v0.0.3 read semantics of ingest._tool_map_and_version
    byte-identical for hermes: same file path grammar, same version
    precedence (toml value, else the spec's mapping_version)."""
    spec = RUNTIMES.get(runtime_id)
    if spec is None:
        return None
    if spec.maps_dir is None:
        return {}, spec.mapping_version   # registered without a map: every
        # tool is unlisted (§Mapping: mapping absent == unlisted, UNKNOWN)
    if runtime_id not in _TOOL_MAP_CACHE:
        _TOOL_MAP_CACHE[runtime_id] = read_map_file(
            Path(spec.maps_dir) / f"{runtime_id}.toml",
            default_version=spec.mapping_version)
    return _TOOL_MAP_CACHE[runtime_id]


# ------------------------------------------------ built-in registration seam
# Importing the registry guarantees the built-in runtimes are registered,
# whichever module the process imports first. normalizers/<runtime>.py files
# self-register at their tail through the PUBLIC register() above; this line
# merely triggers that module (no registry-internal names, no wiring here —
# the WHY of self-registration is documented at module top).
from . import normalizers as _normalizers  # noqa: E402

# -------------------------------------------- built-in PROFILE seam (M2) ---
# The first full profile rides the built-in carrier's 6th slice. The
# wiring lives in THIS file, at the module tail, because
# argus/backend/normalizers/ is the permanent pure-read-plane red line
# (profile spec §7.4; test_v0081_evidence::test_redline_files_zero_diff_vs_base)
# — a registration knife may not edit it — and the registry is the one
# module holding the legal edge into argus/profiles/ (§19). The merge
# replays the 6th-slice door EXACTLY as register() would for a runtime-
# declared slice: lint, key/meta.id match, identity-guarded ownership
# recorded on the spec slice (withdraw on unregister works the §20 law),
# freeze, store into the ONE table.
from ..profiles import superpowers as _builtin_profile_module  # noqa: E402
from ..profiles import hermes_kanban as _builtin_kanban_module  # noqa: E402


def _wire_builtin_profile(profile, runtime_id: str = "hermes") -> None:
    spec = RUNTIMES.get(runtime_id)
    if spec is None:
        return                       # carrier absent: honest skip
    _profiles_pkg.validate(profile)
    if profile.meta.id in spec.profiles and \
            spec.profiles[profile.meta.id] is profile:
        return                       # already wired (idempotent tail)
    _profiles_pkg.freeze(profile)
    spec.profiles[profile.meta.id] = profile      # ownership for withdraw
    _PROFILES[profile.meta.id] = profile          # THE one table


_wire_builtin_profile(_builtin_profile_module.PROFILE)
# v0.0.11 K1: the SECOND profile rides the SAME door — the registration
# mechanism carrying a different methodology is THIS version's success
# criterion (owner acceptance law 12/07); zero kanban-specific code
# exists anywhere below this line.
_wire_builtin_profile(_builtin_kanban_module.PROFILE)
