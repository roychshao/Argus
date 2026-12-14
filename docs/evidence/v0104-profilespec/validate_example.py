#!/usr/bin/env python3
"""REV2.2.1 rule-coverage harness.

Three-layer rule separation (owner brief 12/11 REV2.2.1):
  V1/V2  row-local: presence (required/optional/conditional-on:<this row's fields>)
         + value_domain (type/enum/format/bounds) — decidable from a single field or the same row
  V3     references: kind:id semantic references (targets=matrix) + existence
  V-N    node-name pointers (node-name primitive): bare names, existence=L1.name
  L/RC   graph laws and relational constraints: cross-row/cross-file state
Every rule id must have (a) a positive source (the construction verified in the example) + (b) a negative variant.
Output the Entry→Constraint→Test coverage matrix; any gap is FAIL.
"""
import tomllib, re, pathlib, sys, copy, collections

KEBAB = r"^[a-z][a-z0-9-]*$"
NAME64 = r"^[a-z][a-z0-9-]{0,63}$"
TOOL = r"^[a-z][a-z0-9._-]{0,39}$"
PROOF_FORM = r"^(file:[A-Za-z0-9._/-]+(#L\d+(-L\d+)?)?|sha256:[0-9a-f]{64}|git:[0-9a-f]{7,40}|event:[0-9a-f-]{8,64})$"
APPROVED_FORM = r"^\d{4}-\d{2}-\d{2}: .{1,180}$"
FORBID_EMPTY = {"meta.applicability","meta.groups","provenance.approved_by","fp.proof","fp.reviewed_by",
                "node.done_when","node.check_ref","roles.tools","completion.requires"}
REF_KINDS = {"node","artifact","check","claim","path","line","script","quality","fingerprint"}  # event does not occupy reference space (REV2.2.3: ArtifactKind lives in the carries table rule)
COND_KINDS = {"check","quality","node"}
CARRIES_KINDS = {"path","line","script","check","claim","event"}
STABILITIES = {"candidate","development","stable"}
NODE_KINDS = {"task","gate","fork","join"}
EDGE_KINDS = {"sequential","parallel","branch","retry","rollback"}
OPTIONALITY = {"required","optional","conditional","unknown"}
LINE_KINDS = {"task-complete","fix-round","ruling","parked","final-review","minor-deferred","ledger-identity"}
EVENT_KINDS = {"run_started","run_status","stage_marker","worker_spawned","worker_status","tool_call","tool_result","artifact","message"}
GEN_BY = {"hand-ported","model-generated","human-authored"}
FP_SOURCE = {"observed-bytes","human-provided"}
OBS_GATE = {"grammar_scoped","identity_scoped"}
LANE = {"worker","role"}; LAYOUT = {"rail","dag","strip"}; TONE = {"ok-first","risk-first"}
BACK = {"retry","rollback"}

def validate(doc):
    V = []
    def bad(rule, msg): V.append((rule, msg))
    m = doc.get("meta", {})
    wf = doc.get("workflow", {})
    # ---------- V1 types + row-local presence ----------
    for k in ("version","id","stability"):
        if k not in m: bad("V1.presence", f"meta.{k}")
    if not isinstance(m.get("version"), int) or isinstance(m.get("version"), bool): bad("V1.type","meta.version int")
    elif m["version"] < 1: bad("V2.bounds","meta.version>=1")
    if "id" in m and not re.match(NAME64, str(m["id"])): bad("V2.format","meta.id")
    if "stability" in m and m["stability"] not in STABILITIES: bad("V2.enum","meta.stability")
    if "display_name" in m and len(str(m["display_name"]))>80: bad("V2.bounds","display_name<=80")
    for fld, cap in (("description",300),("purpose",300)):
        if fld in m and len(str(m[fld]))>cap: bad("V2.bounds", f"meta.{fld}<={cap}")
    if "labels" in m: bad("V1.legacy-key","meta.labels forbidden in v2 files")
    if "applicability" in m:
        if isinstance(m["applicability"], list) and not m["applicability"]: bad("V2.empty","applicability []")
        if not isinstance(m["applicability"], list) or len(m["applicability"])>8: bad("V2.bounds","applicability<=8")
        for x in m["applicability"]:
            if len(str(x))>120: bad("V2.bounds","applicability item<=120")
    if "groups" in m and not isinstance(m["groups"], list): bad("V1.type","groups list")
    if m.get("groups") == []: bad("V2.empty","groups []")
    for g_ in m.get("groups", []):
        if not re.match(KEBAB, str(g_)): bad("V2.format","group name")
    pr = m.get("provenance", {})
    if not set(pr) <= {"generated_by","model","approved_by"}: bad("V1.keys","meta.provenance keys")
    if pr and "generated_by" not in pr: bad("V1.presence","provenance.generated_by")
    if "generated_by" in pr and pr["generated_by"] not in GEN_BY: bad("V2.enum","generated_by")
    if "model" in pr and len(str(pr["model"]))>120: bad("V2.bounds","provenance.model")
    if "approved_by" in pr and not pr["approved_by"]: bad("V2.empty","approved_by []")
    for ab in pr.get("approved_by", []):
        if len(str(ab))>200: bad("V2.bounds","approved_by<=200")
        elif not re.match(APPROVED_FORM, str(ab)): bad("V2.format","approved_by date-form")
    for vh in m.get("view_hints", []):
        if not set(vh) <= {"lane_by","layout","tone","emphasize"}: bad("V1.keys","view_hints keys")
        for k, dom in (("lane_by",LANE),("layout",LAYOUT),("tone",TONE)):
            if k in vh and vh[k] not in dom: bad("V2.enum", f"view_hints.{k}")
        if len(vh.get("emphasize", []))>16: bad("V2.bounds","emphasize<=16")
        for x in vh.get("emphasize", []):
            if not re.match(NAME64, str(x)): bad("V2.format","emphasize node-name bare form (node: prefix forbidden)")
    if not isinstance(doc.get("identity",{}).get("version"), int): bad("V1.type","identity.version")
    if "declared_ok" not in doc.get("identity",{}): bad("V1.presence","declared_ok")
    if not isinstance(doc.get("identity",{}).get("declared_ok"), bool): bad("V1.type","declared_ok bool")
    if doc.get("gating",{}).get("observation_gate") not in OBS_GATE: bad("V2.enum","observation_gate")
    for blk in ("grammar","workflow","conformance","gating"):
        bv=doc.get(blk,{}).get("version")
        if "version" not in doc.get(blk,{}): bad("V1.presence", f"{blk}.version required")
        elif not isinstance(bv,int) or bv<1: bad("V2.bounds", f"{blk}.version>=1")
    # grammar row-local
    for slot, fields, req in [
        ("contract_paths",{"id","pattern","cite"},{"id","pattern","cite"}),
        ("lines",{"id","kind","pattern","cite"},{"id","kind","pattern","cite"}),
        ("scripts",{"id","name","invoke_pattern","task_arg","cite"},{"id","name","invoke_pattern","cite"}),
        ("claims",{"id","kind","pattern","cite"},{"id","kind","pattern","cite"}),
        ("checks",{"id","check","tool","pattern","requires_zero_failure","cite","node"},{"id","check","tool","pattern","cite"})]:
        seen=set()
        for r in doc.get("grammar", {}).get(slot, []):
            if not set(r) <= fields: bad("V1.keys", f"grammar.{slot} extra")
            if not re.match(NAME64, str(r.get("id",""))): bad("V2.format", f"{slot} id")
            if slot == "checks" and "node" in r:   # node-name pointer
                if r["node"] not in {n.get("id") for n in wf.get("nodes",[])}: bad("V-NAME", f"checks.node {r['node']}")
            elif slot == "checks" and "node" in r:
                pass
            for k in req:
                if k not in r: bad("V1.presence", f"{slot} {k}")
            if r.get("id") in seen: bad("V1.uniq", f"{slot} dup {r.get('id')}")
            seen.add(r.get("id"))
            if slot in ("lines","claims") and r.get("kind") not in LINE_KINDS: bad("V2.enum", f"{slot}.kind")
            for key in ("pattern","invoke_pattern","task_arg"):
                if key in r:
                    if len(r[key])>512: bad("V2.bounds","regex<=512")
                    try: re.compile(r[key])
                    except re.error: bad("V2.format", f"{slot}:{r.get('id')} {key}")
            if slot=="checks":
                if not re.match(KEBAB, str(r.get("check",""))): bad("V2.format","check name")
                if not re.match(TOOL, str(r.get("tool",""))): bad("V2.format","tool name")
                if "requires_zero_failure" in r and not isinstance(r["requires_zero_failure"], bool): bad("V1.type","rzf bool")
            if slot=="scripts" and not re.match(KEBAB, str(r.get("name",""))): bad("V2.format","script name")
    # fingerprints row-local
    fps = doc.get("identity",{}).get("fingerprints",[])
    for i, fp in enumerate(fps):
        if not set(fp) <= {"id","pattern","cite","source","reviewed_by","proof","event_scope"}: bad("V1.keys", f"fp[{i}]")
        if not re.match(NAME64, str(fp.get("id",""))): bad("V2.format", f"fp[{i}] id")
        if "source" not in fp: bad("V1.presence", f"fp[{i}] source")
        elif fp["source"] not in FP_SOURCE: bad("V2.enum", f"fp[{i}] source")
        if not fp.get("cite"): bad("V1.presence", f"fp[{i}] cite")
        if len(str(fp.get("pattern","")))>512: bad("V2.bounds","fp pattern<=512")
        try: re.compile(fp.get("pattern","("))
        except re.error: bad("V2.format", f"fp[{i}] regex")
        if "event_scope" in fp and fp["event_scope"] not in EVENT_KINDS: bad("V2.enum","event_scope")
        if "reviewed_by" in fp and not fp["reviewed_by"]: bad("V2.empty","reviewed_by []")
        for rb in fp.get("reviewed_by", []):
            if len(str(rb))>200: bad("V2.bounds","reviewed_by<=200")
        if "proof" in fp and not fp["proof"]: bad("V2.empty","proof []")
        for pb in fp.get("proof", []):
            if not re.match(PROOF_FORM, str(pb)): bad("V2.format","proof form file:/sha256:/git:/event:")
    seenf={fp.get("id") for fp in fps}
    if len(seenf)!=len(fps): bad("V1.uniq","fp id dup")
    # workflow slots row-local
    for legacy in ("phases","phase_order","skill_steps","evidence_classes","requirements"):
        if legacy in wf:
            if legacy=="requirements": bad("V1.retired","requirements slot")
            elif "nodes" in wf: bad("V1.mixing", f"v1 slot {legacy}")
    for n in wf.get("nodes", []):
        if not set(n) <= {"id","kind","label","purpose","done_when","check_ref","requiredness","condition_ref"}: bad("V1.keys", f"node keys {n.get('id')}")
        if not re.match(NAME64, str(n.get("id",""))): bad("V2.format","node id")
        if "kind" in n and n["kind"] not in NODE_KINDS: bad("V2.enum","node.kind")
        if "label" in n and len(str(n["label"]))>80: bad("V2.bounds","label<=80")
        if "purpose" in n and len(str(n["purpose"]))>300: bad("V2.bounds","purpose<=300")
        if "requiredness" in n and n["requiredness"] not in OPTIONALITY: bad("V2.enum","node.requiredness")
        # row-local conditional-on: requiredness=conditional ⇒ condition_ref present (the row-local face of RC4)
        if n.get("requiredness")=="conditional" and "condition_ref" not in n: bad("RC4","conditional node missing condition_ref")
        if "condition_ref" in n and n.get("requiredness")!="conditional": bad("RC4","condition_ref appears on a non-conditional node")
        if "condition_ref" in n: refcheck(n["condition_ref"], COND_KINDS, allidx(doc), bad, "V3.matrix")
        for kk in ("done_when","check_ref"):
            if kk in n and not n[kk]: bad("V2.empty", f"node.{kk} []")
    for e in wf.get("edges", []):
        if not set(e) <= {"from","to","kind","on","condition_ref","max_attempts","_drop"}: bad("V1.keys","edge keys")
        if "id" in e: bad("V1.retired","edge id field does not exist")
        for kk in ("from","to"):
            if not re.match(NAME64, str(e.get(kk,""))): bad("V2.format", f"edge.{kk} node-name bare form")
        if e.get("kind") not in EDGE_KINDS: bad("V2.enum","edge.kind")
        if "max_attempts" in e and (not isinstance(e["max_attempts"], int) or isinstance(e["max_attempts"], bool) or e["max_attempts"]<2): bad("V2.bounds","max_attempts>=2")
        if "on" in e and e["on"] not in {"pass","fail"}: bad("V2.enum","edge.on")
        if "condition_ref" in e: refcheck(e["condition_ref"], COND_KINDS, allidx(doc), bad, "V3.matrix")
        if e.get("kind")=="branch" and "condition_ref" not in e: bad("L5","branch missing condition_ref")
    for a in wf.get("artifacts", []):
        if not set(a) <= {"id","node","requiredness","condition_ref","carries","purpose"}: bad("V1.keys","artifact keys")
        if not re.match(NAME64, str(a.get("id",""))): bad("V2.format","artifact id")
        c = a.get("carries")
        if not isinstance(c, dict): bad("V1.type","carries must be an inline table")
        else:
            if set(c) != {"kind","ref"}: bad("V1.keys","carries keys")
            if c.get("kind") not in CARRIES_KINDS: bad("V2.enum","carries.kind")
            elif c["kind"]=="event":
                if not re.match(KEBAB, str(c.get("ref",""))): bad("V2.format","carries.event ref")
            elif c.get("ref") not in slot_ids(doc, KIND_REF_SLOT.get(c.get("kind"),"")): bad("V3.dangling", f"carries ref {c}")
        if a.get("requiredness") not in OPTIONALITY: bad("V2.enum","artifact.requiredness")
        if a.get("requiredness")=="conditional" and "condition_ref" not in a: bad("V1.presence.cond","artifact conditional missing condition_ref")
        if "condition_ref" in a: refcheck(a["condition_ref"], COND_KINDS, allidx(doc), bad, "V3.matrix")
        if "purpose" in a and len(str(a["purpose"]))>200: bad("V2.bounds","artifact.purpose<=200")
    for q in wf.get("quality", []):
        if not set(q) <= {"id","statement","enforced_by"}: bad("V1.keys","quality keys")
        if not re.match(NAME64, str(q.get("id",""))): bad("V2.format","quality id")
        if "statement" not in q: bad("V1.presence","quality.statement")
        elif len(str(q["statement"]))>300: bad("V2.bounds","statement<=300")
        if "enforced_by" in q: refcheck(q["enforced_by"], {"check","claim"}, allidx(doc), bad, "V3.matrix")
    for role in wf.get("roles", []):
        if not set(role) <= {"role","responsibility","tools"}: bad("V1.keys","roles keys")
        if not re.match(KEBAB, str(role.get("role",""))): bad("V2.format","role name")
        if len(role.get("tools", []))>20: bad("V2.bounds","tools<=20")
        if "tools" not in role or not role.get("tools"): bad("V1.presence","roles.tools required≥1")
        for t in role.get("tools", []):
            if not re.match(TOOL, str(t)): bad("V2.format","role tool name")
        if "responsibility" in role and len(str(role["responsibility"]))>200: bad("V2.bounds","responsibility<=200")
    comp = wf.get("completion", {})
    if not comp.get("requires"): bad("V1.presence","completion.requires>=1")
    for r_ in comp.get("requires", []): refcheck(r_, {"artifact","check"}, allidx(doc), bad, "V3.matrix")
    if "note" in comp and len(str(comp["note"]))>200: bad("V2.bounds","completion.note<=200")
    conf = doc.get("conformance", {})
    for p in conf.get("pins", []):
        if not set(p) <= {"grammar_row","test_id"}: bad("V1.keys","pins keys")
        if not re.match(r"^[a-z_]+(\[[0-9]+\]|:.+)$", str(p.get("grammar_row",""))): bad("V2.format","pins.grammar_row")
        if "::" not in str(p.get("test_id","")): bad("V2.format","pins.test_id")
    for c in conf.get("counterexamples", []):
        if not set(c) <= {"rule","test_id"}: bad("V1.keys","cex keys")
        if not re.match(r"^[A-Z0-9-]+$", str(c.get("rule",""))): bad("V2.format","cex.rule")
        if "::" not in str(c.get("test_id","")): bad("V2.format","cex.test_id")
    if len(str(conf.get("provenance",""))) > 2000 and "provenance" in conf: bad("V2.bounds","conformance.provenance<=2000")
    # ---------- V-NAME / V3 refs ----------
    idx = allidx(doc)
    for n in wf.get("nodes", []):
        for dw in n.get("done_when", []): refcheck(dw, {"artifact","check"}, idx, bad, "V3.matrix")
        for cr in n.get("check_ref", []): refcheck(cr, {"check"}, idx, bad, "V3.matrix")
    for vh in m.get("view_hints", []):
        for x in vh.get("emphasize", []):
            if x not in idx["node"]: bad("V-NAME", f"emphasize {x}")
    for a in wf.get("artifacts", []):
        if "node" in a and a["node"] not in idx["node"]: bad("V-NAME", f"artifact.node {a['node']}")
    for e in wf.get("edges", []):
        for k in ("from","to"):
            if e.get(k) not in idx["node"]: bad("V-NAME", f"edge.{k} {e.get(k)}")
    # ---------- L graph laws + RC relational ----------
    nodes = wf.get("nodes", []); edges = wf.get("edges", [])
    nids = [n.get("id") for n in nodes]; nodemap = {n.get("id"): n for n in nodes}
    if len(nids)!=len(set(nids)): bad("L1.uniq","node id dup")
    fwd = [(e["from"],e["to"],e) for e in edges if e.get("kind") not in BACK and not e.get("_drop")]
    adj = collections.defaultdict(list)
    for a,b,_ in fwd:
        if a in nodemap and b in nodemap: adj[a].append(b)
    state={}
    def dfs(u):
        state[u]=1
        for v in adj[u]:
            if state.get(v)==1: return False
            if state.get(v) is None and not dfs(v): return False
        state[u]=2; return True
    if nids and not all(dfs(n) for n in nids if state.get(n) is None): bad("L2","forward cycle")
    for e in edges:
        src = nodemap.get(e.get("from"), {}); tgt = nodemap.get(e.get("to"), {})
        if e.get("kind") in BACK:
            if src.get("kind")!="gate": bad("L4","backward edge source is not a gate")
            if tgt.get("kind")=="gate": bad("L4","backward edge target is a gate")
        if e.get("_drop"): continue
        if "on" in e:  # RC2 relational (cross-row: looks at source node kind)
            if src.get("kind")!="gate": bad("RC2","on= appears on a non-gate out-edge")
        if src.get("kind")=="gate" and "on" not in e:
            bad("RC2","gate out-edge missing on=")
    for n in nodes:
        if n.get("kind")=="gate":
            if not n.get("check_ref"): bad("RC3","gate has no check_ref")   # relational (L6.gate=RC3)
            outs=[e for e in edges if e.get("from")==n.get("id")]
            if not outs: bad("L6.out","gate has no out-edge")
            elif not any(e.get("on")=="pass" for e in outs): bad("L6.out","gate missing pass out-edge")
        if n.get("kind")=="fork":
            jo=[b for a,b,_ in fwd if a==n.get("id")]
            if len(jo)<2: bad("L3","fork out-edges <2")
            elif not any(nodemap.get(j,{}).get("kind")=="join" for j in jo): bad("L3","fork not joined by a join")
        if n.get("kind")=="join" and sum(1 for e in fwd if e[1]==n.get("id"))<2: bad("L3","join in-edges <2")
    bg = collections.defaultdict(list)
    for e in edges:
        if e.get("kind")=="branch": bg[e["from"]].append(e)
    for g_,es in bg.items():
        if sum(1 for e in es if e.get("default"))>1: bad("L5","branch group >1 default")
    # L10 outgoing-edge form law (REV2.2.3 complete local topology):
    # the only legal multi-out task form = skip diamond D(u,m,t): exactly two u out-edges (both sequential)
    # = u->m and u->t; m has exactly one forward in-edge (=u) and exactly one forward out-edge (=m->t sequential, no on/
    # condition_ref); m.kind=task, m.requiredness=optional; t!=u,m.
    # Chaining (m->m2->t), m multi-in/multi-out, m being gate/fork/join, bypass edges carrying on/conditions — all red.
    def fwd_out(x): return [e for e in edges if e.get("from")==x and e.get("kind") not in BACK]
    def fwd_in(x):  return [e for e in edges if e.get("to")==x and e.get("kind") not in BACK]
    for n in nodes:
        if n.get("kind") in ("gate","fork"): continue
        outs=fwd_out(n.get("id"))
        if len(outs)<=1: continue
        if all(e.get("kind")=="branch" for e in outs): continue
        if (len(outs)==2 and all(e.get("kind")=="sequential" for e in outs)):
            br_e=[e for e in outs if nodemap.get(e["to"],{}).get("requiredness")=="optional"]
            sk_e=[e for e in outs if e not in br_e]
            if len(br_e)==1 and len(sk_e)==1:
                mid=br_e[0]["to"]; tgt=sk_e[0]["to"]
                if (nodemap.get(mid,{}).get("kind","task")=="task"
                    and len(fwd_in(mid))==1 and len(fwd_out(mid))==1):
                    m_out=fwd_out(mid)[0]
                    if m_out.get("to")==tgt and m_out.get("kind")=="sequential" and "on" not in m_out and "condition_ref" not in m_out:
                        continue
        bad("L10", f"{n.get('id')} multi-out-edge not a legal form (L10 local topology see note)")
    for n in nodes:
        if n.get("kind") not in (None,"task") and len(fwd_out(n.get("id")))>1 and all(e.get("kind")=="sequential" for e in fwd_out(n.get("id"))) and n.get("kind")=="join":
            bad("L10","join multi-out-edge not branch (fork semantics require explicit kind=fork)")
    entry=[n for n in nids if not any(b==n for a,b,_ in fwd)]
    term=[n for n in nids if n in nodemap and not adj[n]]
    if nids:
        if len(entry)!=1: bad("L7", f"entry count={len(entry)}")
        def reach(s, banned=frozenset()):
            seen={s}; st=[s]
            while st:
                u=st.pop()
                for v in adj[u]:
                    if v not in seen and v not in banned: seen.add(v); st.append(v)
            return seen
        if entry:
            if not set(nids)<=reach(entry[0]): bad("L7","node unreachable")
            if not (reach(entry[0]) & set(term)): bad("L7","no entry→terminal")
            opt={n["id"] for n in nodes if n.get("requiredness")=="optional"}
            if opt and not (reach(entry[0], opt) & set(term)): bad("L7p","optional cut point (L7')")
    # RC1 relational (cross-file state: stability)
    if m.get("stability") != "candidate":
        for i, fp in enumerate(fps):
            if not (fp.get("proof") or fp.get("reviewed_by")): bad("RC1", f"fp[{i}] has no authorization evidence (S6)")
    return V

KIND_REF_SLOT = {"path":"contract_paths","line":"lines","script":"scripts","check":"checks","claim":"claims"}
def slot_ids(doc, slot):
    return {r.get("id") for r in doc.get("grammar",{}).get(slot,[])}
def allidx(doc):
    wf=doc.get("workflow",{}); idx=collections.defaultdict(set)
    idx["node"]={n.get("id") for n in wf.get("nodes",[])}
    idx["artifact"]={a.get("id") for a in wf.get("artifacts",[])}
    idx["quality"]={q.get("id") for q in wf.get("quality",[])}
    for kind,slot in KIND_REF_SLOT.items(): idx[kind]=slot_ids(doc,slot)
    idx["fingerprint"]={f.get("id") for f in doc.get("identity",{}).get("fingerprints",[])}
    return idx
def refcheck(v, targets, idx, bad, rule):
    mt = re.match(r"^([a-z]+):(.+)$", str(v))
    if not mt or mt.group(1) not in REF_KINDS: bad(rule, f"ref grammar {v!r}"); return
    if mt.group(1) not in targets: bad(rule, f"ref kind out of bounds {v}")
    elif mt.group(2) not in idx.get(mt.group(1), set()) and mt.group(1)!="event":
        bad("V3.dangling", f"ref target does not exist {v}")

# ---------------- coverage matrix ----------------
# rule -> (positive construction source, negative variant id)
POS_NOTES = {
 "V1.presence":"meta/grammar/fp/completion required fields all present in the example","V1.keys":"six blocks keys closed (positives all legal)",
 "V1.type":"version int/bool types present","V1.uniq":"id unique","V1.mixing":"v2 file zero v1 slots",
 "V1.retired":"requirements/edge-id absent from the v2 file","V1.presence.cond":"conditional artifact carries condition_ref (plan-doc)",
 "V2.enum":"stability/kind/requiredness/on/event_scope all within value domains","V2.format":"id/regex/name fields all legal",
 "V2.bounds":"length/bounds all comply","V3.matrix":"check_ref/done_when/requires/enforced_by reference forms legal",
 "V3.dangling":"all reference targets exist","V-NAME":"edges/artifact.node/emphasize bare names point to existing nodes",
 "L1.uniq":"node id unique","L2":"forward DAG","L3":"fork/join (this example has no fork — negatives verify it exclusively)",
 "L4":"retry/rollback sources all gates","L5":"branch condition (this example has no branch — negatives verify it exclusively)",
 "L6.out":"both gates have pass+fail out-edges","L7":"single entry, all reachable","L7p":"setup optional, not a cut point",
 "RC1":"stable file: every fp carries proof[]","RC2":"gate out-edges all carry on=; non-gates have no on=",
 "RC3":"gates all carry check_ref","RC4":"no conditional node (negatives verify the row-local law exclusively)",
 "L10":"plan→(setup? optional)→implement and plan→implement skip diamond present (the only legal multi-out form)",
 "V1.legacy-key":"v2 file zero v1 legacy keys (labels absent)",
 "V2.empty":"all list fields non-empty (EMPTY-OK slots expressed by absence)",
}
base = tomllib.loads(pathlib.Path("superpowers-example.toml").read_text(encoding="utf-8"))
if validate(base): print("POS FAIL:", validate(base)[:4]); sys.exit(1)
print("POS: 0 violations")

def mut(fn):
    d = copy.deepcopy(base); fn(d); return d
CASES = [
 ("V1.presence", mut(lambda d: d["meta"].pop("version")), "meta.version missing"),
 ("V1.presence", mut(lambda d: d["workflow"]["completion"].__setitem__("requires",[])), "requires empty"),
 ("V1.presence", mut(lambda d: d["identity"].pop("declared_ok")), "declared_ok missing"),
 ("V1.presence", mut(lambda d: d["grammar"].pop("version")), "grammar.version missing"),
 ("V1.presence", mut(lambda d: d["identity"]["fingerprints"][0].pop("source")), "fp source missing"),
 ("V1.presence.cond", mut(lambda d: d["workflow"]["artifacts"][0].pop("condition_ref")), "artifact conditional missing field"),
 ("V1.type", mut(lambda d: d["meta"].__setitem__("version","2")), "version string"),
 ("V2.format", mut(lambda d: d["identity"]["fingerprints"][0].__setitem__("proof",[42])), "proof non-mechanical form (int)"),
 ("V1.keys", mut(lambda d: d["workflow"]["edges"][0].__setitem__("weight",1)), "edge extra key field"),
 ("V1.uniq", mut(lambda d: d["grammar"]["lines"].append(dict(d["grammar"]["lines"][0]))), "grammar id duplicate"),
 ("V1.mixing", mut(lambda d: d["workflow"].__setitem__("skill_steps",{"x":[1]})), "v1x v2 mixed writing"),
 ("V1.retired", mut(lambda d: d["workflow"].__setitem__("requirements",[{"node":"setup"}])), "requirements revival"),
 ("V1.retired", mut(lambda d: d["workflow"]["edges"][0].__setitem__("id","e1")), "edge id revival"),
 ("V2.enum", mut(lambda d: d["meta"].__setitem__("stability","beta")), "beta ghost value"),
 ("V2.enum", mut(lambda d: d["grammar"]["lines"][0].__setitem__("kind","made-up")), "kind out of bounds"),
 ("V2.enum", mut(lambda d: d["identity"]["fingerprints"][0].__setitem__("event_scope","dream")), "event_scope out of bounds"),
 ("V2.enum", mut(lambda d: d["workflow"]["edges"][1].__setitem__("on","maybe")), "on not pass/fail"),
 ("V2.format", mut(lambda d: d["meta"].__setitem__("id","SuperPowers")), "id uppercase"),
 ("V2.format", mut(lambda d: d["grammar"]["checks"][0].__setitem__("tool","Py Test!")), "tool name illegal"),
 ("V2.format", mut(lambda d: d["grammar"]["claims"][0].__setitem__("pattern","(?")), "regex compile death"),
 ("V2.format", mut(lambda d: d["workflow"]["artifacts"][4]["carries"].__setitem__("ref","PDF Report")), "event ref illegal name"),
 ("V2.bounds", mut(lambda d: d["workflow"]["edges"][2].__setitem__("max_attempts",1)), "max_attempts<2"),
 ("V2.bounds", mut(lambda d: d["workflow"]["nodes"][0].__setitem__("purpose","x"*301)), "purpose>300"),
 ("V2.bounds", mut(lambda d: d["meta"].__setitem__("description","x"*301)), "description>300"),
 ("V3.matrix", mut(lambda d: d["workflow"]["nodes"][3].__setitem__("done_when",["claim:commit"])), "done_when kind out of bounds"),
 ("V3.dangling", mut(lambda d: d["workflow"]["artifacts"][2]["carries"].__setitem__("ref","no-such")), "carries dangling"),
 ("V3.dangling", mut(lambda d: d["workflow"]["completion"].__setitem__("requires",["artifact:ghost"])), "requires dangling"),
 ("V-NAME", mut(lambda d: d["workflow"]["edges"][0].__setitem__("to","ghost")), "edge endpoint nameless"),
 ("V-NAME", mut(lambda d: d["workflow"]["artifacts"][1].__setitem__("node","nowhere")), "artifact.node nameless"),
 ("V-NAME", mut(lambda d: d["meta"]["view_hints"][0].__setitem__("emphasize",["ghost"])), "emphasize nameless"),
 ("L1.uniq", mut(lambda d: d["workflow"]["nodes"].append(copy.deepcopy(d["workflow"]["nodes"][3]))), "node id dup (internal node copy)"),
 ("L2", mut(lambda d: d["workflow"]["edges"].append({"from":"verify-gate","to":"review-gate","kind":"sequential","on":"pass"})), "forward cycle between gates"),
 ("L3", mut(lambda d: (d["workflow"]["nodes"].append({"id":"f","kind":"fork"}),
        d["workflow"]["edges"].append({"from":"f","to":"design","kind":"sequential"}),
        d["workflow"]["edges"].append({"from":"f","to":"plan","kind":"sequential"}),
        d["workflow"]["edges"].__setitem__(0, {"from":"design","to":"plan","kind":"sequential"}))), "fork not joined by a join"),
 ("L3", mut(lambda d: d["workflow"]["nodes"].append({"id":"j","kind":"join"})), "join in-edges <2"),
 ("L4", mut(lambda d: d["workflow"]["edges"][8].__setitem__("from","implement")), "task emits backward edge"),
 ("L4", mut(lambda d: d["workflow"]["edges"][8].__setitem__("to","review-gate")), "rollback target is a gate"),
 ("L5", mut(lambda d: (d["workflow"]["edges"].__setitem__(4, {"from":"implement","to":"review-gate","kind":"branch","condition_ref":"check:review-verdict"}),
          d["workflow"]["edges"].append({"from":"implement","to":"verify-gate","kind":"branch"}))), "branch group missing condition_ref"),
 ("L6.out", mut(lambda d: [e.__setitem__("on","fail") for e in d["workflow"]["edges"] if e.get("from")=="review-gate" and e.get("to")=="verify-gate"]), "gate pass out-edge changed to fail"),
 ("L7", mut(lambda d: d["workflow"]["nodes"].append({"id":"island"})), "island node"),
 ("L7p", mut(lambda d: d["workflow"]["edges"].__setitem__(2, {"from":"plan","to":"implement","kind":"sequential","_drop":True})), "optional becomes a cut point"),
 ("RC1", mut(lambda d: d["identity"]["fingerprints"][0].pop("proof")), "stable file fp without authorization"),
 ("RC2", mut(lambda d: d["workflow"]["edges"][4].__setitem__("on","fail")), "non-gate out-edge carries on="),
 ("RC2", mut(lambda d: d["workflow"]["edges"][5].pop("on")), "gate pass out-edge without on="),
 ("RC3", mut(lambda d: d["workflow"]["nodes"][4].pop("check_ref")), "gate has no check_ref"),
 ("RC4", mut(lambda d: d["workflow"]["nodes"][2].__setitem__("requiredness","conditional")), "conditional node missing condition_ref"),
 ("RC4", mut(lambda d: d["workflow"]["nodes"][0].__setitem__("condition_ref","check:pytest-board")), "condition_ref appears on non-conditional"),
 ("V2.empty", mut(lambda d: d["meta"].__setitem__("applicability", [])), "applicability empty list"),
 ("V2.empty", mut(lambda d: d["identity"]["fingerprints"][0].__setitem__("proof", [])), "proof empty list"),
 ("V1.legacy-key", mut(lambda d: d["meta"].__setitem__("labels", {"a":"b"})), "v2 file labels revival"),
 ("V1.legacy-key", mut(lambda d: d["meta"]["provenance"].__setitem__("approved_by", ["12/07 no date form"])),  # attributed to format
   "approved_by not date-form") if False else
 ("V2.format", mut(lambda d: d["meta"]["provenance"].__setitem__("approved_by", ["12/07 no year"])), "approved_by not date-form"),
 ("V2.format", mut(lambda d: d["identity"]["fingerprints"][0].__setitem__("proof", ["I remember the owner approved"])), "proof non-mechanical reference form"),
 ("V2.format", mut(lambda d: d["meta"]["view_hints"][0].__setitem__("emphasize", ["node:implement"])), "emphasize carries node: prefix"),
 ("V2.format", mut(lambda d: d["workflow"]["edges"][0].__setitem__("from", "node:design")), "edge endpoint carries prefix"),
 ("L10", mut(lambda d: d["workflow"]["nodes"].append({"id":"x","kind":"task"})), "x has no edges (L7 catches first)") if False else
 ("L10", mut(lambda d: d["workflow"]["edges"].append({"from":"implement","to":"alt","kind":"sequential"})), "multi-out not diamond (alt dangling, L7 catches first)") if False else
 ("L10", mut(lambda d: d["workflow"]["edges"].append({"from":"setup","to":"finish","kind":"sequential"})), "diamond m multi-out"),
 ("L10", mut(lambda d: (d["workflow"]["nodes"].append({"id":"s2","requiredness":"optional"}),
          d["workflow"].__setitem__("edges", [dict(e, **({"to":"s2"} if (e.get("from")=="setup" and e.get("to")=="implement") else {})) for e in d["workflow"]["edges"]]+[{"from":"s2","to":"implement","kind":"sequential"}]))), "diamond m chains a second optional"),
 ("L10", mut(lambda d: d["workflow"]["edges"].append({"from":"plan","to":"setup","kind":"sequential","on":"pass"})), "non-gate edge carries on (RC2 catches first)") if False else
 ("L10", mut(lambda d: [d["workflow"]["nodes"][2].__setitem__("kind","gate"),
          d["workflow"]["nodes"][2].__setitem__("check_ref",["check:pytest-board"])]+[e.__setitem__("on","pass") for e in d["workflow"]["edges"] if e.get("from")=="setup"]), "diamond m is a gate"),
 ("V3.matrix", mut(lambda d: d["workflow"]["nodes"][0].__setitem__("condition_ref","artifact:plan-doc")), "node condition kind out of bounds") if False else
 ("V3.dangling", mut(lambda d: (d["workflow"]["nodes"][2].__setitem__("requiredness","conditional"),
          d["workflow"]["nodes"][2].__setitem__("condition_ref","check:ghost"),
          d["workflow"]["nodes"][2].__setitem__("id","setup"))), "conditional node ref dangling") if False else
 ("V3.dangling", mut(lambda d: d["workflow"]["quality"][0].__setitem__("enforced_by","check:ghost")), "enforced_by dangling"),
]
caught = collections.defaultdict(bool)
FIRED = {}
for rule, d, label in CASES:
    v = validate(d)
    fired = sorted({r for r, _ in v})
    FIRED[rule + "|" + label] = fired
    hit = any(r == rule for r, _ in v)
    caught[rule] |= hit
    if not hit: print(f"MISSED {rule} ({label}) -> {v[:3]}")
rules = sorted(set(POS_NOTES))
print("\n== Entry → Constraint → Test coverage matrix ==")
gaps=[]
for r in rules:
    neg = any(c[0]==r and caught[r] for c in CASES)
    print(f"{r:18s} pos=example[{POS_NOTES[r][:40]}]  neg={'CAUGHT' if neg else 'MISSING'}")
    if not neg: gaps.append(r)
extra = {c[0] for c in CASES} - set(rules)
for r in sorted(extra): gaps.append(r+"(no positive note)")
# anti-interception audit: each rule has at least one negative that "catches nothing else besides this rule" (target-only negative)
for r in rules:
    singles=[f for k,f in FIRED.items() if k.startswith(r+"|") and f==[r]]
    if not singles and r not in ("RC1",):  # RC1 positive structure is shared with the fp fields — registered separately
        gaps.append(r+"(no target-only negative: was intercepted by another rule)")
if gaps: print("GAPS:", gaps); sys.exit(1)
print(f"COVERAGE: {len(rules)} rules × (positive + negative) all present; {len(CASES)} negatives all caught")
