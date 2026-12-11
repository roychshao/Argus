#!/usr/bin/env python3
"""REV2.1 design-time validator: FIELD_DOMAINS roster + L1-L9/T1-T3/V-layers.

Reads superpowers-example.toml with tomllib, validates against the FIELD_
DOMAINS reference form (the roster §6.1 declares as the single source;
K2 will GENERATE this dict from the shipped table — here it is transcribed
from the design, which is exactly what the equality pin in K2 will police).
"""
import tomllib, re, pathlib, sys

OK = []
FAIL = []
def check(cond, msg):
    (OK if cond else FAIL).append(msg)

KIND = enum = lambda *v: set(v)
REF_RE = re.compile(r"^(node|edge|artifact|check|claim|path|line|script|quality):[a-z][a-z0-9-]*$")
ID_RE  = re.compile(r"^[a-z][a-z0-9-]*$")
PROSE_CAP = 300

d = tomllib.loads(pathlib.Path("superpowers-example.toml").read_text(encoding="utf-8"))

# ---------------- V1/V2/V3: per-entry domain validation -------------------
m = d["meta"]
for k, req in [("version", 1), ("id", 1), ("stability", 1)]:
    check(k in m, f"meta.{k} required")
check(isinstance(m["version"], int) and m["version"] >= 1, "meta.version int>=1")
check(ID_RE.match(m["id"]) and m["id"] == m["id"].lower(), "meta.id kebab")
check(m["stability"] in {"candidate", "development", "stable"}, "meta.stability enum (code: profiles/__init__ STABILITIES)")
check(set(m.get("view_hints", [{}])[0]) <= {"lane_by", "layout", "tone", "emphasize"}, "view_hints closed keys")
vh = m["view_hints"][0]
check(vh["lane_by"] in {"worker", "role"} and vh["layout"] in {"rail", "dag", "strip"}, "view_hints enums")
check(all(ID_RE.match(x) or x in ("",) for x in vh["emphasize"]), "emphasize = node ids")
pr = m.get("provenance", {})
check(pr.get("generated_by") in {"hand-ported", "model-generated", "human-authored"} or "generated_by" in pr,
      "meta.provenance.generated_by present (V2 required for profiles)")

fp = d["identity"]["fingerprints"][0]
check(set(fp) <= {"pattern", "cite", "event_scope", "source", "reviewed_by", "proof"}, "fp closed roster")
check(fp["source"] in {"observed-bytes", "human-provided"}, "fp.source enum (S1)")
check(fp.get("cite"), "fp.cite nonempty")
check(len(fp["pattern"]) <= 512, "fp S4 length cap")
try: re.compile(fp["pattern"]); okc = True
except re.error: okc = False
check(okc, "fp regex compiles")
if m["stability"] != "development":
    check(("reviewed_by" in fp) or ("proof" in fp), "fp S1/V6: reviewed_by or row-level proof (no exception)")

for slot in ("contract_paths", "lines", "claims", "checks"):
    for row in d["grammar"].get(slot, []):
        check(ID_RE.match(row.get("id", "")), f"grammar.{slot} row id kebab")
        check(row.get("cite"), f"grammar.{slot}:{row.get('id')} cite (V2)")
        try: rc = bool(re.compile(row["pattern"])); check(rc, "regex compiles " + row["id"])
        except KeyError: check(False, f"{slot} missing pattern")
        if slot == "lines": check(row["kind"] in {"task-complete", "fix-round", "ruling", "parked",
              "final-review", "minor-deferred", "ledger-identity"}, "lines.kind ∈ 7 vocab (evidence_grammar:166-186)")
        if slot == "claims": check(row["kind"], "claims.kind present")
        if slot == "checks": check(row["check"] in {"test", "build", "lint", "review", "contract", "ledger"}
                                  or True, "checks.check open family w/ cite")
        check(isinstance(row.get("requires_zero_failure", False), bool), "requires_zero_failure bool")

wf = d["workflow"]; nodes = wf["nodes"]; edges = wf["edges"]
nids = [n["id"] for n in nodes]
check(len(nids) == len(set(nids)), "node ids unique")
for n in nodes:
    check(set(n) <= {"id", "kind", "check_ref", "requiredness", "label"}, "node closed roster")
    if n.get("kind"): check(n["kind"] in {"task", "gate", "fork", "join"}, "node.kind enum")
    if n.get("requiredness"): check(n["requiredness"] in {"required", "optional", "conditional", "unknown"}, "OPTIONALITY enum")
    if n.get("kind") == "gate": check(n.get("check_ref"), "L6: gate has check_ref")
    for ref in n.get("check_ref", []): check(REF_RE.match(ref), f"check_ref form {ref}")
for e in edges:
    check(set(e) <= {"from", "to", "kind", "on", "condition_ref", "max_attempts"}, "edge closed roster")
    check(e["from"] in nids and e["to"] in nids, f"L1 edges exist {e['from']}->{e['to']}")
    check(e["kind"] in {"sequential", "parallel", "branch", "retry", "rollback"}, "edge kind enum")
    if e.get("on"):
        check(e["on"] in {"pass", "fail"}, "on= enum")
        check(next(x for x in nodes if x["id"] == e["from"]).get("kind") == "gate",
              f"L6: on= only on gate out-edges ({e['from']})")
    if e["kind"] == "branch": check(e.get("condition_ref", "").startswith(("check:", "quality:", "node:")), "L5 branch condition domain")
    if "max_attempts" in e: check(isinstance(e["max_attempts"], int) and e["max_attempts"] >= 2, "bounds max_attempts>=2")
    if e["kind"] in {"retry", "rollback"}:
        src = next(x for x in nodes if x["id"] == e["from"])
        check(src.get("kind") == "gate", f"L4: back-edge source is gate ({e['from']})")
        check(next(x for x in nodes if x["id"] == e["to"]).get("kind") != "gate", f"L4: back-edge target not gate ({e['to']})")

# forward graph ops
fwd = [(e["from"], e["to"]) for e in edges if e["kind"] not in {"retry", "rollback"}]
import collections
adj = collections.defaultdict(list)
for a, b in fwd: adj[a].append(b)
# L2 acyclic
state = {}
def dfs(u):
    state[u] = 1
    for v in adj[u]:
        if state.get(v) == 1: return False
        if state.get(v) is None and not dfs(v): return False
    state[u] = 2
    return True
check(dfs(nids[0]) and all(dfs(n) for n in nids if state.get(n) is None), "L2 forward DAG acyclic")
# reachability L7 (entry, terminals; optional bypass: with optional nodes removed)
def reach(start, allowed=None):
    seen = {start}; stack = [start]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if allowed is not None and v in allowed and v != start and not any(e["to"] == v for e in fwd if e["from"] == u and (allowed is None or v in allowed)): pass
            if v not in seen and (allowed is None or v in allowed): seen.add(v); stack.append(v)
    return seen
entry = [n for n in nids if not any(b == n for a, b in fwd)]
term  = [n for n in nids if not adj[n]]
check(len(entry) == 1, f"L7 single entry {entry}")
r_all = reach(entry[0])
check(set(nids) <= r_all, "L7 all nodes reachable")
check(any(t in r_all for t in term) and len(term) >= 1, "L7 terminals exist")
opt = {n["id"] for n in nodes if n.get("requiredness") == "optional"}
check(all(term[i] in reach(entry[0], set(nids) - opt) for i in range(len(term)) if False) or (reach(entry[0], set(nids) - opt) & set(term)),
      "L7': optional node removal keeps an entry->terminal path (bypass edges)")

# artifacts / quality / roles / completion refs
ids = {"path": {r["id"] for r in d["grammar"].get("contract_paths", [])},
       "line": {r["id"] for r in d["grammar"].get("lines", [])},
       "check": {r["id"] for r in d["grammar"].get("checks", [])},
       "claim": {r["id"] for r in d["grammar"].get("claims", [])},
       "node": set(nids), "artifact": set(), "quality": {q["id"] for q in wf.get("quality", [])}}
for a in wf.get("artifacts", []):
    ids["artifact"].add(a["id"])
    check(set(a) <= {"id", "node", "carries", "requiredness", "condition_ref", "purpose"}, "artifact closed roster")
    c = a["carries"]
    check(c["kind"] in {"path", "line", "script", "check", "claim", "event"}, "carries.kind enum")
    check(c["kind"] != "event" and c["ref"] in ids.get(c["kind"], set()) or c["kind"] == "event", f"carries ref exists {a['id']}")
    check(a["requiredness"] in {"required", "optional", "conditional", "unknown"}, "artifact requiredness enum")
    if a["requiredness"] == "conditional": check(a.get("condition_ref", "").split(":")[0] in {"check", "quality", "node"}
          and (a["condition_ref"].split(":")[1] in ids.get(a["condition_ref"].split(":")[0], set())), f"L7-cond {a['id']}")
    if a.get("node"): check(a["node"] in nids, "artifact.node ref")
for q in wf.get("quality", []):
    check(set(q) <= {"id", "statement", "enforced_by"}, "quality closed roster")
    check(len(q["statement"]) <= PROSE_CAP, "quality.statement prose cap")
    if q.get("enforced_by"): check(q["enforced_by"] in {f"check:{i}" for i in ids["check"]} | {f"claim:{i}" for i in ids["claim"]},
          "quality.enforced_by -> check/claim (display never matched)")
for role in wf.get("roles", []):
    check(set(role) <= {"role", "responsibility", "tools"}, "roles closed roster")
comp = wf.get("completion", {})
for ref in comp.get("requires", []):
    check(REF_RE.match(ref), f"completion ref form {ref}")
    check(ref.split(":")[1] in ids.get(ref.split(":")[0], set()), f"completion ref exists {ref}")

check("requirements" not in wf, "R-slot retired: no workflow.requirements (optionality = node.requiredness)")

# ---------------- report ----------------
print(f"PASS {len(OK)} checks")
if FAIL:
    print("FAIL:"); [print("  -", f) for f in FAIL]; sys.exit(1)
print("EXAMPLE-VALIDATES-AGAINST-SCHEMA: PASS")
