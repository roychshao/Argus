"""E1 TOML profile carrier — the non-leaf loader + the import-profile tool
(Profile-Spec §6 extension E1 / §9 knife K3;
docs/architecture/profile-specification-v1.md).

What this module is
-------------------
The OFFLINE carrier that lets an external author's profile live as a ``.toml``
file and join the declaration door. One-sentence law (spec §5.3, the import
door): a profile passes the ``validate()`` door — the semantics "declaration
IS lint, zero runtime validators" stay verbatim (12/12 full-cut: the register/
freeze machinery is CUT; the door IS validate()). The loader does NOT
invent a second validation path and does NOT maintain a second value-domain
table: every value domain is whatever ``argus.profiles.validate`` already reads from
``argus/profiles/domains.py:FIELD_DOMAINS`` (single source, §6.1).

Why it lives in the BACKEND, not the profiles leaf (spec §6 E1, leaf directory zero-change)
-------------------------------------------------------------------------
The profiles leaf (``argus/profiles/__init__.py`` + ``domains.py``) is pinned
stdlib-only by the leaf-purity tests. ``import tomllib`` here (a non-leaf
backend module, same family as ``argus.backend.ingest``) keeps that pin
untouched: the leaf gains NO new edge, the loader gains the file I/O.

The two states (Roy 12/12 ruling — obey exactly)
------------------------------------------------
A profile's lifecycle has ONLY two states: parseable+presentable, or not.
There is NO third "enters recognition" state and NO stability/candidate/
promotion gate built around ``MetaBlock.stability`` (the field stays; its
value domain is read from the single source ``domains.FIELD_DOMAINS``).
The loader parses + validates; the CLI stores the file. Nothing here
classifies, promotes, or gates recognition.

Declared faces on the wire (12/12 full-cut ruling)
----------------------------------------------
The read API (``argus.backend.query``) projects the DECLARED profile faces
(steps.graph / profile_meta / steps.reserved_groups) from the TOML files in
this dir — no registration table, no identification. An empty/missing dir
is an EMPTY SET (missing-dir = empty-set): the declared faces stay absent and the wire
carries facts only.

CLI (spec §5.3): ``argus import-profile <file.toml>`` — offline tool, run as
``python -m argus.backend.profile_files <file.toml>``. NO HTTP endpoint (an
endpoint name would need a PINNED_OPS freeze-table entry — unnecessary,
§5.3). Destination: ``$ARGUS_DATA/profiles/<id>.toml`` (missing dir = empty
set, §5 precedent).
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import sys
import tomllib
from pathlib import Path

from ..profiles import MetaBlock, Profile, WorkflowBlock, validate

__all__ = [
    "parse_profile_file", "profile_from_data", "load_profile_file",
    "profiles_dir", "import_profile_file", "main",
]

#: The ONLY legal top-level tables — the two-block declaration after the
#: 12/12 full-cut (spec §2 narrowed: the identity/grammar/conformance/gating
#: blocks are CUT).
_BLOCK_TABLES = ("meta", "workflow")

#: block -> dataclass. The loader constructs these; it never re-declares a
#: value domain (validate() is the single source's door).
_BLOCK_TYPES = {
    "meta": MetaBlock,
    "workflow": WorkflowBlock,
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
    """Read + parse + map a profile ``.toml`` and run it through the
    ``validate()`` door (argus/profiles/__init__.py). Returns the validated
    :class:`Profile`. The register machinery is CUT (12/12 full-cut) — this
    function has zero in-memory side effects; the import-profile tool STORES the file, and the read API
    (query.py) projects declared faces from the stored dir. Raises
    ``OSError`` (missing/unreadable), ``tomllib.TOMLDecodeError``
    (malformed), ``ValueError`` (structure or value defect — the door's
    law, single source FIELD_DOMAINS)."""
    data = parse_profile_file(path)
    profile = profile_from_data(data)
    validate(profile)
    return profile


# ------------------------------------------------------- destination (CLI) --

def profiles_dir(data_dir=None) -> Path:
    """Resolve the profile-file home ``$ARGUS_DATA/profiles`` (the
    import-profile destination, §5.3). A missing dir is an EMPTY SET (§5
    precedent) — never an error. ``data_dir`` overrides for tests.

    F5/RC5 default: when ``ARGUS_DATA`` is unset, fall back to ``~/.argus``
    — the SAME home the served app (``app.build_app``), the demo verifier,
    and the store all default to. The old ``./argus-data`` default was
    cwd-relative, so a standalone ``argus import-profile`` (run from the
    agent's session workspace) wrote profiles to a directory the backend
    never reads back — the empty-dashboard mismatch. Pinning the default to
    ``~/.argus`` makes the CLI and the backend agree on one home."""
    base = (data_dir if data_dir is not None
            else os.environ.get("ARGUS_DATA", str(Path.home() / ".argus")))
    return Path(base) / "profiles"


def import_profile_file(path, *, data_dir=None) -> Path:
    """The import-profile tool's core (spec §5.3): load + validate the TOML
    via the loader, then STORE it at ``$ARGUS_DATA/profiles/<id>.toml``. The
    missing destination dir is created (missing-dir = empty-set). Returns the destination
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

def _mark_noop(verb: str, rest: list) -> int:
    """``mark-gate`` / ``mark-iteration`` — the no-op convention emitters
    (12/16 review Fix B).

    The collector observes the COMMAND STRING (the ``argus <verb> <check-id>``
    form) off the tool-call hook and mints the marker from it; the binary
    itself has NOTHING to do. This subcommand exists so ``argus mark-gate
    <id>`` exits 0 cleanly instead of argparse erroring "unrecognized
    arguments" — that error made a live-test agent believe marking was broken
    and improvise ``|| true; echo`` workarounds (and then skip the rest).

    No profile is read, no run minted, no event emitted HERE — the
    observation is entirely the collector's (the client pays zero load).
    Returns 0 (the clean exit is the point); 1 only when the check-id is
    missing (a usage error, not a convention failure).
    """
    if not rest or not rest[0] or rest[0].startswith("-"):
        print(f"argus {verb}: a <check-id> is required "
              f"(e.g. ``argus {verb} suite-green``)", file=sys.stderr)
        return 1
    print(f"argus {verb}: '{rest[0]}' — convention command; the collector "
          f"observes the command string at the tool-call boundary. Nothing to "
          f"do locally (no run, no event emitted by the binary).")
    return 0


def _validate_profile(rest: list) -> int:
    """``validate-profile <file>`` — the dry-run validator (12/16 review F2).

    Runs the SAME load + validate door ``import-profile`` uses, but stores
    NOTHING and mints NO run. A client agent iterating a Profile against the
    gate must not pay a run per attempt — the run-declaration law makes every
    ``import-profile`` a fresh run, so validation-as-import was minting a run
    per edit (a live test produced 7 runs / 6 empty shells for ONE task).

    Exit 0 valid (prints the resolved id), 1 refusal (the door's message rides
    stderr — single source, same wording as the import refusal).
    """
    ap = argparse.ArgumentParser(
        prog="argus validate-profile",
        description="Validate a profile TOML through the import gate "
                    "(load + validate) WITHOUT storing it or minting a run.")
    ap.add_argument("file", type=Path,
                    help="profile .toml file to validate")
    args = ap.parse_args(rest)
    try:
        profile = load_profile_file(args.file)
    except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
        print(f"argus validate-profile: {args.file}: {exc}", file=sys.stderr)
        return 1
    print(f"argus validate-profile: {args.file}: valid "
          f"(id={profile.meta.id}) — not stored, no run minted")
    return 0


def main(argv=None) -> int:
    """The ``argus`` offline CLI (run as ``python -m
    argus.backend.profile_files``). Three subcommands, NO HTTP endpoint:

    - ``import-profile <file>`` — load + validate + STORE at
      ``$ARGUS_DATA/profiles/<id>.toml`` (this DECLARES A RUN; §5.3).
    - ``validate-profile <file>`` — load + validate, store NOTHING, mint NO
      run (the dry-run for agent-side iteration; review F2).
    - ``mark-gate <check-id>`` / ``mark-stage <node-id>`` /
      ``mark-iteration <check-id>`` — no-op convention emitters; the
      collector observes the command string, the binary exits 0 cleanly
      (review Fix B).

    Returns 0 on success, 1 on a refusal (malformed/invalid/missing) — the
    message rides stderr, nothing is stored on refusal.

    The ``import-profile`` subcommand is optional: the console script accepts
    both ``argus import-profile <file>`` (the documented form) and the bare
    ``argus <file>`` / ``python -m argus.backend.profile_files <file>``.
    When the first token is ``import-profile`` it is stripped and the rest is
    parsed as before, so the bare-file path (and the K3 pin test, which calls
    ``main([file, "--data-dir", ...])``) is unchanged. The mark/validate
    subcommands dispatch BEFORE that strip, so a bare file path never
    collides with them."""
    argv = list(sys.argv[1:] if argv is None else argv)
    # Review Fix B: the convention emitters are no-ops — dispatch them ahead
    # of the import path so they never reach the file argparse.
    if argv and argv[0] in ("mark-gate", "mark-stage", "mark-iteration"):
        return _mark_noop(argv[0], argv[1:])
    # Review F2: the dry-run validator (no store, no run).
    if argv and argv[0] == "validate-profile":
        return _validate_profile(argv[1:])
    if argv and argv[0] == "import-profile":
        argv = argv[1:]
    ap = argparse.ArgumentParser(
        prog="argus import-profile",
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