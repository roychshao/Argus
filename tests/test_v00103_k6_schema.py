"""v0.0.10.3 knife K6 — the profile schema generator + the three equality
pins (Profile-Spec §9-K6 / §6.1 REV2.2 / §13.3; docs-side asset).

The knife law this file enforces:

  * SINGLE SOURCE — ``scripts/gen_profile_schema.py`` reads ONLY
    ``argus/profiles/domains.py`` ``FIELD_DOMAINS`` (loaded by path, no
    package import; no second value-domain table, no ``_ROW_SLOTS``) and
    machine-projects ``docs/schema/profile-spec-v1.json`` (JSON Schema
    draft 2020-12). The committed file is byte-stable under regeneration.
  * equality pins (three legs, §6.1:67-70 — any drift == red):
      (a) the v2 door's slots/fields == the FIELD_DOMAINS projection, and
          the hand-written v1 rosters (``_ROW_SLOTS``/``_REGEX_SLOTS``)
          cover DISJOINT blocks — no slot is tabled twice. RECORDED
          (task-brief premise correction): K2 did NOT make the v1
          ``_ROW_SLOTS`` derive from FIELD_DOMAINS — those blocks
          (identity/grammar/conformance) are not yet in the table (the
          roster grows in later knives); K2 made the v2 path read the
          table DIRECTLY. The pin proves the truth that holds: block
          disjointness + the door behaviorally enforcing the table's
          presence projection (row-local required/conditional-on/
          closed-roster laws, swept field-by-field below);
      (b) the schema's required/enum/pattern/bounds full set == the
          FIELD_DOMAINS per-field projection (this file re-derives the
          mapping as an INDEPENDENT witness — two implementations that
          agree);
      (c) the forge prompt's value-domain block == the schema's same
          fields (the skill package is repo-INTERNAL at
          ``skills/argus-profile-forge/``; the leg records loudly when the
          package is missing);
  * DARK (§9-K6) — zero wire, zero openapi drift beyond the cut:
    the wire golden digest moves WITH the wire cut (Roy 12/12: the wire
    CHANGED — the pin is RE-PINNED with the regenerated harness run; the
    old 1f41b393… digest is dead), the K3 dark-leg pattern re-runs it,
    and no runtime module references the schema asset.

RECORDED gaps (recorded, not bypassed):
  * ``meta.display_name`` is tabled in FIELD_DOMAINS (prose ≤80) but the
    v2 door's scalar list (``_V2_META_SCALARS``) does not value-check it
    (a v1 display slot, consumed by query.py) — the schema faithfully
    projects the table; the door's enforcement gap predates K6 and is
    owned by a later knife. The pin below RECORDS the gap (it reds when
    a later knife closes it, forcing a conscious update).
  * ``workflow.completion.requires ≥1`` is a loader special law (roster
    §6.1:532) with NO min_items key in the table — the schema does not
    project it (x-loader-only records it); the sweep pins the loader side.
"""
import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from argus import profiles as P
from argus.profiles import domains as D

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "scripts" / "gen_profile_schema.py"
SCHEMA_PATH = ROOT / "docs" / "schema" / "profile-spec-v1.json"
#: The skill package moved repo-INTERNAL (skills/) — the shipped prompt is the
#: repo copy, so leg (c) reads it here (not the stale external ../ location).
FORGE_DIR = ROOT / "skills" / "argus-profile-forge"
GOLDEN_PIN = (ROOT / "docs" / "evidence" / "v0104-profilespec"
              / "golden-run" / "GOLDEN.sha256")
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"

#: slot ARITY — TOML carrier STRUCTURE (array-of-tables vs inline table),
#: mirrored from the §9-K6 task brief; carries NO value-domain data (the
#: generator declares the same map; value domains all come from the table).
_ARRAY_OF_TABLES = {
    ("meta", "view_hints"),
    ("workflow", "nodes"), ("workflow", "edges"), ("workflow", "artifacts"),
    ("workflow", "quality"), ("workflow", "checks"), ("workflow", "roles"),
}


def _load_generator():
    spec = importlib.util.spec_from_file_location("gen_profile_schema_k6",
                                                  GENERATOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _load_generator()


def _meta(**kw):
    kw.setdefault("stability", "stable")
    return P.MetaBlock(version=2, id="k6-probe", **kw)


def _wf(**kw):
    return P.WorkflowBlock(version=2, **kw)


def _profile(**wfkw):
    """A legal meta + the workflow under probe (validate() takes ONE Profile;
    the probe only touches the workflow slots, meta stays minimal-legal)."""
    return P.Profile(meta=_meta(), workflow=_wf(**wfkw))


# ================== 1. leg (a): single source + door == projection ==


def test_a1_generator_reads_only_the_single_source():
    """The generator reads the single-source FILE by path: its DOMAINS_PATH
    IS argus/profiles/domains.py, its table is content-equal to the
    package's (path-loading yields a distinct module instance — identity
    is not the law; "one table, no second copy" is), and its AST carries NO
    ``argus*`` import — it never pulls the package, never a second table."""
    assert G.DOMAINS_PATH == ROOT / "argus" / "profiles" / "domains.py"
    assert G.FIELD_DOMAINS == D.FIELD_DOMAINS
    tree = ast.parse(GENERATOR.read_text(encoding="utf-8"))
    legal_roots = {"__future__", "importlib", "json", "sys", "collections",
                   "pathlib", "types", "jsonschema"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots = {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            roots = {(node.module or "").split(".")[0]}
        else:
            continue
        assert roots <= legal_roots, (
            f"generator import {roots} escapes the stdlib+jsonschema set — "
            "the single-source law allows no argus* package import")
    src = GENERATOR.read_text(encoding="utf-8")
    assert "_ROW_SLOTS[" not in src and "P._ROW" not in src


def test_a2_block_rosters_are_disjoint():
    """12/12 cut: FIELD_DOMAINS covers {meta, workflow} — and the
    hand-written v1 rosters (_ROW_SLOTS/_REGEX_SLOTS, the
    identity/grammar/conformance/gating blocks) are CUT with the
    registration machinery. The leaf carries NO second table at all:
    the single-source law is now structural (validate() reads the table
    directly; there is nothing left that could table a slot twice)."""
    assert set(D.FIELD_DOMAINS) == {"meta", "workflow"}
    assert not hasattr(P, "_ROW_SLOTS")
    assert not hasattr(P, "_REGEX_SLOTS")
    # the CUT blocks leave zero trace on the leaf vocabulary
    for gone in ("IdentityBlock", "GrammarBlock", "ConformanceBlock",
                 "GatingBlock"):
        assert not hasattr(P, gone), gone


def test_a3_v2_door_slot_coverage():
    """Every FIELD_DOMAINS slot is handled by the v2 door — except the
    RECORDED display_name gap (the door does not value-check it; the
    schema projects the table anyway)."""
    wf_slots = set(D.FIELD_DOMAINS["workflow"])
    assert set(P._V2_ROW_SLOTS) == wf_slots - {"version", "completion"}
    meta_slots = set(D.FIELD_DOMAINS["meta"])
    door = set(P._V2_META_SCALARS) | {"version", "id", "stability",
                                      "view_hints", "provenance"}
    # RECORDED gap: display_name — v1 display slot, no v2 value-check.
    assert meta_slots - door == {"display_name"}
    assert "display_name" not in P._V2_META_SCALARS


def _red(profile, match):
    with pytest.raises(ValueError, match=match):
        P.validate(profile)


def test_a4_nodes_presence_projection():
    """The door enforces the table's nodes projection: required id, the
    conditional-on obligation (RC4, both directions), closed roster."""
    P.validate(_profile(nodes=({"id": "n1"},)))   # baseline legal
    # a single isolated node is the legal one-node graph (L7 RECORDED).
    _red(_profile(nodes=({"kind": "task"},)), "missing required field")
    _red(_profile(nodes=({"id": "n1", "requiredness": "conditional"},)),
         "required when requiredness")
    _red(_profile(nodes=({"id": "n1", "condition_ref": "check:c1"},)),
         "does not hold")
    _red(_profile(nodes=({"id": "n1", "bogus": "x"},)), "unknown slot name")


def test_a5_edges_presence_projection():
    two = ({"id": "n1"}, {"id": "n2"})
    P.validate(_profile(nodes=two,
                        edges=({"from": "n1", "to": "n2",
                                "kind": "sequential"},)))
    _red(_profile(nodes=two, edges=({"to": "n2", "kind": "sequential"},)),
         "missing required field")
    _red(_profile(nodes=two, edges=({"from": "n1", "kind": "sequential"},)),
         "missing required field")
    _red(_profile(nodes=two, edges=({"from": "n1", "to": "n2"},)),
         "missing required field")
    # branch obligates condition_ref (RC4)
    _red(_profile(nodes=two,
                  edges=({"from": "n1", "to": "n2", "kind": "branch"},)),
         "required when kind")
    # bounds law: max_attempts >= 2 (table bounds=(2, None))
    _red(_profile(nodes=two,
                  edges=({"from": "n1", "to": "n2", "kind": "sequential",
                          "max_attempts": 1},)), "must be >=")


def test_a6_artifacts_presence_projection():
    base = {"id": "a1", "requiredness": "required",
            "carries": {"kind": "event", "ref": "report"}}
    P.validate(_profile(artifacts=(dict(base),)))   # baseline legal
    for drop in ("id", "requiredness", "carries"):
        row = {k: v for k, v in base.items() if k != drop}
        _red(_profile(artifacts=(row,)), "missing required field")
    # the nested carries table is closed + its own requireds
    _red(_profile(artifacts=({**base, "carries": {"ref": "report"}},)),
         "missing required key")
    # conditional obligates condition_ref (RC4)
    _red(_profile(artifacts=({**base, "requiredness": "conditional"},)),
         "required when requiredness")


def test_a6b_artifacts_path_optional_field():
    """The artifacts row's optional ``path`` field (observation-face knife,
    controller ruling R6): a row may carry a verbatim file path — the
    machine-matchable binding; ``carries`` stays the door-legal event shape
    (kind="event", open set) and ``carries.ref`` plays NO role in the
    matcher. Optional presence keeps every existing legal row legal
    (absence law — the a6 baseline row is path-free and stays green).
    ``path=""`` is DOOR-LEGAL: the non-empty law is prose-only (pre-flight
    ruling R1 — the str spec carries no non-empty check; the derivation
    ignores empty paths, pinned in Task 4)."""
    base = {"id": "a1", "requiredness": "required",
            "carries": {"kind": "event", "ref": "report"}}
    P.validate(_profile(artifacts=(dict(base),)))   # path absent — legal (a6 baseline)
    P.validate(_profile(artifacts=({**base, "path": "docs/plan.md"},)))
    P.validate(_profile(artifacts=({**base, "path": ""},)))   # "" DOOR-LEGAL (R1)
    # over-255 path reds per the table (max_len=255)
    _red(_profile(artifacts=({**base, "path": "x" * 256},)),
         "must be at most 255 chars")


def test_a7_quality_roles_presence_projection():
    P.validate(_profile(quality=({"id": "q1", "statement": "statement"},)))
    _red(_profile(quality=({"statement": "statement"},)), "missing required field")
    _red(_profile(quality=({"id": "q1"},)), "missing required field")
    P.validate(_profile(roles=({"role": "r1", "tools": ("ledger",)},)))
    _red(_profile(roles=({"tools": ("ledger",)},)), "missing required field")
    _red(_profile(roles=({"role": "r1"},)), "missing required field")
    # item value domain from the table (TOOLNAME format)
    _red(_profile(roles=({"role": "r1", "tools": ("BAD TOOL",)},)),
         "does not match the required format")


def test_a8_meta_inline_tables_projection():
    P.validate(P.Profile(meta=_meta(provenance={"generated_by":
                                                 "hand-ported"})))
    _red(P.Profile(meta=_meta(provenance={"model": "x"})),
         "missing required field")
    # completion: requires required + the loader's >=1 special law
    a1 = {"id": "a1", "requiredness": "required",
          "carries": {"kind": "event", "ref": "report"}}
    P.validate(_profile(artifacts=(a1,),
                        completion={"requires": ("artifact:a1",)}))
    _red(_profile(artifacts=(a1,), completion={"note": "x"}),
         "missing required field")
    _red(_profile(artifacts=(a1,), completion={"requires": ()}), ">=1")


def test_a9_meta_view_hints_rows_projection():
    """view_hints rows: closed keys + enum value domains from the table."""
    P.validate(P.Profile(meta=_meta(view_hints=({"lane_by": "worker"},))))
    _red(P.Profile(meta=_meta(view_hints=({"bogus": 1},))),
         "unknown slot name")
    _red(P.Profile(meta=_meta(view_hints=({"lane_by": "carrier"},))),
         "must be one of")


def test_a10_meta_scalar_value_probes():
    """The scalar slots' value domains are the table's (prose non-empty;
    list item formats) — the door reads them from FIELD_DOMAINS."""
    _red(P.Profile(meta=_meta(purpose="")), "prose must be a non-empty")
    _red(P.Profile(meta=_meta(groups=("Bad Group",))),
         "does not match the required format")


# ================== 2. leg (b): schema == FIELD_DOMAINS full set ==


def _is_field_spec(value) -> bool:
    from collections.abc import Mapping
    from types import MappingProxyType
    return isinstance(value, (Mapping, MappingProxyType)) and "type" in value


def _expected(spec) -> dict:
    """The INDEPENDENT witness of the mapping rules — re-derived here
    (not imported from the generator), so two implementations must agree
    (a bug in one reds the pair)."""
    t = spec["type"]
    if t == "str":
        f = {"type": "string"}
        if "format" in spec:
            f["pattern"] = spec["format"]
        if "max_len" in spec:
            f["maxLength"] = spec["max_len"]
    elif t == "int":
        f = {"type": "integer"}
        lo, hi = spec.get("bounds") or (None, None)
        if lo is not None:
            f["minimum"] = lo
        if hi is not None:
            f["maximum"] = hi
    elif t == "bool":
        f = {"type": "boolean"}
    elif t == "enum":
        f = {"type": "string", "enum": list(spec["values"])}
    elif t == "ref":
        f = {"type": "string", "x-ref-targets": list(spec["targets"])}
    elif t == "node-name":
        f = {"type": "string", "pattern": D.NAME64}
    elif t == "prose":
        f = {"type": "string"}
        if "format" in spec:
            f["pattern"] = spec["format"]
        if "max_len" in spec:
            f["maxLength"] = spec["max_len"]
    elif t == "list":
        item = {"type": spec["items"]}
        for key in ("format", "targets", "max_len"):
            if key in spec:
                item[key] = spec[key]
        if "item_max_len" in spec:
            item["max_len"] = spec["item_max_len"]
        f = {"type": "array", "items": _expected(item)}
        if "max_items" in spec:
            f["maxItems"] = spec["max_items"]
    elif t == "table":
        f = _expected_object(spec["fields"])
    else:
        raise AssertionError(f"unknown field type {t!r}")
    return f


def _expected_field(spec) -> dict:
    """One field's expected fragment (including the conditional-on annotation —
    the annotation lives at the field level, same law as the generator's
    _object)."""
    f = _expected(spec)
    pres = spec["presence"]
    if pres.startswith("conditional-on:"):
        f["x-conditional-on"] = pres[len("conditional-on:"):]
    return f


def _expected_object(field_specs) -> dict:
    props, required = {}, []
    for name, spec in field_specs.items():
        props[name] = _expected_field(spec)
        if spec["presence"] == "required":
            required.append(name)
    return {"type": "object", "properties": props, "required": required,
            "additionalProperties": False}


def test_b1_committed_schema_is_valid_draft_2020_12():
    pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    from jsonschema.validators import Draft202012Validator
    Draft202012Validator.check_schema(schema)


def test_b2_schema_equals_field_domains_projection():
    """The full-set leg: walk FIELD_DOMAINS, re-derive each field's fragment
    (independent witness), compare to the committed schema property —
    full fragment equality covers required/enum/pattern/bounds/
    max_len/max_items/x-ref-targets/x-conditional-on at once. Plus the
    reverse: no schema property exists that the table does not table."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    for block, slots in D.FIELD_DOMAINS.items():
        bprop = schema["properties"][block]
        assert bprop["type"] == "object"
        assert bprop["additionalProperties"] is False
        # reverse: the block's property set == the table's slot set
        assert set(bprop["properties"]) == set(slots)
        expected_required = []
        for slot, spec in slots.items():
            prop = bprop["properties"][slot]
            if _is_field_spec(spec):
                assert prop == _expected_field(spec), f"{block}.{slot} drift"
                if spec["presence"] == "required":
                    expected_required.append(slot)
                if spec["presence"].startswith("conditional-on:"):
                    # A conditional presence is a relational constraint — it does
                    # not enter required (already compared above); the annotation
                    # is included in _expected_field's fragment equality.
                    assert slot not in bprop.get("required", [])
            else:
                # nested slot: array-of-tables vs inline table (STRUCTURE)
                assert slot not in bprop.get("required", []), (
                    "nested slots are never block-required (absence law)")
                if (block, slot) in _ARRAY_OF_TABLES:
                    assert prop["type"] == "array"
                    container = prop["items"]
                else:
                    assert prop["type"] == "object"
                    container = prop
                assert container["additionalProperties"] is False
                assert set(container["properties"]) == set(spec), \
                    f"{block}.{slot} roster drift"
                nested_required = []
                for fname, fspec in spec.items():
                    fprop = container["properties"][fname]
                    assert fprop == _expected_field(fspec), \
                        f"{block}.{slot}.{fname} drift"
                    if fspec["presence"] == "required":
                        nested_required.append(fname)
                    if fspec["presence"].startswith("conditional-on:"):
                        assert fname not in container.get("required", [])
                assert container["required"] == nested_required
        assert bprop["required"] == expected_required
    # top-level annotations: the TOML↔JSON mapping + the v1 boundary
    assert schema["x-toml-mapping"] == {"array_of_tables": "rows",
                                        "absent_key": "unspecified"}
    assert schema["x-v1-legacy-forbidden"] == {
        "meta": sorted(D.V1_LEGACY_META_SLOTS),
        "workflow": sorted(D.V1_LEGACY_WORKFLOW_SLOTS)}


def test_b3_committed_file_is_byte_stable():
    """Regeneration determinism: build_schema()+serialize() reproduces the
    committed file byte-for-byte (nobody hand-edits the docs asset)."""
    committed = SCHEMA_PATH.read_text(encoding="utf-8")
    assert G.serialize(G.build_schema()) == committed


def test_b4_instance_positive_and_must_reject():
    """The schema has teeth: a legal instance validates; the six defect
    probes are all REJECTED (required/enum/pattern/additionalProperties/
    minimum + the v1-legacy boundary)."""
    pytest.importorskip("jsonschema")
    import jsonschema
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    good = {
        "meta": {"version": 2, "id": "k6-probe", "stability": "development",
                 "purpose": "k6 equivalence-pin instance"},
        "workflow": {"version": 2,
                     "nodes": [{"id": "plan", "kind": "task"},
                               {"id": "review-gate", "kind": "gate"}],
                     "edges": [{"from": "plan", "to": "review-gate",
                                "kind": "sequential"}]},
    }
    jsonschema.validate(good, schema)  # must not raise
    import copy
    probes = []
    d = copy.deepcopy(good); d["meta"].pop("stability")
    probes.append(("meta.stability absent", d))
    d = copy.deepcopy(good); d["meta"]["stability"] = "beta"
    probes.append(("stability out of range", d))
    d = copy.deepcopy(good); d["meta"]["id"] = "Bad_ID"
    probes.append(("id not in ID format", d))
    d = copy.deepcopy(good); d["meta"]["labels"] = {"zh": "probe"}
    probes.append(("v1 legacy meta.labels", d))
    d = copy.deepcopy(good); d["workflow"]["nodes"][0]["weight"] = 1
    probes.append(("row unknown key (closed)", d))
    d = copy.deepcopy(good)
    d["workflow"]["edges"][0]["max_attempts"] = 1
    probes.append(("max_attempts lower bound", d))
    for label, bad in probes:
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema)


# ====== 3. leg (c): prompt-package content pins (repo-INTERNAL; post-95a9a52
#  re-pin — skill split across SKILL.md+LAWS.md+RUN-LAWS.md, machine
#  VALUE-DOMAIN block retired; owner ruling Roy 12/18, see test_c1) ==


def _prompt_text():
    """The client-facing prompt = the WHOLE skill package. The 22KB→6KB
    simplification (95a9a52) split it across SKILL.md + LAWS.md + RUN-LAWS.md,
    so reading only SKILL.md would miss drift in the siblings. Concatenate all
    three; a keyword removed from ANY of them reddens the leg."""
    path = FORGE_DIR / "SKILL.md"
    if not path.is_file():
        pytest.skip("argus-profile-forge skill package not found at "
                    "skills/argus-profile-forge/ (repo-INTERNAL) — leg (c) "
                    "requires the repo-internal skill package")
    parts = []
    for name in ("SKILL.md", "LAWS.md", "RUN-LAWS.md"):
        p = FORGE_DIR / name
        if p.is_file():
            parts.append(p.read_text(encoding="utf-8"))
    return "\n".join(parts)


def test_c1_prompt_value_domains_section_present():
    """Leg (c), RE-PINNED by owner ruling (Roy 12/18): the 22KB→6KB skill
    simplification (95a9a52) retired the machine-embedded VALUE-DOMAIN block in
    favor of a hand-written "## Value domains" table. The byte-exact
    prompt==schema comparison is no longer applicable — single-source
    enforcement now lives in legs (a)+(b) (domains.py -> schema, byte-stable
    regen). This leg consciously narrows to: the prompt carries a value-domains
    section that names the schema as its generation source. Drift inside the
    hand-written table is bounded by its "Do not hand-edit" discipline, not by
    a byte pin. If the machine-embedding law is ever restored, re-embed the
    generator block and re-pin line-for-line here."""
    text = _prompt_text()
    assert "## Value domains" in text, (
        "the forge prompt lost its value-domains section — the client agent "
        "needs the field-constraint reference to forge a valid profile")
    assert "Generated from schema" in text, (
        "the value-domains section must name the schema as its source "
        "(single-source discipline: the table is generated, never hand-authored)")


def test_c2_prompt_answers_the_five_things():
    """§5 + the 12/18 simplification: the model must answer FIVE things: name
    + purpose + phase split + per-node done signal + artifacts. (The
    pre-simplification skill said FOUR; the fifth — artifacts, required for the
    diagram to advance — is now a must-answer.)"""
    text = _prompt_text()
    for keyword in ("Name", "Purpose", "Phase split", "Done signal", "Artifacts"):
        assert keyword in text, f"prompt is missing must-answer thing '{keyword}'"


def test_c3_prompt_encodes_the_trigger_override():
    """Roy 12/12 override (vault :122): the client agent AUTO-triggers
    when developing software — check Argus enabled → write TOML → import.
    This OVERRIDES the §5 default (zero-fit prompt once)."""
    text = _prompt_text()
    for keyword in ("Auto-trigger", "development", "Argus", "import"):
        assert keyword in text, f"prompt is missing trigger-logic keyword '{keyword}'"


def test_c4_prompt_encodes_the_unspecified_discipline():
    """§13.2: the ONLY legal unspecified writing is key ABSENCE — never
    empty string / null / empty list."""
    text = _prompt_text()
    assert "Omit the whole key" in text
    for banned in ("empty string", "null", "empty list"):
        assert banned in text


def test_c5_prompt_encodes_the_run_declaration_law():
    """Explicit-run-lifecycle plan Task 7 — the client contract: the main
    agent's import DECLARES A NEW RUN (the run's door); reuse = re-import =
    a NEW run, never a silent join of the old one; a worker NEVER mints a
    run — its import binds an inner profile (first-wins). Additive pin in
    the c2-c4 keyword-presence style; the run/worker law now lives in
    RUN-LAWS.md, which _prompt_text() reads as part of the package."""
    text = _prompt_text()
    for keyword in ("DECLARES A NEW RUN", "the run's door",
                    "Reuse = re-import = new run", "NEVER mints a run",
                    "First-wins"):
        assert keyword in text, f"prompt is missing run-law keyword '{keyword}'"


# ================== 4. dark proof (§9-K6) ==


def test_dark_proof_empty_profiles_dir_golden_digest_unchanged(tmp_path):
    """THE dark leg (K3 pattern re-run): with the profiles dir EMPTY the
    wire golden digest is byte-equal to the committed pin — K6 adds a
    docs-side generator + a repo-INTERNAL skill package and wires NEITHER
    into the read plane, so ``1f41b393…`` cannot move."""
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
        f"wire golden drifted: {got} != {pin} — K6 must be dark")


def test_dark_proof_no_runtime_module_references_the_schema_asset():
    """Zero-wire structural half: no runtime module imports/references the
    schema JSON or the generator (the schema is a docs asset; the read
    plane cannot see it)."""
    hits = []
    for py in (ROOT / "argus").rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if "profile-spec-v1" in text or "gen_profile_schema" in text:
            hits.append(str(py.relative_to(ROOT)))
    assert hits == [], f"runtime modules reference the docs asset: {hits}"