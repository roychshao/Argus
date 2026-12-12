"""v0.0.11 knife K3 — the E1 TOML loader + the import-profile tool + the
dark-proof leg (docs/architecture/profile-specification-v1.md §6-E1 / §5.3 /
§9-K3; Roy 12/12 ruling).

The knife law this file enforces:

  * E1 CARRIER — ``argus/backend/profile_files.py`` is a NON-LEAF backend
    module that reads a profile ``.toml`` with stdlib ``tomllib`` and runs it
    through the EXISTING ``validate()``/``register()`` door; the profiles leaf
    (``argus/profiles/``) is ZERO-CHANGED (葉目錄零改) so the stdlib-only AST
    pin (tests/test_v0081_evidence.py) stays untouched;
  * SINGLE SOURCE — the loader builds NO second value-domain table: every
    value domain is whatever ``argus.profiles.validate`` already reads from
    ``argus/profiles/domains.py:FIELD_DOMAINS`` (§6.1). The negative cases
    below (a bad ``stability`` enum, a bad edge ``kind``) are reds raised by
    that single-source door, not by the loader;
  * TWO STATES ONLY (Roy 12/12) — a profile is parseable+presentable or not.
    NO stability/candidate/promotion gate is built around
    ``MetaBlock.stability`` (the field + STABILITIES stay, v0.0.10 現物); the
    loader/classifier wire NO recognition logic (recorded, not bypassed);
  * import-profile CLI — ``argus import-profile <file.toml>`` (offline, same
    family as ``python -m argus.backend.importer``; NO HTTP endpoint, §5.3)
    stores the source bytes VERBATIM at ``$ARGUS_DATA/profiles/<id>.toml``
    (missing dir = empty set, §5 precedent);
  * DARK PROOF (§9-K3) — while the profiles dir is empty (no v2 profile
    exists) the wire golden digest is BYTE-EQUAL to the committed pin
    (``1f41b393…``): K3 changes no read-plane behaviour.

RECORDED gap / interpretation (recorded, not bypassed):
  * The §8 normative example's ``identity.fingerprints`` rows carry ``id`` /
    ``source`` / ``proof`` keys, but the v1 registration roster
    (``profiles/__init__.py`` ``_ROW_SLOTS["identity"]["fingerprints"]`` =
    pattern/cite + event_scope) does NOT allow them — so the §8 example as a
    WHOLE is refused at the current door. K3 must not touch the leaf
    (葉目錄零改) and must not build recognition logic (``proof[]`` is the
    §10-E/S6 recognition-adjacent evidence law), so the roster is NOT
    extended here. The loader parses the §8 STRUCTURE (meta + workflow +
    grammar …); the positive cases below use roster-conforming rows. The
    identity gap is registered for a later knife that owns the identity plane.

Registration hygiene mirrors the M1/M2/K2 suites: every registration is torn
down (``clean_table``).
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

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte.
GOLDEN_PIN = ROOT / "docs" / "evidence" / "v0104-profilespec" / "golden-run" / "GOLDEN.sha256"
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"


@pytest.fixture
def clean_table():
    before = dict(P.PROFILES)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)


def _write(tmp_path, text, name="profile.toml"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


# A roster-conforming v2 profile mirroring the §8 structure (meta + workflow
# + grammar; the workflow's refs resolve against the id-carrying grammar
# rows). NO identity block — its §8 rows hit the recorded roster gap above.
VALID_TOML = """
[meta]
version = 2
id = "k3-probe"
stability = "stable"
description = "K3 loader probe — a minimal v2 profile."
purpose = "驗證 TOML 載入門"
applicability = ["驗證載入"]
groups = ["meta"]

[meta.provenance]
generated_by = "hand-ported"
approved_by = ["2026-12-12: K3 載入門裁決"]

[grammar]
version = 1

[[grammar.lines]]
id = "ledger-lines"
kind = "task-complete"
pattern = "Task complete"
cite = "k3-test"

[[grammar.checks]]
id = "review-verdict"
check = "review"
tool = "ledger"
pattern = "verdict"
cite = "k3-test"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"

[[workflow.nodes]]
id = "implement"
done_when = ["artifact:ledger"]

[[workflow.nodes]]
id = "review-gate"
kind = "gate"
check_ref = ["check:review-verdict"]

[[workflow.nodes]]
id = "finish"

[[workflow.edges]]
from = "design"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "review-gate"
kind = "sequential"

[[workflow.edges]]
from = "review-gate"
to = "finish"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "review-gate"
to = "implement"
kind = "retry"
on = "fail"

[[workflow.artifacts]]
id = "ledger"
node = "implement"
requiredness = "required"
carries = { kind = "line", ref = "ledger-lines" }

[[workflow.quality]]
id = "gold-law"
statement = "gold 絕不規則自輸出"
enforced_by = "check:review-verdict"

[[workflow.roles]]
role = "implementer"
tools = ["terminal"]

[workflow.completion]
requires = ["artifact:ledger"]
"""


# ============================== 1. loader positive (parse→validate→register) ==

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
    assert prof.meta.provenance["generated_by"] == "hand-ported"
    # workflow v2 graph slots land as tuples of row dicts
    assert len(prof.workflow.nodes) == 4
    assert len(prof.workflow.edges) == 4
    assert prof.workflow.artifacts and prof.workflow.quality
    assert prof.workflow.roles and prof.workflow.completion
    # grammar rows land (the L8 referenceability anchors)
    assert prof.grammar.lines and prof.grammar.checks


def test_load_valid_toml_registers(clean_table, tmp_path):
    prof = PF.load_profile_file(_write(tmp_path, VALID_TOML))
    P.register(prof)                       # the SAME existing register door
    assert P.get("k3-probe") is prof
    P.validate(prof)                       # re-validating a frozen profile


def test_load_does_not_register_on_its_own(clean_table, tmp_path):
    # load_profile_file validates but does NOT mutate the live table — the
    # import tool stores the FILE; registration is the caller's choice.
    before = set(P.PROFILES)
    PF.load_profile_file(_write(tmp_path, VALID_TOML))
    assert set(P.PROFILES) == before
    assert P.get("k3-probe") is None


# ============================ 2. loader negative (reject malformed/invalid) ==

def test_malformed_toml_rejected(tmp_path):
    with pytest.raises(tomllib.TOMLDecodeError):
        PF.load_profile_file(_write(tmp_path, "[meta\nversion = 2\n"))


def test_missing_file_rejected(tmp_path):
    with pytest.raises(OSError):
        PF.load_profile_file(tmp_path / "nope.toml")


def test_unknown_top_level_table_rejected(tmp_path):
    text = VALID_TOML + "\n[foo]\nbar = 1\n"
    with pytest.raises(ValueError, match="unknown top-level"):
        PF.load_profile_file(_write(tmp_path, text))


def test_unknown_block_key_rejected(tmp_path):
    text = VALID_TOML.replace('stability = "stable"',
                              'stability = "stable"\nbogus = 1')
    with pytest.raises(ValueError, match="unknown key"):
        PF.load_profile_file(_write(tmp_path, text))


def test_missing_meta_rejected(tmp_path):
    # a profile with no meta block has no id -> cannot register (spec §2)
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
    text = VALID_TOML.replace('to = "review-gate"\nkind = "sequential"',
                              'to = "review-gate"\nkind = "diagonal"')
    with pytest.raises(ValueError, match="must be one of"):
        PF.load_profile_file(_write(tmp_path, text))


def test_no_recognition_gate_built(clean_table, tmp_path):
    # Roy 12/12: a profile's lifecycle is TWO states only. Loading a
    # development-stability file neither refuses it nor gates recognition —
    # it parses+validates+registers exactly like any other (no third state).
    text = VALID_TOML.replace('stability = "stable"',
                              'stability = "development"')
    prof = PF.load_profile_file(_write(tmp_path, text))
    P.register(prof)
    assert P.get("k3-probe") is prof        # registered, no promotion gate
    assert prof.meta.stability == "development"


# ============================== 3. import-profile CLI (§5.3) ==

def test_import_stores_verbatim_under_profiles_dir(tmp_path):
    src = _write(tmp_path, VALID_TOML, name="src.toml")
    dest = PF.import_profile_file(src, data_dir=tmp_path / "data")
    assert dest == tmp_path / "data" / "profiles" / "k3-probe.toml"
    assert dest.read_bytes() == src.read_bytes()   # verbatim, no drift


def test_import_creates_missing_profiles_dir(tmp_path):
    # 目錄缺＝空集 (§5 precedent): the destination dir is created on store.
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


def test_profiles_dir_honours_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "envdata"))
    assert PF.profiles_dir() == tmp_path / "envdata" / "profiles"


# ============================== 4. leaf placement law (葉目錄零改) ==

def test_loader_lives_in_backend_not_the_profiles_leaf():
    # the tomllib carrier is a non-leaf backend module; the profiles leaf
    # gains NO tomllib edge (the stdlib-only AST pin stays untouched).
    assert (ROOT / "argus" / "backend" / "profile_files.py").is_file()
    for leaf in ("argus/profiles/__init__.py", "argus/profiles/domains.py"):
        assert "tomllib" not in (ROOT / leaf).read_text(encoding="utf-8")


# ============================== 5. dark proof (§9-K3) ==

def test_dark_proof_empty_profiles_dir_golden_digest_unchanged(tmp_path):
    """THE dark leg: with the profiles dir EMPTY (no v2 profile exists), the
    wire golden digest is byte-equal to the committed pin. K3 adds a loader +
    an offline CLI and wires NEITHER into the read plane, so the golden
    (docs/evidence/v0104-profilespec/golden-run/GOLDEN.sha256) is unchanged —
    proven by re-running the golden harness in a fresh process (isolation:
    the harness mutates the global runtime registry)."""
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
        " — K3 must be dark (no read-plane change until a profile file is "
        "loaded AND registered)")


def test_dark_proof_read_faces_never_reference_the_loader():
    """The in-process half of the dark claim: the read-plane modules carry no
    reference to the loader/CLI (no endpoint, no wire key), and merely
    importing the loader registers nothing — the wire cannot change."""
    before = dict(P.PROFILES)
    PF.parse_profile_file               # attribute touch only, no I/O
    assert dict(P.PROFILES) == before   # importing/using registers nothing
    for rel in ("argus/backend/app.py", "argus/backend/query.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "profile_files" not in src, rel
        assert "import-profile" not in src, rel
        assert "import_profile" not in src, rel