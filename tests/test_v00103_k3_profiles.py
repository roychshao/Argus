"""v0.0.10.3 knife K3 — the E1 TOML loader + the import-profile tool + the
dark-proof leg (docs/architecture/profile-specification-v1.md §6-E1 / §5.3 /
§9-K3; Roy 12/12 ruling).

The knife law this file enforces (12/12 full-cut rewritten):

  * E1 CARRIER — ``argus/backend/profile_files.py`` is a NON-LEAF backend
    module that reads a profile ``.toml`` with stdlib ``tomllib`` and runs it
    through the EXISTING ``validate()`` door; the profiles leaf
    (``argus/profiles/``) carries NO tomllib edge (stdlib-only AST pin);
  * ZERO SIDE EFFECTS — the registration/freeze machinery is CUT (Roy
    12/12): ``load_profile_file`` validates and returns; it mutates NO
    in-memory table and writes NO file. The leaf exposes no PROFILES /
    register / get surface at all. The import-profile tool STORES the
    source bytes VERBATIM at ``$ARGUS_DATA/profiles/<id>.toml``; the read
    plane (query.py) projects the declared faces from the stored dir;
  * SINGLE SOURCE — the loader builds NO second value-domain table: every
    value domain is whatever ``argus.profiles.validate`` already reads from
    ``argus/profiles/domains.py:FIELD_DOMAINS`` (§6.1). The negative cases
    below (a bad ``stability`` enum, a bad edge ``kind``) are reds raised by
    that single-source door, not by the loader;
  * TWO STATES ONLY (Roy 12/12) — a profile is parseable+presentable or
    not. NO stability/candidate/promotion gate is built around
    ``MetaBlock.stability``: a development-stability file loads and
    validates exactly like a stable one;
  * TWO BLOCKS ONLY — 12/12 full-cut: identity/grammar/conformance/gating are
    CUT. The legal top-level tables are ``meta`` + ``workflow``; a file
    carrying a ``[grammar]`` (or any other) table is refused at the door;
  * import-profile CLI — ``argus import-profile <file.toml>`` (offline;
    NO HTTP endpoint, §5.3) stores the source bytes VERBATIM (missing dir =
    empty set, §5 precedent);
  * DARK PROOF (§9-K3) — while the profiles dir is empty (no declared
    profile exists) the declared wire faces stay ABSENT. The golden digest
    moves with the full-cut wire cut (the wire CHANGED — Roy authorized); the
    committed pin is RE-PINNED with the regenerated harness run.

Registration hygiene: N/A — there is no table anymore (the mechanism left
with the full-cut; the leaf is a pure declaration vocabulary).
"""
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from argus import profiles as P
from argus.backend import profile_files as PF

ROOT = Path(__file__).resolve().parents[1]

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte
#: (RE-PINNED with the full-cut wire cut — docs/evidence/v0104-profilespec).
GOLDEN_PIN = ROOT / "docs" / "evidence" / "v0104-profilespec" / "golden-run" / "GOLDEN.sha256"
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"


def _write(tmp_path, text, name="profile.toml"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


# A two-block v2 profile (meta + workflow ONLY — grammar is CUT) that passes
# validate()/L1-L10 at the door: task nodes, a sequential chain, event-carries
# artifacts (the open observation-side kind), quality rows, roles, completion.
# NO gate node: gates ride check_ref, and every check:-family ref is unresolvable
# post-full-cut (the grammar rows are gone) — a gate is undeclarable, recorded.
VALID_TOML = """
[meta]
version = 2
id = "k3-probe"
stability = "stable"
description = "K3 loader probe — a minimal v2 profile."
purpose = "verify the TOML load gate"
applicability = ["verify loading"]
groups = ["meta"]
reserved_groups = ["deliverables"]

[meta.provenance]
generated_by = "hand-ported"
approved_by = ["2026-12-12: K3 load-gate ruling"]

[workflow]
version = 2

[[workflow.nodes]]
id = "design"

[[workflow.nodes]]
id = "implement"
done_when = ["artifact:ledger"]

[[workflow.nodes]]
id = "review"

[[workflow.nodes]]
id = "finish"
done_when = ["artifact:blade-commit"]

[[workflow.edges]]
from = "design"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "review"
kind = "sequential"

[[workflow.edges]]
from = "review"
to = "finish"
kind = "sequential"

[[workflow.artifacts]]
id = "ledger"
node = "implement"
requiredness = "required"
carries = { kind = "event", ref = "task-complete" }

[[workflow.artifacts]]
id = "blade-commit"
node = "finish"
requiredness = "required"
carries = { kind = "event", ref = "commit-created" }

[[workflow.quality]]
id = "gold-law"
statement = "gold is never self-emitted by rules"

[[workflow.roles]]
role = "implementer"
tools = ["terminal", "patch", "write_file"]

[workflow.completion]
requires = ["artifact:ledger", "artifact:blade-commit"]
"""


# ============================== 1. loader positive (parse→validate→return) ==

def test_load_valid_toml_validates(tmp_path):
    prof = PF.load_profile_file(_write(tmp_path, VALID_TOML))
    assert isinstance(prof, P.Profile)
    assert prof.meta.id == "k3-probe"
    P.validate(prof)                       # the door passes (no raise)


def test_load_valid_toml_maps_every_block(tmp_path):
    prof = PF.load_profile_file(_write(tmp_path, VALID_TOML))
    # meta v2 declaration slots land (absence-neutral, never empty-rendered)
    assert prof.meta.version == 2
    assert prof.meta.description and prof.meta.purpose
    assert prof.meta.applicability and prof.meta.groups
    assert prof.meta.reserved_groups == ("deliverables",)
    assert prof.meta.provenance["generated_by"] == "hand-ported"
    # workflow v2 graph slots land as tuples of row dicts
    assert len(prof.workflow.nodes) == 4
    assert len(prof.workflow.edges) == 3
    assert prof.workflow.artifacts and prof.workflow.quality
    assert prof.workflow.roles and prof.workflow.completion
    # 12/12 full-cut: the Profile carries meta + workflow ONLY — no grammar
    assert not hasattr(prof, "grammar")
    assert not hasattr(P, "GrammarBlock")


def test_checks_slot_rides_the_generic_block_mapping(tmp_path):
    # check family minimal restoration (Roy ruling): [[workflow.checks]]
    # rides the GENERIC _build_block mapping (TOML key -> dataclass field
    # name) — the loader has zero hardcoding: if WorkflowBlock carries a
    # checks field it passes automatically. gate + rollback rework
    # declarations cross the door once (L4/L6/L8 all validated).
    text = VALID_TOML.replace(
        '[[workflow.edges]]\nfrom = "design"',
        '''[[workflow.checks]]
id = "green"
statement = "only a green gate counts as done"

[[workflow.edges]]
from = "design"''', 1)
    # review -> finish now rides a gate: review is promoted to gate (check_ref resolution)
    text = text.replace('[[workflow.nodes]]\nid = "review"\n',
                        '[[workflow.nodes]]\nid = "review"\n'
                        'kind = "gate"\ncheck_ref = ["check:green"]\n', 1)
    text = text.replace('[[workflow.edges]]\nfrom = "review"\nto = "finish"\n'
                        'kind = "sequential"\n',
                        '[[workflow.edges]]\nfrom = "review"\nto = "finish"\n'
                        'kind = "sequential"\non = "pass"\n'
                        '\n[[workflow.edges]]\nfrom = "review"\n'
                        'to = "implement"\nkind = "rollback"\non = "fail"\n', 1)
    prof = PF.load_profile_file(_write(tmp_path, text))
    # the generic loader maps rows into a tuple of row dicts (zero-hardcoding path)
    assert prof.workflow.checks == ({"id": "green",
                                     "statement": "only a green gate counts as done"},)
    P.validate(prof)                       # the door passes (no raise)


def test_load_returns_a_profile_and_the_leaf_has_no_registration_surface(tmp_path):
    # the registration/freeze machinery is CUT: no PROFILES table, no
    # register/get/unregister — load returns the validated Profile and
    # nothing else.
    assert not hasattr(P, "PROFILES")
    assert not hasattr(P, "register")
    assert not hasattr(P, "get")
    assert not hasattr(P, "unregister")
    prof = PF.load_profile_file(_write(tmp_path, VALID_TOML))
    assert isinstance(prof, P.Profile)


def test_load_writes_nothing(tmp_path, monkeypatch):
    # load_profile_file validates + returns; it stores NOTHING (the import
    # tool is the only writer, and it is a separate door).
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))
    PF.load_profile_file(_write(tmp_path, VALID_TOML))
    assert not (tmp_path / "data").exists()


# --- v0.0.13 (Run Project Grouping Task 1): the project slot rides the
# generic block mapping — _build_block is field-name-generic, so a TOML
# ``project = "..."`` in [meta] lands on MetaBlock.project with zero
# loader-specific parsing (the value domain is the single-source door's).

PROJECT_TOML = """
[meta]
version = 2
id = "k3-proj"
stability = "stable"
project = "argus"
"""


def test_project_slot_rides_the_toml_loader(tmp_path):
    prof = PF.load_profile_file(_write(tmp_path, PROJECT_TOML))
    assert prof.meta.project == "argus"
    P.validate(prof)                       # the door passes (no raise)


def test_absent_project_is_none(tmp_path):
    # backward compatibility: a profile WITHOUT project still loads —
    # project = None (the absence law; existing profiles keep working).
    toml = PROJECT_TOML.replace('project = "argus"\n', "")
    prof = PF.load_profile_file(_write(tmp_path, toml))
    assert prof.meta.project is None
    P.validate(prof)


# ============================== 2. loader negative (reject malformed/invalid) ==

def test_malformed_toml_rejected(tmp_path):
    with pytest.raises(tomllib.TOMLDecodeError):
        PF.load_profile_file(_write(tmp_path, "[meta\nversion = 2\n"))


def test_missing_file_rejected(tmp_path):
    with pytest.raises(OSError):
        PF.load_profile_file(tmp_path / "nope.toml")


def test_unknown_top_level_table_rejected(tmp_path):
    # 12/12 full-cut: the legal top-level tables are meta + workflow ONLY —
    # a [grammar] (the CUT block) or any other table is refused.
    for table in ("[grammar]\nversion = 1\n", "[foo]\nbar = 1\n"):
        with pytest.raises(ValueError, match="unknown top-level"):
            PF.load_profile_file(_write(tmp_path, VALID_TOML + "\n" + table))


def test_unknown_block_key_rejected(tmp_path):
    text = VALID_TOML.replace('stability = "stable"',
                              'stability = "stable"\nbogus = 1')
    with pytest.raises(ValueError, match="unknown key"):
        PF.load_profile_file(_write(tmp_path, text))


def test_missing_meta_rejected(tmp_path):
    # a profile with no meta block has no id -> cannot be declared (spec §2)
    with pytest.raises(ValueError, match="no meta block"):
        PF.load_profile_file(_write(tmp_path, "[workflow]\nversion = 2\n"))


def test_bad_stability_rejected_by_single_source_door(tmp_path):
    # the enum is read from FIELD_DOMAINS by validate() — the loader builds
    # no second value-domain table, so this red names the single source.
    text = VALID_TOML.replace('stability = "stable"',
                              'stability = "beta"')
    with pytest.raises(ValueError, match="meta.stability must be one of"):
        PF.load_profile_file(_write(tmp_path, text))


def test_bad_edge_kind_rejected_by_single_source_door(tmp_path):
    text = VALID_TOML.replace('to = "review"\nkind = "sequential"',
                              'to = "review"\nkind = "diagonal"')
    with pytest.raises(ValueError, match="must be one of"):
        PF.load_profile_file(_write(tmp_path, text))


def test_two_state_law_development_stability_loads_identically(tmp_path):
    # Roy 12/12: a profile's lifecycle is TWO states only. Loading a
    # development-stability file neither refuses it nor gates anything —
    # it parses+validates exactly like a stable one (no third state).
    text = VALID_TOML.replace('stability = "stable"',
                              'stability = "development"')
    prof = PF.load_profile_file(_write(tmp_path, text))
    assert prof.meta.stability == "development"
    P.validate(prof)                        # same door, same pass


# ============================== 3. import-profile CLI (§5.3) ==

def test_import_stores_verbatim_under_profiles_dir(tmp_path):
    src = _write(tmp_path, VALID_TOML, name="src.toml")
    dest = PF.import_profile_file(src, data_dir=tmp_path / "data")
    assert dest == tmp_path / "data" / "profiles" / "k3-probe.toml"
    assert dest.read_bytes() == src.read_bytes()   # verbatim, no drift


def test_import_creates_missing_profiles_dir(tmp_path):
    # missing-dir = empty-set (§5 precedent): the destination dir is created on store.
    src = _write(tmp_path, VALID_TOML)
    dest = PF.import_profile_file(src, data_dir=tmp_path / "fresh")
    assert dest.is_file()
    assert (tmp_path / "fresh" / "profiles").is_dir()


def test_import_refuses_invalid_and_stores_nothing(tmp_path):
    bad = VALID_TOML.replace('stability = "stable"',
                             'stability = "beta"')
    src = _write(tmp_path, bad)
    with pytest.raises(ValueError):
        PF.import_profile_file(src, data_dir=tmp_path / "data")
    assert not (tmp_path / "data" / "profiles").exists()


def test_main_success_and_refusal_codes(tmp_path, capsys):
    good = _write(tmp_path, VALID_TOML, name="good.toml")
    bad = VALID_TOML.replace('stability = "stable"',
                             'stability = "beta"')
    badp = _write(tmp_path, bad, name="bad.toml")
    data = tmp_path / "data"
    assert PF.main([str(badp), "--data-dir", str(data)]) == 1
    err = capsys.readouterr().err
    # the refusal message rides stderr and nothing is stored on refusal
    assert "import-profile" in err and "stability" in err
    assert not (data / "profiles").exists()
    assert PF.main([str(good), "--data-dir", str(data)]) == 0
    assert "stored" in capsys.readouterr().out
    assert (data / "profiles" / "k3-probe.toml").is_file()


# ============================== 12/16 review Fix B: mark-phase/mark-iteration ==
# The convention emitters are NO-OPs: the collector observes the command
# string off the tool-call hook; the binary exists so `argus mark-phase <id>`
# exits 0 cleanly instead of argparse erroring "unrecognized arguments" (that
# error made a live-test agent improvise workarounds and then skip marking).
# Nothing is stored, no run is minted, no event is emitted by the binary.

def test_mark_phase_is_a_clean_noop(capsys):
    assert PF.main(["mark-phase", "suite-green"]) == 0
    out = capsys.readouterr().out
    assert "suite-green" in out
    assert "convention command" in out


def test_mark_iteration_is_a_clean_noop(capsys):
    assert PF.main(["mark-iteration", "green-suite"]) == 0
    out = capsys.readouterr().out
    assert "green-suite" in out
    assert "convention command" in out


def test_mark_phase_without_check_id_is_a_usage_error(capsys):
    assert PF.main(["mark-phase"]) == 1
    assert "check-id" in capsys.readouterr().err


# ============================== 12/16 review F2: validate-profile dry-run ==
# The dry-run validator runs the SAME load + validate door import-profile
# uses, but stores NOTHING and mints NO run. Agent-side iteration against the
# gate must not pay a run per edit (the run-declaration law makes every
# import a fresh run — a live test produced 7 runs / 6 empty shells for ONE
# task because validation-as-import was the only validation path).

def test_validate_profile_accepts_valid_without_storing(tmp_path, capsys):
    good = _write(tmp_path, VALID_TOML, name="good.toml")
    data = tmp_path / "data"
    # no --data-dir needed: validate never touches the store
    assert PF.main(["validate-profile", str(good)]) == 0
    out = capsys.readouterr().out
    assert "valid" in out
    assert "k3-probe" in out
    assert "no run minted" in out
    # NOT stored — the data dir was never created (vs import-profile which
    # creates it); validation is side-effect free
    assert not (data / "profiles").exists()


def test_validate_profile_refuses_invalid_without_storing(tmp_path, capsys):
    bad = VALID_TOML.replace('stability = "stable"', 'stability = "beta"')
    badp = _write(tmp_path, bad, name="bad.toml")
    data = tmp_path / "data"
    assert PF.main(["validate-profile", str(badp)]) == 1
    err = capsys.readouterr().err
    assert "validate-profile" in err
    assert "stability" in err
    assert not (data / "profiles").exists()


def test_profiles_dir_honours_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "envdata"))
    assert PF.profiles_dir() == tmp_path / "envdata" / "profiles"


def test_profiles_dir_defaults_to_home_argus(monkeypatch):
    """F5/RC5: with no ARGUS_DATA set, profiles_dir() defaults to ~/.argus —
    the SAME home the served app / demo / store all use — NOT the old
    cwd-relative ./argus-data that made a standalone `argus import-profile`
    write profiles somewhere the backend never reads back (the empty-
    dashboard mismatch). The CLI and the backend now agree on one home."""
    monkeypatch.delenv("ARGUS_DATA", raising=False)
    assert PF.profiles_dir() == Path.home() / ".argus" / "profiles"


# ============================== 4. leaf placement law (leaf dir untouched) ==

def test_loader_lives_in_backend_not_the_profiles_leaf():
    # the tomllib carrier is a non-leaf backend module; the profiles leaf
    # gains NO tomllib edge (the stdlib-only AST pin stays untouched).
    assert (ROOT / "argus" / "backend" / "profile_files.py").is_file()
    for leaf in ("argus/profiles/__init__.py", "argus/profiles/domains.py"):
        assert "tomllib" not in (ROOT / leaf).read_text(encoding="utf-8")


# ============================== 5. dark proof (§9-K3) ==

def test_dark_proof_empty_profiles_dir_golden_digest_unchanged(tmp_path):
    """THE dark leg: with the profiles dir EMPTY (no declared profile
    exists), the wire golden digest is byte-equal to the committed pin —
    the declared faces stay ABSENT (missing-dir = empty-set). The pin itself was
    RE-PINNED with the full-cut wire cut (the wire CHANGED — Roy authorized);
    proven by re-running the golden harness in a fresh process."""
    if not (GOLDEN_HARNESS.is_file() and GOLDEN_PIN.is_file()):
        pytest.skip("golden harness/pin not present in this tree")
    data = tmp_path / "argus-data"
    (data / "profiles").mkdir(parents=True)     # empty dir = empty set (§5)
    out = tmp_path / "golden-out"
    env = {**os.environ, "ARGUS_DATA": str(data)}
    proc = subprocess.run(
        [sys.executable, str(GOLDEN_HARNESS), "--root", str(ROOT),
         "--out", str(out)],
        env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, f"golden harness failed: {proc.stderr}"
    got = (out / "GOLDEN.sha256").read_text().strip()
    pin = GOLDEN_PIN.read_text().strip()
    assert got == pin, (
        f"wire golden drifted while the profiles dir is empty: {got} != {pin}"
        " — the declared faces must stay absent with an empty dir")


def test_read_plane_projects_from_the_stored_dir_read_only():
    """The new-direction dark claim: the read plane (query.py) reads the
    declared TOMLs from $ARGUS_DATA/profiles through the profile_files
    carrier — READ-ONLY. There is NO import endpoint, NO write face on the
    HTTP plane; the only writer is the offline CLI (import_profile_file)."""
    qsrc = (ROOT / "argus" / "backend" / "query.py").read_text(encoding="utf-8")
    asrc = (ROOT / "argus" / "backend" / "app.py").read_text(encoding="utf-8")
    # the read carrier rides query.py (declared faces project from disk)
    assert "profile_files" in qsrc
    # the HTTP plane exposes no import door (the CLI is the only writer)
    assert "import_profile" not in asrc
    assert "import-profile" not in asrc
    assert "import_profile" not in qsrc
    # and the loader module itself has no HTTP surface
    assert "fastapi" not in (ROOT / "argus" / "backend" / "profile_files.py"
                             ).read_text(encoding="utf-8").lower()
