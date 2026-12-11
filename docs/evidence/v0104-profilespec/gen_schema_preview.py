#!/usr/bin/env python3
"""Design-time FIELD_DOMAINS→JSON Schema projector (REV2.2.2 evidence asset).

K2 的 gen_profile_schema.py 原型：讀 FIELD_DOMAINS 條目（此檔內嵌 §6.1
roster 的驗證器轉寫，與 validate_example.py 同源欄位），機械投影出
draft 2020-12。規則：
 - row-local presence: required→required[]; conditional-on→allOf/if-then
 - value_domain: enum→enum; format→pattern; bounds→min/max/maxLength;
   list→items+maxItems; table→properties+additionalProperties:false
 - node-name: pattern NAME64（裸形）——存在性**不**投影（loader V3 職責）
 - ref: pattern ^kind:(...) per targets
 - RC1–RC4、L 律：不進 schema（relational/圖律=loader 面）
輸出 profile-spec-v1-preview.json。
"""
import json, pathlib

NAME64 = "^[a-z][a-z0-9-]{0,63}$"
KEBAB = "^[a-z][a-z0-9-]*$"
TOOL = "^[a-z][a-z0-9._-]{0,39}$"
PROOF = "^(file:[A-Za-z0-9._/-]+(#L\\d+(-L\\d+)?)?|sha256:[0-9a-f]{64}|git:[0-9a-f]{7,40}|event:[0-9a-f-]{8,64})$"
APPR  = "^\\d{4}-\\d{2}-\\d{2}: .{1,180}$"
COND  = "^(check|quality|node):" + NAME64[1:]

def row(props, required=None, cond=None):
    o = {"type": "object", "properties": props,
         "required": required or [], "additionalProperties": False}
    if cond:  # cond=(trigger_field, trigger_value, obligated_field)
        # 教科書坑（REV2.2.3 實測）：if 對缺鍵物件空洞為真——trigger 欄必須
        # 同時 required，否則「沒宣告=觸發」。投影規則定稿：
        o["allOf"] = [{"if": {"properties": {cond[0]: {"const": cond[1]}},
                              "required": [cond[0]]},
                       "then": {"required": [cond[2]]}}]
    return o

FP = row({"id": {"type":"string","pattern":NAME64},
          "pattern": {"type":"string","maxLength":512},
          "cite": {"type":"string","minLength":1,"maxLength":300},
          "source": {"enum":["observed-bytes","human-provided"]},
          "reviewed_by": {"type":"array","items":{"type":"string","maxLength":200},"minItems":1},
          "proof": {"type":"array","items":{"type":"string","pattern":PROOF},"minItems":1},
          "event_scope": {"enum":["run_started","run_status","stage_marker","worker_spawned",
                                  "worker_status","tool_call","tool_result","artifact","message"]}},
         required=["id","pattern","cite","source"])  # RC1(OR 律)不投影——loader 面

NODE = row({"id":{"type":"string","pattern":NAME64},
            "kind":{"enum":["task","gate","fork","join"]},
            "label":{"type":"string","maxLength":80},
            "purpose":{"type":"string","maxLength":300},
            "done_when":{"type":"array","items":{"type":"string","pattern":"^(artifact|check):"+NAME64[1:]},"minItems":1,"maxItems":16},
            "check_ref":{"type":"array","items":{"type":"string","pattern":"^check:"+NAME64[1:]},"minItems":1,"maxItems":16},
            "requiredness":{"enum":["required","optional","conditional","unknown"]},
            "condition_ref":{"type":"string","pattern":COND}},
           required=["id"],
           cond=("requiredness", "conditional", "condition_ref"))

EDGE = row({"from":{"type":"string","pattern":NAME64},   # node-name：裸形，無 node: 前綴
            "to":{"type":"string","pattern":NAME64},
            "kind":{"enum":["sequential","parallel","branch","retry","rollback"]},
            "on":{"enum":["pass","fail"]},
            "condition_ref":{"type":"string","pattern":COND},
            "max_attempts":{"type":"integer","minimum":2}},
           required=["from","to","kind"],
           cond=("kind", "branch", "condition_ref"))

ART = row({"id":{"type":"string","pattern":NAME64},
           "node":{"type":"string","pattern":NAME64},
           "requiredness":{"enum":["required","optional","conditional","unknown"]},
           "condition_ref":{"type":"string","pattern":COND},
           "carries":{"type":"object","properties":{
               "kind":{"enum":["path","line","script","check","claim","event"]},
               "ref":{"type":"string","pattern":KEBAB}},"required":["kind","ref"],"additionalProperties":False},
           "purpose":{"type":"string","maxLength":200}},
          required=["id","requiredness","carries"],
          cond=("requiredness", "conditional", "condition_ref"))

schema = {
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "x-toml-mapping": "array-of-tables=rows; 鍵缺席=unspecified; 空清單僅 EMPTY-OK 槽（§6.1）",
  "x-loader-only": ["RC1–RC4 relational constraints", "L1–L10/T graph laws",
                    "ref 存在性（V3）", "node-name 指針解析（L1.name）"],
  "type": "object",
  "properties": {
    "meta": row({"version":{"type":"integer","minimum":1},
                 "id":{"type":"string","pattern":NAME64},
                 "stability":{"enum":["candidate","development","stable"]},
                 "display_name":{"type":"string","maxLength":80},
                 "description":{"type":"string","maxLength":300},
                 "purpose":{"type":"string","maxLength":300},
                 "applicability":{"type":"array","items":{"type":"string","maxLength":120},"minItems":1,"maxItems":8},
                 "groups":{"type":"array","items":{"type":"string","pattern":KEBAB},"minItems":1},
                 "view_hints":{"type":"array","items":row({
                     "lane_by":{"enum":["worker","role"]},
                     "layout":{"enum":["rail","dag","strip"]},
                     "tone":{"enum":["ok-first","risk-first"]},
                     "emphasize":{"type":"array","items":{"type":"string","pattern":NAME64},"maxItems":16}})},
                 "provenance": row({"generated_by":{"enum":["hand-ported","model-generated","human-authored"]},
                                    "model":{"type":"string","maxLength":120},
                                    "approved_by":{"type":"array","items":{"type":"string","pattern":APPR,"maxLength":200},"minItems":1}},
                                   required=["generated_by"])},
                required=["version","id","stability"]),
    "identity": row({"version":{"type":"integer","minimum":1},
                     "declared_ok":{"type":"boolean"},
                     "fingerprints":{"type":"array","items":FP}},
                    required=["version","declared_ok"]),
    "grammar": row({"version":{"type":"integer","minimum":1},
        "contract_paths":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "pattern":{"type":"string","maxLength":512},"cite":{"type":"string","minLength":1}},
            required=["id","pattern","cite"])},
        "lines":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "kind":{"enum":["task-complete","fix-round","ruling","parked","final-review","minor-deferred","ledger-identity"]},
            "pattern":{"type":"string","maxLength":512},"cite":{"type":"string","minLength":1}},
            required=["id","kind","pattern","cite"])},
        "scripts":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "name":{"type":"string","pattern":KEBAB},"invoke_pattern":{"type":"string","maxLength":512},
            "task_arg":{"type":"string","maxLength":512},"cite":{"type":"string","minLength":1}},
            required=["id","name","invoke_pattern","cite"])},
        "claims":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "kind":{"enum":["task-complete","fix-round","ruling","parked","final-review","minor-deferred","ledger-identity"]},
            "pattern":{"type":"string","maxLength":512},"cite":{"type":"string","minLength":1}},
            required=["id","kind","pattern","cite"])},
        "checks":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "check":{"type":"string","pattern":KEBAB},"tool":{"type":"string","pattern":TOOL},
            "pattern":{"type":"string","maxLength":512},
            "requires_zero_failure":{"type":"boolean"},"cite":{"type":"string","minLength":1},
            "node":{"type":"string","pattern":NAME64}},
            required=["id","check","tool","pattern","cite"])}},
        required=["version"]),
    "workflow": row({"version":{"type":"integer","minimum":1},
        "nodes":{"type":"array","items":NODE},
        "edges":{"type":"array","items":EDGE},
        "artifacts":{"type":"array","items":ART},
        "quality":{"type":"array","items":row({"id":{"type":"string","pattern":NAME64},
            "statement":{"type":"string","maxLength":300,"minLength":1},
            "enforced_by":{"type":"string","pattern":"^(check|claim):"+NAME64[1:]}},
            required=["id","statement"])},
        "roles":{"type":"array","items":row({"role":{"type":"string","pattern":KEBAB},
            "responsibility":{"type":"string","maxLength":200},
            "tools":{"type":"array","items":{"type":"string","pattern":TOOL},"minItems":1,"maxItems":20}},
            required=["role","tools"])},
        "completion": row({"requires":{"type":"array","minItems":1,
            "items":{"type":"string","pattern":"^(artifact|check):"+NAME64[1:]}},
            "note":{"type":"string","maxLength":200}}, required=["requires"])},
        required=["version"]),
    "conformance": row({"version":{"type":"integer","minimum":1},
        "pins":{"type":"array","items":row({"grammar_row":{"type":"string",
              "pattern":"^[a-z_]+(\\[[0-9]+\\]|:.+)$"},
              "test_id":{"type":"string","pattern":".+::.+"}}, required=["grammar_row","test_id"])},
        "counterexamples":{"type":"array","items":row({"rule":{"type":"string","pattern":"^[A-Z0-9-]+$"},
              "test_id":{"type":"string","pattern":".+::.+"}}, required=["rule","test_id"])},
        "provenance":{"type":"string","maxLength":2000}}, required=["version"]),
    "gating": row({"version":{"type":"integer","minimum":1},
        "observation_gate":{"enum":["grammar_scoped","identity_scoped"]}},
        required=["version","observation_gate"])},
  "required": ["meta","identity","grammar","workflow","conformance","gating"],
  "additionalProperties": False,
}
out = pathlib.Path("profile-spec-v1-preview.json")
out.write_text(json.dumps(schema, ensure_ascii=False, indent=1), encoding="utf-8")
print("schema preview written:", out.name, len(json.dumps(schema)), "bytes")
# self-test: validate example rows shape via jsonschema if available
try:
    import jsonschema, tomllib
    doc = tomllib.loads(pathlib.Path("superpowers-example.toml").read_text(encoding="utf-8"))
    jsonschema.validate(doc, schema)
    print("JSONSCHEMA-VALIDATES-EXAMPLE: PASS")
except ImportError:
    print("(jsonschema lib absent — form-layer self-test deferred to K2)")
except Exception as e:
    print("JSONSCHEMA:", type(e).__name__, str(e)[:200])
else:
    # conditional-on 的 must-reject 自測（REV2.2.3 issue 4：if/then 必須真防堵）
    import copy
    probes = []
    d = copy.deepcopy(doc); d["workflow"]["edges"].append({"from":"implement","to":"finish","kind":"branch"})
    probes.append(("branch 缺 condition_ref", d))
    d = copy.deepcopy(doc); d["workflow"]["nodes"][2]["requiredness"]="conditional"
    probes.append(("conditional node 缺 condition_ref", d))
    d = copy.deepcopy(doc); d["workflow"]["artifacts"][0].pop("condition_ref")
    probes.append(("conditional artifact 缺 condition_ref", d))
    for label, bad in probes:
        try:
            jsonschema.validate(bad, schema)
            print(f"SCHEMA-PROBE {label}: NOT REJECTED —— if/then 失效")
        except jsonschema.ValidationError:
            print(f"SCHEMA-PROBE {label}: REJECTED OK")
