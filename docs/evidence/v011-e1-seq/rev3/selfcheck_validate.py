#!/usr/bin/env python3
"""E-1 rev3 GRAMMAR SELF-CHECK validator (design-time artifact).

Consumes grammar.ebnf's productions + constraints C1-C10 as a structural
table and grammar_examples.yaml as data. THIS FILE IS THE ACCEPTANCE-TEST
SEED for the implementation knife: same logic moves into the registration
lint (`_check_rows` recursion, profiles/__init__.py) and a pytest that runs
examples.yaml expecting pass/fail per entry. Stdlib + yaml only.

Exit 0 iff every example meets its declared `expect`.
"""
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - implementation knife pins this dep
    sys.exit("pyyaml required")

HERE = Path(__file__).parent
OCC_FIELDS = {"command", "check", "verdict", "worker", "binding_strength",
              "row_hit"}
ENVELOPE = {"occurred_at", "trace.run_id", "trace.worker_id", "trace.stage_id",
            "trace.parent_worker_id", "source.runtime", "source.native_type"}
EVENT_FIELDS = ENVELOPE | {"command", "seq"}
PAYLOAD_FIELDS = {  # events.py:76-86 closed sets (design §2.2 payload table)
    "run_started": {"title", "model", "runtime_version"},
    "run_status": {"status", "end_reason", "usage"},
    "stage_marker": {"stage_name", "stage_kind"},
    "worker_spawned": {"goal_excerpt", "model"},
    "worker_status": {"status"},
    "tool_call": {"name", "args_excerpt"},
    "tool_result": {"name", "ok", "text_excerpt"},
    "artifact": {"path", "artifact_kind", "summary"},
    "message": {"role", "text"},
}
KINDS = set(PAYLOAD_FIELDS)
VERDICTS = {"passed", "failed", "not_observed"}
RULE_KEYS = {"rule", "before", "after", "associate", "between", "cite"}
KEYEXPR_STR = {"command"}
TOKEN_RE = re.compile  # registration compiles patterns (law: fail at load)


def err(msg):
    err.log.append(msg)
err.log = []


def check_endpoint(node, at):
    if not isinstance(node, dict) or len(node) != 1 or \
            list(node)[0] not in ("event", "occurrence"):
        err(f"{at}: endpoint must be a one-key map {{event:}} or {{occurrence:}}")
        return
    plane = list(node)[0]
    check_predicate(node[plane], plane, f"{at}.{plane}")


def check_predicate(node, plane, at):
    if not isinstance(node, dict) or not node or set(node) - {"kind", "where", "any_of"}:
        err(f"{at}: predicate keys must be a non-empty subset of kind/where/any_of")
        return
    if "any_of" in node:
        if plane == "occurrence" and "kind" in node:
            err(f"{at}: occurrence predicate has no kind column (C4)")
        for i, sub in enumerate(node["any_of"]):
            if not isinstance(sub, dict) or set(sub) - {"kind", "where"} or "any_of" in sub:
                err(f"{at}.any_of[{i}]: nested any_of forbidden (C2)")
            else:
                check_predicate({**sub} if sub else {"kind": "any"}, plane,
                                f"{at}.any_of[{i}]")
    if "kind" in node:
        ks = node["kind"]
        vals = ks if isinstance(ks, list) else [ks]
        for v in vals:
            if v != "any" and v not in KINDS:
                err(f"{at}: unknown kind {v!r}")
    for i, fm in enumerate(node.get("where", [])):
        check_field_match(fm, plane, f"{at}.where[{i}]")
    if "kind" not in node and "where" not in node and "any_of" not in node:
        err(f"{at}: empty predicate (C2)")


def path_ok(field, plane):
    if plane == "occurrence":
        if field in OCC_FIELDS:
            return True
        return field in ENVELOPE or field.startswith("trace.") or field.startswith("metadata.")
    if field.startswith("payload."):
        return True  # kind-gated at registration when kinds resolve (C3)
    return field in EVENT_FIELDS or field == "kind" or field.startswith("source.")


def check_field_match(fm, plane, at):
    if not isinstance(fm, dict):
        err(f"{at}: field-match must be a map")
        return
    keys = set(fm)
    op = fm.get("op")
    legal = {"eq": {"field", "op", "value", "cite"},
             "in": {"field", "op", "values", "cite"},
             "match": {"field", "op", "pattern", "cite"},
             "present": {"field", "op", "cite"}}
    needs = {"eq": "value", "in": "values", "match": "pattern"}
    if op not in legal or not keys <= legal[op] or "field" not in keys \
            or (op in needs and needs[op] not in keys):
        err(f"{at}: field-match/op shape illegal (EBNF <field-match>)")
        return
    field = fm["field"]
    if not path_ok(field, plane):
        err(f"{at}: field {field!r} not matchable on the {plane} plane (C3/C4)")
    if field == "seq" and op not in ("eq", "in"):
        err(f"{at}: seq only eq/in — no ordering operand (C3)")
    if field == "verdict" and "value" in fm and fm["value"] not in VERDICTS:
        err(f"{at}: verdict value outside closed set")
    if op == "match":
        try:
            re.compile(fm["pattern"])
        except re.error as e:
            err(f"{at}: regex unparseable: {e}")


def check_keyexpr(kx, at):
    if isinstance(kx, str):
        if kx not in KEYEXPR_STR:
            err(f"{at}: bare keyexpr string must be 'command'")
        return
    if not isinstance(kx, dict):
        err(f"{at}: keyexpr must be string or map")
        return
    if "const" in kx:
        err(f"{at}: const() is RESERVED and rejected at registration (C8)")
        return
    if set(kx) == {"field"}:
        if kx["field"] == "seq":
            err(f"{at}: seq forbidden as an association key (C3)")
        return
    if "tokens" in kx:
        if set(kx) - {"tokens", "from"}:
            err(f"{at}: tokens() keys must be tokens[/from]")
            return
        try:
            re.compile(kx["tokens"])
        except re.error as e:
            err(f"{at}: tokens regex unparseable: {e}")
        frm = kx.get("from", "command")
        if isinstance(frm, dict):
            if set(frm) != {"field"}:
                err(f"{at}: from must be 'command' or {{field: path}}")
        elif frm != "command":
            err(f"{at}: from must be 'command' or {{field: path}}")
        return
    err(f"{at}: keyexpr form unknown")


def check_rule(entry, i):
    at = f"rules[{i}]"
    if not isinstance(entry, dict):
        err(f"{at}: rule entry must be a map")
        return
    keys = set(entry)
    if keys == {"rule", "ref"}:
        return
    if keys - RULE_KEYS or "between" not in keys and keys != {"rule", "before", "after", "associate", "cite"}:
        err(f"{at}: rule keys not a legal full-rule shape (C1 closed set)")
        return
    for req in ("rule", "before", "after", "associate", "cite"):
        if req not in entry:
            err(f"{at}: missing required {req!r}")
            return
    check_endpoint(entry["before"], f"{at}.before")
    check_endpoint(entry["after"], f"{at}.after")
    bt = entry.get("between", "absent")
    if bt != "absent":
        if not isinstance(bt, dict) or not bt or set(bt) - {"require", "forbid"}:
            err(f"{at}.between: must be absent or a require/forbid map (C9)")
        else:
            for side in ("require", "forbid"):
                if side in bt:
                    check_endpoint(bt[side], f"{at}.between.{side}")
    assoc = entry["associate"]
    if not isinstance(assoc, list) or not assoc:
        err(f"{at}.associate: needs >= 1 clause (C1)")
        return
    for j, cl in enumerate(assoc):
        cat = f"{at}.associate[{j}]"
        if not isinstance(cl, dict) or set(cl) - {"match", "a_key", "b_key", "context"} or \
                not {"match", "a_key", "b_key"} <= set(cl):
            err(f"{cat}: clause keys must be match/a_key/b_key[/context]")
            continue
        if cl["match"] not in ("equality", "overlap"):
            err(f"{cat}: match ∈ equality|overlap")
        if cl.get("context", "any") not in ("same_stream", "any"):
            err(f"{cat}: context ∈ same_stream|any")
        check_keyexpr(cl["a_key"], f"{cat}.a_key")
        check_keyexpr(cl["b_key"], f"{cat}.b_key")


def main():
    doc = yaml.safe_load((HERE / "grammar_examples.yaml").read_text())
    assert doc["root"] == "rule-lines"
    for entry in doc["examples"]:
        err.log.clear()
        check_rule(entry["value"][0] if isinstance(entry["value"], list)
                   else entry["value"], 0)
        got = "pass" if not err.log else "fail"
        mark = "OK " if got == entry["expect"] else "MISMATCH"
        print(f'{mark} {entry["name"]}: expect={entry["expect"]} got={got}'
              + (" :: " + "; ".join(err.log) if err.log and got == "fail" else ""))
        if mark == "MISMATCH":
            sys.exit(1)
    print(f"self-check green: {len(doc['examples'])} examples against grammar.ebnf")


if __name__ == "__main__":
    main()
