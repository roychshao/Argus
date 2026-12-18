#!/usr/bin/env python3
"""K6 (Profile-Spec §9-K6 / §6.1 REV2.2 / §13.3): FIELD_DOMAINS → JSON Schema
machine projector.

Reads ONLY ``argus/profiles/domains.py`` — ``FIELD_DOMAINS`` (the single
source) + the ``V1_LEGACY_*`` frozensets + the ``NAME64`` lexeme constant.
Does NOT read ``_ROW_SLOTS``/``_REGEX_SLOTS`` or any second value-domain
table (§6.1 single-source law: the single input of every downstream in the
generation chain — lint, schema, prompt — is FIELD_DOMAINS itself). Outputs
``docs/schema/profile-spec-v1.json`` (JSON Schema draft 2020-12).

Projection rules (per field-spec, §6.1 type system):

  str        → {"type":"string", "pattern":<format>, "maxLength":<max_len>}
               (an absent key = that constraint is not projected)
  int        → {"type":"integer", minimum/maximum from bounds (None=unbounded→omit)}
  bool       → {"type":"boolean"} (no third state: unknown = key absent)
  enum       → {"type":"string", "enum":[...values listed one by one...]} (no external table)
  ref        → {"type":"string", "x-ref-targets":[...]} — the value is
               ``<kind>:<id>``; kind∈targets and existence (V3) are the
               LOADER's job; the schema only carries an annotation, not a
               pattern enforcement (docs asset, zero wire)
  node-name  → {"type":"string", "pattern":NAME64} (bare lexeme; the
               ``node:`` prefix never matches)
  prose      → {"type":"string", "maxLength":<max_len>} — plane=display,
               bare prose is never pattern-matched; if a list's item spec
               carries a format (approved_by / DPROSE) it is projected onto
               the item — isomorphic to the loader's ``_v2_item_spec`` carry
               rule
  list<T>    → {"type":"array", "items":<item projection>, "maxItems":<max_items>}
  table<T>   → {"type":"object", "properties":{...}, "additionalProperties":false}

presence (orthogonal to value_domain, row-local):

  required           → the parent ``required`` array
  optional           → not in required (absent key = unspecified, legal, §13.2)
  conditional-on:<p> → not in required (a relational constraint = the loader
                       surface, RC4 bidirectional); projected as an
                       ``x-conditional-on`` annotation for the forge prompt to
                       reference

The TOML↔JSON mapping table (§6.1 line 61) is written into the schema top as
``x-toml-mapping``: array-of-tables→rows, absent key→unspecified. The v1 legacy
slots (V1_LEGACY_WORKFLOW_SLOTS / V1_LEGACY_META_SLOTS) are forbidden in v2
files — enforced at the block level by ``additionalProperties:false``;
``x-v1-legacy-forbidden`` lists them for the prompt to reference.

A slot's ARITY (array-of-tables vs inline table) is the TOML carrier
STRUCTURE — it carries no value-domain data; every type/enum/format/bound
below comes from FIELD_DOMAINS. The ARITY matches the loader's TOML shape (the
row-slot handling in ``profile_files`` + the inline-table handling in
``_lint_v2_declarations``), listed one by one here per the §9-K6 task brief.

Equality pins (§6.1:67-70, tests/test_v00103_k6_schema.py): (a) the v2 door's
slots/fields == the FIELD_DOMAINS projection; (b) the generated schema's
required/enum/pattern full set == the FIELD_DOMAINS per-item projection;
(c) the forge prompt's value-domain strings == the schema's same fields. The
schema is a docs asset: **zero wire, zero openapi, zero RE-PIN**.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
DOMAINS_PATH = ROOT / "argus" / "profiles" / "domains.py"
OUT_PATH = ROOT / "docs" / "schema" / "profile-spec-v1.json"


def _load_domains():
    """Load domains.py by path — the generator reads the single-source file
    body directly (no package side effects; domains.py is a stdlib-only leaf,
    K3's AST pin untouched)."""
    spec = importlib.util.spec_from_file_location(
        "_argus_profiles_domains_single_source", DOMAINS_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_D = _load_domains()

#: The single source — this script grows every value domain from this one table
#: only (§6.1 single-source law).
FIELD_DOMAINS = _D.FIELD_DOMAINS
NAME64 = _D.NAME64
V1_LEGACY_WORKFLOW_SLOTS = _D.V1_LEGACY_WORKFLOW_SLOTS
V1_LEGACY_META_SLOTS = _D.V1_LEGACY_META_SLOTS

#: array-of-tables slots (TOML ``[[block.row]]``→rows) — a STRUCTURE marker, not
#: a value-domain table (see the ARITY clause in the module docstring). Nested
#: slots not here = inline table.
_ARRAY_OF_TABLES = frozenset({
    ("meta", "view_hints"),
    ("workflow", "nodes"), ("workflow", "edges"), ("workflow", "artifacts"),
    ("workflow", "quality"), ("workflow", "checks"), ("workflow", "roles"),
})


def _is_field_spec(value) -> bool:
    """A field-spec = a Mapping (MappingProxyType) carrying a ``type`` key;
    nested slots (row fields / inline-table fields) are plain dicts without a
    ``type`` key."""
    return isinstance(value, (Mapping, MappingProxyType)) and "type" in value


# ------------------------------------------------------------- projection core ---

def _field(spec: Mapping) -> dict:
    """One field-spec → a JSON Schema fragment (+ x- annotations)."""
    t = spec["type"]
    if t == "str":
        frag: dict = {"type": "string"}
        if "format" in spec:
            frag["pattern"] = spec["format"]
        if "max_len" in spec:
            frag["maxLength"] = spec["max_len"]
    elif t == "int":
        frag = {"type": "integer"}
        lo, hi = spec.get("bounds") or (None, None)
        if lo is not None:
            frag["minimum"] = lo
        if hi is not None:
            frag["maximum"] = hi
    elif t == "bool":
        frag = {"type": "boolean"}
    elif t == "enum":
        # values listed one by one (§6.1: an enum does not reference an external
        # table — the table itself lists them one by one)
        frag = {"type": "string", "enum": list(spec["values"])}
    elif t == "ref":
        # value = ``<kind>:<id>``; kind∈targets + existence are loader laws
        # (V3/§3.0); the schema carries an x-ref-targets annotation, does not
        # enforce a pattern (docs asset, zero wire).
        frag = {"type": "string", "x-ref-targets": list(spec["targets"])}
    elif t == "node-name":
        # NAME64 lexeme law (§6.1 type system): if the table carries a format it
        # must equal NAME64, otherwise = table drift, the generator reds (loud,
        # not silent).
        fmt = spec.get("format", NAME64)
        if fmt != NAME64:
            raise ValueError(
                f"node-name spec carries a non-NAME64 format {fmt!r} — the "
                "lexeme law is single-sourced from domains.py; drift stops")
        frag = {"type": "string", "pattern": NAME64}
    elif t == "prose":
        # plane=display: bare prose carries no format (never pattern-matched).
        # When a list item spec carries a format (approved_by / DPROSE) it is
        # projected onto the item — isomorphic to the loader's _v2_item_spec
        # carry rule (see _item).
        frag = {"type": "string"}
        if "format" in spec:
            frag["pattern"] = spec["format"]
        if "max_len" in spec:
            frag["maxLength"] = spec["max_len"]
    elif t == "list":
        frag = {"type": "array", "items": _item(spec)}
        if "max_items" in spec:
            frag["maxItems"] = spec["max_items"]
    elif t == "table":
        frag = _object(spec["fields"])
    else:
        raise ValueError(f"unknown field type {t!r} — a domains.py spec error; "
                         "the generator does not guess")
    return frag


def _item(spec: Mapping) -> dict:
    """The per-item projection of list<T> — **key-for-key isomorphic** to the
    loader's ``_v2_item_spec`` carry rule (format/targets/max_len follow to the
    item; item_max_len→the item's max_len), so the schema's item value domain ==
    the loader's item value domain, both from the one table."""
    item = {"type": spec["items"]}
    for key in ("format", "targets", "max_len"):
        if key in spec:
            item[key] = spec[key]
    if "item_max_len" in spec:
        item["max_len"] = spec["item_max_len"]
    return _field(item)


def _object(field_specs: Mapping) -> dict:
    """One object level (row / inline table / table<T> fields / block) → an
    object schema: properties projected one by one + a required array +
    additionalProperties:false (closed keys — the v1 legacy slots are forbidden
    here, and L9's declaration binary is sealed here too)."""
    props: dict = {}
    required: list = []
    for name, spec in field_specs.items():
        frag = _field(spec)
        pres = spec["presence"]
        if pres == "required":
            required.append(name)
        elif pres.startswith("conditional-on:"):
            # A relational constraint (loader surface, RC4 bidirectional) — not a
            # presence; the annotation is for the forge prompt to reference
            # (§6.1 presence modifiers).
            frag["x-conditional-on"] = pres[len("conditional-on:"):]
        # optional → add no key: absent key == unspecified, legal (§13.2)
        props[name] = frag
    return {"type": "object", "properties": props, "required": required,
            "additionalProperties": False}


def _block(block: str) -> dict:
    """One block (meta / workflow) → an object schema. Nested slots are
    projected per the ARITY structure table as array-of-tables or inline table;
    nested slots **never** enter the block's required (absence law: a profile
    may omit view_hints/provenance/nodes/… wholesale, §2)."""
    slots = FIELD_DOMAINS[block]
    props: dict = {}
    required: list = []
    for slot, slot_spec in slots.items():
        if _is_field_spec(slot_spec):
            frag = _field(slot_spec)
            pres = slot_spec["presence"]
            if pres == "required":
                required.append(slot)
            elif pres.startswith("conditional-on:"):
                frag["x-conditional-on"] = pres[len("conditional-on:"):]
            props[slot] = frag
        elif (block, slot) in _ARRAY_OF_TABLES:
            props[slot] = {"type": "array", "items": _object(slot_spec)}
        else:
            props[slot] = _object(slot_spec)
    return {"type": "object", "properties": props, "required": required,
            "additionalProperties": False}


def build_schema() -> dict:
    """FIELD_DOMAINS → the full schema (draft 2020-12). A pure function,
    deterministic (field order = the table's insertion order); equality-pin leg
    (b) re-runs it for a byte-stable comparison."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Argus Profile v1 — meta+workflow declaration surface (FIELD_DOMAINS machine projection)",
        "description": (
            "A waystation in the Profile-Spec §6.1 (REV2.2) generation chain: "
            "the single input for lint (validate()), this schema, and the "
            "Client-Agent prompt is all argus/profiles/domains.py:FIELD_DOMAINS. "
            "This file is machine-generated by scripts/gen_profile_schema.py — "
            "humans do not hand-copy it; a docs asset, zero wire, zero openapi, "
            "zero RE-PIN."),
        # §6.1 line 61: the TOML↔JSON mapping table is written into the schema top.
        "x-toml-mapping": {"array_of_tables": "rows",
                           "absent_key": "unspecified"},
        # v1 legacy slots: forbidden in v2 files (enforced at the block level by
        # additionalProperties:false; this annotation is for the prompt to
        # reference, "mixing them = red").
        "x-v1-legacy-forbidden": {
            "meta": sorted(V1_LEGACY_META_SLOTS),
            "workflow": sorted(V1_LEGACY_WORKFLOW_SLOTS),
        },
        # The loader surface (relational constraints / graph laws / existence
        # laws that do not enter the schema) — an honest marker of the schema's
        # boundary, to stop downstream from mistaking a docs asset for
        # runtime enforcement.
        "x-loader-only": [
            "An absent meta block must not register (validate()'s job, §2)",
            "RC1–RC4 relational constraints (RC4's row-local bidirectional law is "
            "enforced by the loader; the schema carries an x-conditional-on "
            "annotation for the prompt to reference)",
            "L1–L10 registration graph laws (endpoint / DAG / reachable / ref "
            "existence)",
            "The <kind>:<id> prefix law + existence for refs (V3 / §3.0 matrix)",
            "node-name pointer resolution (L1.name)",
            "workflow.completion.requires >=1 (roster §6.1:532, a loader special "
            "law — FIELD_DOMAINS has no min_items key, not projected)",
        ],
        "type": "object",
        "properties": {
            "meta": _block("meta"),
            "workflow": _block("workflow"),
        },
        # The top level is **not** additionalProperties:false — a profile file
        # has six legal blocks (§2: meta/identity/grammar/workflow/conformance/
        # gating); identity/grammar/conformance/gating are not yet in
        # FIELD_DOMAINS (the roster grows in later knives), so their value
        # domains have no table to project from. Closedness lives at the block
        # level (inside meta/workflow, where the v1 legacy slots are forbidden).
    }


def serialize(schema: dict) -> str:
    """Deterministic serialization (indent=2, ensure_ascii=False, trailing
    newline) — the committed file's byte-stable comparison uses the same
    function."""
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


# ------------------------------------------------------- prompt value-domain projection ---

def domain_lines(schema: dict) -> list:
    """The forge prompt's value-domain projection: every **leaf field** (including
    list items, marked ``[]``) gets one canonical line, sorted. Format
    ``<path> :: <domain> :: <presence>``. The forge prompt (repo-internal
    skills/argus-profile-forge/SKILL.md) embeds this block verbatim; equality-pin
    leg (c) diffs "prompt block == schema projection", drift = red.

    Rules: container slots (object / array-of-objects) do not emit a line
    themselves — their leaf fields are expanded by path (``meta.provenance
    .generated_by``, ``workflow.nodes[].id``); an array-of-scalars slot emits its
    own line only when it carries maxItems (to carry the cap information).
    presence is read from the schema (the required array / the x-conditional-on
    annotation) — leg (c) compares prompt vs **schema** (leg (b) already pinned
    schema vs FIELD_DOMAINS)."""
    lines: list = []

    def emit(path: str, frag: dict, presence: str) -> None:
        parts = [frag["type"]]
        for key, label in (("pattern", "pattern"), ("maxLength", "maxLength"),
                           ("minimum", "minimum"), ("maximum", "maximum"),
                           ("maxItems", "maxItems")):
            if key in frag:
                parts.append(f"{label}={frag[key]}")
        if "enum" in frag:
            parts.append("enum=" + "|".join(frag["enum"]))
        if "x-ref-targets" in frag:
            parts.append("targets=" + ",".join(frag["x-ref-targets"]))
        # conditional-on is a presence modifier (§6.1 orthogonality law) — it lives
        # only in the presence segment, not repeated in the value-domain segment.
        lines.append(f"{path} :: {' '.join(parts)} :: {presence}")

    def presence_of(container: dict, name: str) -> str:
        """A field's presence: required array > x-conditional-on annotation >
        optional."""
        if name in container.get("required", ()):
            return "required"
        frag = container["properties"][name]
        if "x-conditional-on" in frag:
            return f"conditional-on:{frag['x-conditional-on']}"
        return "optional"

    def expand(container: dict, prefix: str) -> None:
        """One container level (block / row / inline table) → leaf lines. Object /
        array-of-objects containers recurse and expand themselves (they do not
        emit a line); an array-of-scalars slot emits its own line only when it
        carries maxItems (to carry the cap), the item leaf line always emits."""
        for name, frag in container["properties"].items():
            path = f"{prefix}{name}"
            t = frag.get("type")
            if t == "object":
                # inline table / carries: leaf fields expanded by dotted path
                expand(frag, path + ".")
            elif t == "array":
                items = frag.get("items", {})
                if items.get("type") == "object":
                    # array-of-tables (row slot): row fields recursed by []. path
                    expand(items, path + "[].")
                else:
                    # array-of-scalars: presence belongs to the field itself (when
                    # the list exists it is validated per item — the loader's same
                    # law); the item value domain carries format/targets/maxLength.
                    pres = presence_of(container, name)
                    if "maxItems" in frag:
                        emit(path, frag, pres)
                    emit(path + "[]", items, pres)
            else:
                emit(path, frag, presence_of(container, name))

    for block, bfrag in schema["properties"].items():
        expand(bfrag, block + ".")
    return sorted(lines)


# ------------------------------------------------------------------- CLI ---

def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out = Path(argv[0]) if argv else OUT_PATH
    schema = build_schema()
    text = serialize(schema)
    # self-check: draft 2020-12 meta-schema compliance (jsonschema when present;
    # missing → skip, the equality-pin tests check_schema separately)
    try:
        from jsonschema.validators import Draft202012Validator
        Draft202012Validator.check_schema(schema)
    except ImportError:
        pass
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"profile schema written: {out} ({len(text)} bytes, "
          f"{len(domain_lines(schema))} value-domain lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())