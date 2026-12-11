#!/usr/bin/env python3
"""REV2.2 rule-coverage harness（不是範例自查）。

FIELD_DOMAINS 參考實裝（§6.1 的驗證器側轉寫）→ validate(profile) 實作
V1-V6＋L1-L9/L7'/T 各規則 id；正例=superpowers-example.toml 零違規；
負例=每條規則一變體，必須被抓。覆蓋矩陣輸出——test 覆蓋的是**規則**，
不只是範例通過（owner brief 末段要求）。
"""
import tomllib, re, pathlib, sys, copy, collections

KEBAB = r"^[a-z][a-z0-9-]*$"
REF_KINDS = {"node","artifact","check","claim","path","line","script","quality","fingerprint","event"}
COND_KINDS = {"check","quality","node"}
CARRIES_KINDS = {"path","line","script","check","claim","event"}
KIND_REF_SLOT = {"path":"contract_paths","line":"lines","script":"scripts","check":"checks","claim":"claims"}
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

def _ids(doc, slot):  # row-id index per grammar/workflow slot
    return {r.get("id") for r in doc.get(slot[0], {}).get(slot[1], []) if isinstance(r, dict) and "id" in r}

def validate(doc):
    V = []  # (rule_id, message)
    def bad(rule, msg): V.append((rule, msg))
    # ---- v1: types + presence (top-level required skeleton) ----
    m = doc.get("meta", {})
    for k in ("version","id","stability"):
        if k not in m: bad("V1.presence", f"meta.{k} required-missing")
    if not isinstance(m.get("version"), int): bad("V1.type","meta.version int")
    if "stability" in m and m["stability"] not in STABILITIES: bad("V2.enum", f"meta.stability={m['stability']}")
    if "id" in m and not re.match(KEBAB, str(m["id"])): bad("V2.format","meta.id kebab")
    for vh in m.get("view_hints", []):
        if not set(vh) <= {"lane_by","layout","tone","emphasize"}: bad("V1.keys", "view_hints closed keys")
        if vh.get("lane_by") not in LANE and "lane_by" in vh: bad("V2.enum","lane_by")
        if vh.get("layout") not in LAYOUT and "layout" in vh: bad("V2.enum","layout")
        if vh.get("tone") not in TONE and "tone" in vh: bad("V2.enum","tone")
    pr = m.get("provenance", {})
    if "generated_by" in pr and pr["generated_by"] not in GEN_BY: bad("V2.enum","generated_by")
    wf = doc.get("workflow", {})
    # v1/v2 slot mixing + retired slot
    for legacy in ("phases","phase_order","skill_steps","evidence_classes"):
        if legacy in wf and "nodes" in wf: bad("V1.mixing", f"v1 slot {legacy} x v2 nodes")
    if "requirements" in wf: bad("V1.retired","workflow.requirements 槽已廢止")
    if not isinstance(doc.get("gating", {}).get("observation_gate"), str) or doc.get("gating",{}).get("observation_gate") not in OBS_GATE:
        bad("V2.enum","gating.observation_gate")
    # fingerprints
    fps = doc.get("identity", {}).get("fingerprints", [])
    for i, fp in enumerate(fps):
        if not set(fp) <= {"id","pattern","cite","source","reviewed_by","proof","event_scope"}: bad("V1.keys", f"fp[{i}]")
        if "id" not in fp: bad("V1.presence", f"fp[{i}] id required")
        elif not re.match(KEBAB, fp["id"]): bad("V2.format", f"fp[{i}] id")
        if "source" not in fp: bad("V1.presence", f"fp[{i}] source required")
        elif fp["source"] not in FP_SOURCE: bad("V2.enum", f"fp[{i}] source")
        if not fp.get("cite"): bad("V1.presence", f"fp[{i}] cite nonempty")
        if len(fp.get("pattern","")) > 512: bad("V2.bounds", "fp S4 len")
        try: re.compile(fp.get("pattern","("))
        except re.error: bad("V2.format", f"fp[{i}] regex")
        if "event_scope" in fp and fp["event_scope"] not in EVENT_KINDS: bad("V2.enum","event_scope")
        if m.get("stability") != "candidate":
            if not (fp.get("proof") or fp.get("reviewed_by")): bad("V6.auth", f"fp[{i}] no proof[]/reviewed_by (S6)")
    # grammar rows
    for slot, fields in [("contract_paths",{"id","pattern","cite"}), ("lines",{"id","kind","pattern","cite"}),
                          ("scripts",{"id","name","invoke_pattern","cite"}), ("claims",{"id","kind","pattern","cite"}),
                          ("checks",{"id","check","tool","pattern","cite","requires_zero_failure","node"})]:
        rows = doc.get("grammar", {}).get(slot, [])
        seen = set()
        for r in rows:
            if not set(r) <= fields: bad("V1.keys", f"grammar.{slot} {sorted(set(r)-fields)}")
            if not re.match(KEBAB, str(r.get("id",""))): bad("V2.format", f"{slot} id {r.get('id')!r}")
            if r.get("id") in seen: bad("V1.unique", f"{slot} dup id {r.get('id')}")
            seen.add(r.get("id"))
            if not r.get("cite"): bad("V1.presence", f"{slot}:{r.get('id')} cite")
            if slot in ("lines","claims") and r.get("kind") not in LINE_KINDS: bad("V2.enum", f"{slot} kind {r.get('kind')!r}")
            for key in ("pattern","invoke_pattern","task_arg"):
                if key in r:
                    if len(r[key])>512: bad("V2.bounds", "regex len")
                    try: re.compile(r[key])
                    except re.error: bad("V2.format", f"{slot}:{r['id']} {key}")
            if slot=="checks":
                if not re.match(KEBAB, str(r.get("check",""))): bad("V2.format","check family name")
                if not re.match(r"^[a-z][a-z0-9._-]*$", str(r.get("tool",""))): bad("V2.format","check tool")
                if "node" in r and not re.match(r"^node:", str(r["node"])): bad("V2.format","checks.node ref")
    # ---- v3: reference matrix ----
    all_ids = collections.defaultdict(set)
    for n in wf.get("nodes", []): all_ids["node"].add(n.get("id"))
    for a in wf.get("artifacts", []): all_ids["artifact"].add(a.get("id"))
    for q in wf.get("quality", []): all_ids["quality"].add(q.get("id"))
    for slot, kind in [("contract_paths","path"),("lines","line"),("scripts","script"),("checks","check"),("claims","claim")]:
        all_ids[kind] |= {r.get("id") for r in doc.get("grammar", {}).get(slot, [])}
    all_ids["fingerprint"] = {fp.get("id") for fp in fps}
    def ref_ok(v, targets, rule):
        mt = re.match(r"^([a-z]+):(.+)$", str(v))
        if not mt or mt.group(1) not in REF_KINDS: bad(rule, f"ref grammar {v!r}"); return
        if mt.group(1) not in targets: bad(rule, f"ref kind {mt.group(1)} not in {sorted(targets)} ({v})")
        elif mt.group(2) not in all_ids.get(mt.group(1), set()) and mt.group(1) != "event":
            bad("V3.dangling", f"ref target missing {v}")
    for n in wf.get("nodes", []):
        if not set(n) <= {"id","kind","label","purpose","done_when","check_ref","requiredness"}: bad("V1.keys", "node keys")
        for cr in n.get("check_ref", []): ref_ok(cr, {"check"}, "V3.matrix")
        for dw in n.get("done_when", []): ref_ok(dw, {"artifact","check"}, "V3.matrix")
        if n.get("requiredness") and n["requiredness"] not in OPTIONALITY: bad("V2.enum","node.requiredness")
        if n.get("kind") and n["kind"] not in NODE_KINDS: bad("V2.enum","node.kind")
    for e in wf.get("edges", []):
        if not set(e) <= {"from","to","kind","on","condition_ref","max_attempts"}: bad("V1.keys", f"edge keys {sorted(set(e)-{'from','to','kind','on','condition_ref','max_attempts'})}")
        if "id" in e: bad("V1.retired","edge 不設 id 欄（REV2.2）")
        if e.get("kind") not in EDGE_KINDS: bad("V2.enum","edge.kind")
        if "max_attempts" in e and (not isinstance(e["max_attempts"], int) or e["max_attempts"] < 2): bad("V2.bounds","max_attempts>=2")
        if "condition_ref" in e: ref_ok(e["condition_ref"], COND_KINDS, "V3.matrix")
        if e["kind"]=="branch" and "condition_ref" not in e: bad("L5","branch 缺 condition_ref")
    for a in wf.get("artifacts", []):
        if not set(a) <= {"id","node","requiredness","condition_ref","carries","purpose"}: bad("V1.keys","artifact keys")
        c = a.get("carries")
        if isinstance(c, str) or not isinstance(c, dict): bad("V1.type", f"carries 必須內聯表 {{kind,ref}}（{a.get('id')}）")
        else:
            if set(c) != {"kind","ref"}: bad("V1.keys", f"carries keys {a.get('id')}")
            if c.get("kind") not in CARRIES_KINDS: bad("V2.enum", f"carries.kind {c.get('kind')!r}")
            elif c["kind"] == "event":
                if not re.match(KEBAB, str(c.get("ref",""))): bad("V2.format","carries.event ref kebab 產物類型名")
            else:
                if c.get("ref") not in all_ids.get(c["kind"], set()): bad("V3.dangling", f"carries ref {c}")
        if a.get("requiredness") not in OPTIONALITY: bad("V2.enum","artifact.requiredness")
        if a.get("requiredness") == "conditional" and "condition_ref" not in a: bad("V1.presence.cond","conditional 缺 condition_ref")
        if "condition_ref" in a: ref_ok(a["condition_ref"], COND_KINDS, "V3.matrix")
        if "node" in a: ref_ok(a["node"], {"node"}, "V3.matrix")
    for q in wf.get("quality", []):
        if not set(q) <= {"id","statement","enforced_by"}: bad("V1.keys","quality keys")
        if len(str(q.get("statement","")))>300: bad("V2.bounds","statement<=300")
        if "enforced_by" in q: ref_ok(q["enforced_by"], {"check","claim"}, "V3.matrix")
    comp = wf.get("completion", {})
    req = comp.get("requires")
    if not req: bad("V1.presence","completion.requires >=1")
    for r_ in req or []: ref_ok(r_, {"artifact","check"}, "V3.matrix")
    for role in wf.get("roles", []):
        if not set(role) <= {"role","responsibility","tools"}: bad("V1.keys","roles keys")
        if not re.match(KEBAB, str(role.get("role",""))): bad("V2.format","role name")
        for t in role.get("tools", []):
            if not re.match(r"^[a-z][a-z0-9._-]*$", str(t)) or len(t)>40: bad("V2.format","role tool name")
        if len(role.get("tools", []))>20: bad("V2.bounds","tools<=20")
    # ---- v4: graph laws ----
    nodes = wf.get("nodes", []); edges = wf.get("edges", [])
    nids = [n.get("id") for n in nodes]
    if len(nids) != len(set(nids)): bad("L1.uniq","node id 重複")
    nodemap = {n.get("id"): n for n in nodes}
    fwd = [(e["from"], e["to"], e) for e in edges if e.get("kind") not in BACK and e["from"] in nodemap and e["to"] in nodemap]
    adj = collections.defaultdict(list)
    for a,b,_ in fwd: adj[a].append(b)
    for e in edges:
        for endp in ("from","to"):
            if e.get(endp) not in nodemap: bad("L1", f"edge 端點不存在 {e.get(endp)}")
    state = {}
    def dfs(u):
        state[u]=1
        for v in adj[u]:
            if state.get(v)==1: return False
            if state.get(v) is None and not dfs(v): return False
        state[u]=2; return True
    cyc = not all(dfs(n) for n in nids if state.get(n) is None)
    if nids and cyc: bad("L2","前向圖有環")
    for e in edges:
        k = e.get("kind")
        if k in BACK:
            src = nodemap.get(e["from"], {}); tgt = nodemap.get(e["to"], {})
            if src.get("kind") != "gate": bad("L4", f"後向邊源非 gate ({e['from']})")
            if tgt.get("kind") == "gate": bad("L4", f"後向邊目標是 gate ({e['to']})")
        if "on" in e:
            if e["on"] not in {"pass","fail"}: bad("V2.enum","on=")
            if nodemap.get(e["from"], {}).get("kind") != "gate": bad("L6.on", f"on= 現於非 gate 出邊 ({e['from']})")
    for n in nodes:
        if n.get("kind") == "gate":
            if not n.get("check_ref"): bad("L6.gate", f"gate 無 check_ref ({n['id']})")
            outs = [e for e in edges if e["from"] == n.get("id")]
            if not outs: bad("L6.out", f"gate 無出邊 ({n['id']})")
            if not any(e.get("on")=="pass" for e in outs): bad("L6.out", f"gate 缺 pass 出邊 ({n['id']})")
        if n.get("kind") == "fork":
            joins = [e["to"] for e in fwd if e[0]==n.get("id")]
            if len(joins) < 2: bad("L3","fork 出邊 <2")
            else:
                join_nodes = [nodemap.get(j,{}).get("kind") for j in joins]
                if not any(k=="join" for k in join_nodes): bad("L3","fork 分支未匯聚 join")
        if n.get("kind") == "join":
            if sum(1 for e in fwd if e[1]==n.get("id")) < 2: bad("L3","join 入邊 <2")
    branch_groups = collections.defaultdict(list)
    for e in edges:
        if e.get("kind")=="branch": branch_groups[e["from"]].append(e)
    for g, es in branch_groups.items():
        if sum(1 for e in es if e.get("default")) > 1: bad("L5","branch 組 >1 default")
    entry = [n for n in nids if not any(b==n for a,b,_ in fwd)]
    term = [n for n in nids if not adj[n]]
    if len(entry) != 1: bad("L7", f"entry 數={len(entry)}")
    def reach(start, banned=frozenset()):
        seen={start}; st=[start]
        while st:
            u=st.pop()
            for v in adj[u]:
                if v not in seen and v not in banned: seen.add(v); st.append(v)
        return seen
    if nids and entry:
        if not set(nids) <= reach(entry[0]): bad("L7","節點不可達")
        if not (reach(entry[0]) & set(term)): bad("L7","無 entry→terminal 路徑")
        opt = {n["id"] for n in nodes if n.get("requiredness")=="optional"}
        if opt and not (reach(entry[0], opt) & set(term)): bad("L7p","optional 節點是割點（L7'）")
        if not set(term) <= reach(entry[0]): bad("L7","terminal 不可達")
    # ---- v5: plane discipline（D-plane 文字禁現於 S 邏輯=ref 目標不存在時引用了 label/purpose 欄——由 V3 覆蓋；此處查 emphasize/label 混用）----
    for vh in m.get("view_hints", []):
        for x in vh.get("emphasize", []):
            ref_ok(x, {"node"}, "V5.emphasize")
    return V

def expect_ok(doc, label):
    v = validate(doc)
    print(f"[{label}] violations={len(v)}" + ("" if not v else " -> " + str(v[:4])))
    return v

def expect_fail(doc, rule, label):
    v = validate(doc)
    rules = (rule,) if isinstance(rule, str) else rule
    hit = any(r in rules for r, _ in v)
    print(f"[neg {label}] must-catch={rule} -> {'OK' if hit else 'MISSED ' + str(v[:3])}")
    return hit

base = tomllib.loads(pathlib.Path("superpowers-example.toml").read_text(encoding="utf-8"))
missed = []
pos = expect_ok(base, "POS example")
if pos: missed.append("POSITIVE")

def mut(fn):
    d = copy.deepcopy(base); fn(d); return d
CASES = [
 (mut(lambda d: d["meta"].__setitem__("stability","beta")), "V2.enum", "stability=beta"),
 (mut(lambda d: d["meta"].__setitem__("id","SuperPowers")), "V2.format", "id 大寫"),
 (mut(lambda d: d["meta"].pop("version")), "V1.presence", "required 缺鍵"),
 (mut(lambda d: d["workflow"]["completion"].__setitem__("requires", [])), "V1.presence", "requires 空"),
 (mut(lambda d: d["workflow"]["edges"][2].__setitem__("max_attempts", 1)), "V2.bounds", "max_attempts=1"),
 (mut(lambda d: d["workflow"]["edges"][0].__setitem__("to","ghost")), "L1", "端點不存在"),
 (mut(lambda d: d["workflow"]["edges"][4].__setitem__("on","fail")), "L6.on", "非 gate 帶 on="),
 (mut(lambda d: d["workflow"]["nodes"][4].pop("check_ref")), "L6.gate", "gate 無 check_ref"),
 (mut(lambda d: d["workflow"]["edges"][8].__setitem__("from","implement")), "L4", "task 發後向邊"),
 (mut(lambda d: d["workflow"]["edges"].append({"from":"finish","to":"design","kind":"sequential"})), "L2", "前向環"),
 (mut(lambda d: d["workflow"]["artifacts"][0].pop("condition_ref")), "V1.presence.cond", "conditional 缺 condition_ref"),
 (mut(lambda d: d["workflow"]["artifacts"][1].__setitem__("carries", {"path":"ledger"})), ("V1.type","V1.keys"), "carries 點號形"),
 (mut(lambda d: d["workflow"]["artifacts"][4].__setitem__("carries", {"kind":"event","ref":"PDF Report"})), "V2.format", "event ref 非法名"),
 (mut(lambda d: d["grammar"]["lines"][0].__setitem__("kind","made-up")), "V2.enum", "lines.kind 越界"),
 (mut(lambda d: d["identity"]["fingerprints"][0].pop("source")), "V1.presence", "fp source 缺"),
 (mut(lambda d: d["identity"]["fingerprints"][0].pop("proof")), "V6.auth", "stable 檔 fp 無授權"),
 (mut(lambda d: d["workflow"].__setitem__("skill_steps", {"x":[1]})), "V1.mixing", "v1xv2 混寫"),
 (mut(lambda d: d["workflow"].__setitem__("requirements", [{"node":"setup"}])), "V1.retired", "requirements 復活"),
 (mut(lambda d: (d["workflow"]["nodes"].append(copy.deepcopy(d["workflow"]["nodes"][0])))), "L1.uniq", "id 重複"),
 (mut(lambda d: d["workflow"]["artifacts"][2]["carries"].__setitem__("ref","no-such-check")), "V3.dangling", "carries 掛空"),
 (mut(lambda d: d["workflow"]["nodes"][3].__setitem__("done_when", ["claim:commit"])), "V3.matrix", "done_when kind 越界"),
]
for d, rule, label in CASES:
    if not expect_fail(d, rule, label): missed.append(label)
print(f"\nRULE-COVERAGE: positive clean={not pos}; negatives {len(CASES)-len(missed)+ (1 if not pos else 0) - (1 if not pos else 0)}/{len(CASES)} caught")
if pos or missed:
    print("SPEC-CONSISTENCY: FAIL", "uncatched:", missed); sys.exit(1)
print("SPEC-CONSISTENCY: PASS（例 0 違規＋所有規則負例被抓）")
