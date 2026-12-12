"""E1 TOML profile carrier — the non-leaf loader + the import-profile tool
(Profile-Spec §6 extension E1 / §9 knife K3;
docs/architecture/profile-specification-v1.md).

What this module is
-------------------
The OFFLINE carrier that lets an external author's profile live as a ``.toml``
file and join the EXISTING registration mechanism. One sentence law (spec §5.3
匯入之門): profile 經既有 ``validate()``／``register()`` 門註冊 ——「註冊即
lint、零 runtime validator」的語義原樣保持。The loader does NOT invent a second
validation path and does NOT maintain a second value-domain table: every
value domain is whatever ``argus.profiles.validate`` already reads from
``argus/profiles/domains.py:FIELD_DOMAINS`` (single source, §6.1).

Why it lives in the BACKEND, not the profiles leaf (spec §6 E1 葉目錄零改)
-------------------------------------------------------------------------
The profiles leaf (``argus/profiles/__init__.py`` + ``domains.py``) is pinned
stdlib-only by tests/test_v0081_evidence.py. ``import tomllib`` here (a non-leaf
backend module, same family as ``argus.backend.importer`` /
``argus.backend.ingest``) keeps that pin untouched: the leaf gains NO new edge,
the loader gains the file I/O. The leaf is ZERO-CHANGED by K3.

The two states (Roy 12/12 ruling — obey exactly)
------------------------------------------------
A profile's lifecycle has ONLY two states: parseable+presentable, or not.
There is NO third "enters recognition" state and NO stability/candidate/
promotion gate built around ``MetaBlock.stability`` (that field + the
``STABILITIES`` tuple are v0.0.10 現物 and stay, but K3 wires NO recognition
logic to them). The loader parses + validates + (optionally) registers; the
CLI stores the file. Nothing here classifies, promotes, or gates recognition.

Dark by construction (§9 K3 dark-proof leg)
-------------------------------------------
K3 adds a loader + an offline CLI. NEITHER is wired into the read API or the
ingest door, so the wire golden digest (docs/evidence/v0104-profilespec/
golden-run/GOLDEN.sha256, ``1f41b393…``) is byte-equal while the profiles dir
is empty (目錄缺＝空集, §5 precedent). tests/test_v011_k3_profiles.py proves
the dark leg.

CLI (spec §5.3): ``argus import-profile <file.toml>`` — same offline family as
``python -m argus.backend.importer``; run as ``python -m
argus.backend.profile_files <file.toml>``. NO HTTP endpoint (an endpoint name
would need a PINNED_OPS freeze-table entry — unnecessary, §5.3). Destination:
``$ARGUS_DATA/profiles/<id>.toml`` (missing dir = empty set, §5 precedent).
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import sys
import tomllib
from pathlib import Path

from ..profiles import (ConformanceBlock, GatingBlock, GrammarBlock,
                        IdentityBlock, MetaBlock, Profile, WorkflowBlock,
                        validate)

__all__ = [
    "parse_profile_file", "profile_from_data", "load_profile_file",
    "profiles_dir", "import_profile_file", "main",
]

#: The ONLY legal top-level tables — the six profile blocks (spec §2).
_BLOCK_TABLES = ("meta", "identity", "grammar", "workflow", "conformance",
                 "gating")

#: block -> dataclass. The loader constructs these; it never re-declares a
#: value domain (validate() is the single source's door).
_BLOCK_TYPES = {
    "meta": MetaBlock,
    "identity": IdentityBlock,
    "grammar": GrammarBlock,
    "workflow": WorkflowBlock,
    "conformance": ConformanceBlock,
    "gating": GatingBlock,
}

#: block -> array-of-tables slots. A TOML ``[[block.row]]`` arrives as a list
#: of row dicts; the registration door requires a TUPLE of rows, so the loader
#: converts. (List-valued SCALAR slots — applicability/groups/view_hints/
#: phase_order/... — follow the same list->tuple dataclass convention.)
_ROW_SLOTS = {
    "identity": ("fingerprints",),
    "grammar": ("contract_paths", "lines", "scripts", "claims", "checks"),
    "workflow": ("nodes", "edges", "artifacts", "quality", "roles"),
    "conformance": ("pins", "counterexamples"),
}


# --------------------------------------------------------------- parsing ----

def parse_profile_file(path) -> dict:
    """Read one profile ``.toml`` and parse it with stdlib ``tomllib``.
    Returns the raw dict. Malformed TOML raises ``tomllib.TOMLDecodeError``;
    a missing/unreadable file raises ``OSError``. ZERO validation here — this
    is parsing only (the door is :func:`load_profile_file`)."""
    with Path(path).open("rb") as fh:
        return tomllib.load(fh)


# --------------------------------------------------------------- mapping ----

def _build_block(name: str, table: dict):
    """Map one parsed block table onto its dataclass. Unknown keys are a
    typo that must not silently pass — ValueError. List values become tuples
    (row slots + list scalars); inline tables (dicts) and scalars pass
    through. NO value-domain logic lives here: validate() owns it."""
    cls = _BLOCK_TYPES[name]
    field_names = {f.name for f in dataclasses.fields(cls)}
    kwargs: dict = {}
    for key, val in table.items():
        if key not in field_names:
            raise ValueError(
                f"profile block {name!r}: unknown key {key!r} — not part of "
                f"the profile format (legal keys: {sorted(field_names)})")
        kwargs[key] = tuple(val) if isinstance(val, list) else val
    return cls(**kwargs)


def profile_from_data(data: dict) -> Profile:
    """Map a parsed profile TOML dict onto a :class:`Profile`. Pure: no I/O,
    no validation (the door is :func:`load_profile_file`). An unknown
    top-level table or block key is malformed — ValueError. An ABSENT block
    stays ``None`` (the absence law, spec §2)."""
    if not isinstance(data, dict):
        raise ValueError(
            f"profile file: top level must be a table, got "
            f"{type(data).__name__}")
    unknown = [k for k in data if k not in _BLOCK_TABLES]
    if unknown:
        raise ValueError(
            f"profile file: unknown top-level table(s) {sorted(unknown)} — "
            f"legal blocks are {list(_BLOCK_TABLES)}")
    kwargs: dict = {}
    for name in _BLOCK_TABLES:
        if name not in data:
            continue                      # absent block == None (absence law)
        table = data[name]
        if not isinstance(table, dict):
            raise ValueError(
                f"profile block {name!r}: must be a table, got "
                f"{type(table).__name__}")
        kwargs[name] = _build_block(name, table)
    return Profile(**kwargs)


# ------------------------------------------------------- the validate door --

def load_profile_file(path):
    """Read + parse + map a profile ``.toml`` and run it through the EXISTING
    ``validate()`` door (argus/profiles/__init__.py). Returns the validated
    :class:`Profile`. Does NOT register (no in-memory side effect): the
    import-profile tool STORES the file; registration is the caller's choice
    (``argus.profiles.register``). Raises ``OSError`` (missing/unreadable),
    ``tomllib.TOMLDecodeError`` (malformed), ``ValueError`` (structure or
    value defect — the door's law, single source FIELD_DOMAINS)."""
    data = parse_profile_file(path)
    profile = profile_from_data(data)
    validate(profile)
    return profile


# ------------------------------------------------------- destination (CLI) --

def profiles_dir(data_dir=None) -> Path:
    """Resolve the profile-file home ``$ARGUS_DATA/profiles`` (the
    import-profile destination, §5.3). A missing dir is an EMPTY SET (§5
    precedent) — never an error. ``data_dir`` overrides for tests."""
    base = (data_dir if data_dir is not None
            else os.environ.get("ARGUS_DATA", "./argus-data"))
    return Path(base) / "profiles"


def import_profile_file(path, *, data_dir=None) -> Path:
    """The import-profile tool's core (spec §5.3): load + validate the TOML
    via the loader, then STORE it at ``$ARGUS_DATA/profiles/<id>.toml``. The
    missing destination dir is created (目錄缺＝空集). Returns the destination
    ``Path``. The stored bytes are the SOURCE file verbatim — no
    re-serialization drift, so re-importing the stored file reproduces the
    same profile. Raises whatever :func:`load_profile_file` raises on a
    defect (the file is NOT stored when validation refuses)."""
    profile = load_profile_file(path)      # parse + validate (the door)
    pid = profile.meta.id                  # validate() guarantees meta+id
    dest_dir = profiles_dir(data_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{pid}.toml"
    dest.write_bytes(Path(path).read_bytes())
    return dest


# ------------------------------------------------------------------- CLI ----

def main(argv=None) -> int:
    """``argus import-profile <file.toml>`` — the offline import tool (run as
    ``python -m argus.backend.profile_files``). Loads the TOML via the
    loader, validates through the existing door, stores it at
    ``$ARGUS_DATA/profiles/<id>.toml``. NO HTTP endpoint (§5.3). Returns 0 on
    success, 1 on a refusal (malformed/invalid/missing) — the message rides
    stderr, nothing is stored on refusal."""
    ap = argparse.ArgumentParser(
        prog="argus.backend.profile_files",
        description="Import a profile TOML into $ARGUS_DATA/profiles/ "
                    "(offline; no HTTP endpoint).")
    ap.add_argument("file", type=Path,
                    help="profile .toml file to import")
    ap.add_argument("--data-dir", default=None,
                    help="ARGUS_DATA override (default: $ARGUS_DATA)")
    args = ap.parse_args(argv)
    try:
        dest = import_profile_file(args.file, data_dir=args.data_dir)
    except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
        print(f"argus import-profile: {args.file}: {exc}", file=sys.stderr)
        return 1
    print(f"argus import-profile: stored {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())