#!/usr/bin/env python3
"""K6（Profile-Spec §9-K6／§6.1 REV2.2／§13.3）：FIELD_DOMAINS → JSON Schema
機器投影器。

只讀 ``argus/profiles/domains.py`` —— ``FIELD_DOMAINS``（唯一源）＋
``V1_LEGACY_*`` frozensets＋``NAME64`` lexeme 常數。**不讀**
``_ROW_SLOTS``／``_REGEX_SLOTS`` 或任何第二張值域表（§6.1 同源律：
生成鏈的每個下游——lint、schema、prompt——的唯一輸入都是
FIELD_DOMAINS 本體）。輸出 ``docs/schema/profile-spec-v1.json``
（JSON Schema draft 2020-12）。

投影規則（每條 field-spec，§6.1 型別系統）：

  str        → {"type":"string", "pattern":<format>, "maxLength":<max_len>}
               （鍵缺席＝該約束不投影）
  int        → {"type":"integer", minimum/maximum 自 bounds（None＝無界→省略）}
  bool       → {"type":"boolean"}（無第三態：unknown＝鍵缺席）
  enum       → {"type":"string", "enum":[...逐條列值...]}（不引外部表）
  ref        → {"type":"string", "x-ref-targets":[...]}——值為
               ``<kind>:<id>``；kind∈targets 與存在性（V3）是**載入器**
               職責，schema 只帶註記、不以 pattern 強制（docs 資產零 wire）
  node-name  → {"type":"string", "pattern":NAME64}（裸形 lexeme；
               ``node:`` 前綴永不匹配）
  prose      → {"type":"string", "maxLength":<max_len>}——plane=display，
               裸 prose 永不 pattern-matched；list 的 item spec 若帶
               format（approved_by／DPROSE）則投影到 item——與載入器
               ``_v2_item_spec`` 的 carry 規則同構
  list<T>    → {"type":"array", "items":<item 投影>, "maxItems":<max_items>}
  table<T>   → {"type":"object", "properties":{...}, "additionalProperties":false}

presence（與 value_domain 正交，row-local）：

  required           → 父層 ``required`` 陣列
  optional           → 不進 required（鍵缺席＝unspecified，合法，§13.2）
  conditional-on:<p> → 不進 required（關係制約＝載入器面，RC4 雙向）；
                       投影為 ``x-conditional-on`` 註記供 forge prompt 引用

TOML↔JSON 映射表（§6.1 line 61）寫進 schema 頂部 ``x-toml-mapping``：
array-of-tables→rows、鍵缺席→unspecified。v1 legacy 槽
（V1_LEGACY_WORKFLOW_SLOTS／V1_LEGACY_META_SLOTS）在 v2 檔禁用——
block 層 ``additionalProperties:false`` 執行；``x-v1-legacy-forbidden``
列出它們供 prompt 引用。

槽的 ARITY（array-of-tables vs inline table）是 TOML 載具**結構**——
不帶任何值域資料；下面每個 type/enum/format/bound 全部來自
FIELD_DOMAINS。ARITY 與載入器的 TOML 形狀一致（``profile_files`` 的
row 槽處理＋``_lint_v2_declarations`` 的 inline-table 處理），並依
§9-K6 任務簡報逐條列於此。

等值釘（§6.1:67-70，tests/test_v00103_k6_schema.py）：(a) v2 門的槽／欄
＝FIELD_DOMAINS 投影；(b) 生成 schema 的 required/enum/pattern 全集＝
FIELD_DOMAINS 逐條投影；(c) forge prompt 的值域字串＝schema 同欄。
schema 是 docs 資產：**零 wire、零 openapi、零 RE-PIN**。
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
    """按路徑載入 domains.py——生成器直接讀唯一源檔案本體（無套件副作用；
    domains.py 是 stdlib-only 葉，K3 的 AST 釘 untouched）。"""
    spec = importlib.util.spec_from_file_location(
        "_argus_profiles_domains_single_source", DOMAINS_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_D = _load_domains()

#: 唯一源——本腳本只從這條表長出一切值域（§6.1 同源律）。
FIELD_DOMAINS = _D.FIELD_DOMAINS
NAME64 = _D.NAME64
V1_LEGACY_WORKFLOW_SLOTS = _D.V1_LEGACY_WORKFLOW_SLOTS
V1_LEGACY_META_SLOTS = _D.V1_LEGACY_META_SLOTS

#: array-of-tables 槽（TOML ``[[block.row]]``→rows）——**結構**標記，非值域
#: 表（見 module docstring 的 ARITY 條款）。不在這裡的嵌套槽＝inline table。
_ARRAY_OF_TABLES = frozenset({
    ("meta", "view_hints"),
    ("workflow", "nodes"),
    ("workflow", "edges"),
    ("workflow", "artifacts"),
    ("workflow", "quality"),
    ("workflow", "checks"),
    ("workflow", "roles"),
})


def _is_field_spec(value) -> bool:
    """field-spec ＝帶 ``type`` 鍵的 Mapping（MappingProxyType）；嵌套槽
    （row fields／inline-table fields）是無 ``type`` 鍵的 plain dict。"""
    return isinstance(value, (Mapping, MappingProxyType)) and "type" in value


# ------------------------------------------------------------- 投影核心 ---

def _field(spec: Mapping) -> dict:
    """一條 field-spec → JSON Schema  fragment（＋x- 註記）。"""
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
        # 逐條列值（§6.1：enum 不引外部表——表本身就是逐條列出的）
        frag = {"type": "string", "enum": list(spec["values"])}
    elif t == "ref":
        # 值＝``<kind>:<id>``；kind∈targets＋存在性是載入器律（V3/§3.0），
        # schema 帶 x-ref-targets 註記、不強制 pattern（docs 資產零 wire）。
        frag = {"type": "string", "x-ref-targets": list(spec["targets"])}
    elif t == "node-name":
        # NAME64 lexeme 律（§6.1 型別系統）：表若帶 format 必須同於 NAME64，
        # 否則＝表漂移，生成器紅（loud，不靜默）。
        fmt = spec.get("format", NAME64)
        if fmt != NAME64:
            raise ValueError(
                f"node-name spec 帶了非 NAME64 的 format {fmt!r}——"
                "lexeme 律同源於 domains.py，漂移即停")
        frag = {"type": "string", "pattern": NAME64}
    elif t == "prose":
        # plane=display：裸 prose 不帶 format（永不 pattern-matched）。
        # list item spec 帶 format 時（approved_by／DPROSE）投影到
        # item——與載入器 _v2_item_spec 的 carry 規則同構（見 _item）。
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
        raise ValueError(f"未知 field type {t!r}——domains.py spec 錯誤，"
                         "生成器不猜")
    return frag


def _item(spec: Mapping) -> dict:
    """list<T> 的 per-item 投影——與載入器 ``_v2_item_spec`` 的 carry 規則
    **逐鍵同構**（format/targets/max_len 隨到 item；item_max_len→item 的
    max_len），所以 schema 的 item 值域＝＝載入器的 item 值域，同出一表。"""
    item = {"type": spec["items"]}
    for key in ("format", "targets", "max_len"):
        if key in spec:
            item[key] = spec[key]
    if "item_max_len" in spec:
        item["max_len"] = spec["item_max_len"]
    return _field(item)


def _object(field_specs: Mapping) -> dict:
    """一層物件（row／inline table／table<T> 欄位／block）→ object schema：
    properties 逐條投影＋required 陣列＋additionalProperties:false（封閉
    鍵——v1 legacy 槽由此禁止，L9 declaration binary 同由此封死）。"""
    props: dict = {}
    required: list = []
    for name, spec in field_specs.items():
        frag = _field(spec)
        pres = spec["presence"]
        if pres == "required":
            required.append(name)
        elif pres.startswith("conditional-on:"):
            # 關係制約（載入器面，RC4 雙向）——不是 presence；註記供
            # forge prompt 引用（§6.1 presence modifiers）。
            frag["x-conditional-on"] = pres[len("conditional-on:"):]
        # optional → 不加任何鍵： absent key == unspecified, legal（§13.2）
        props[name] = frag
    return {"type": "object", "properties": props, "required": required,
            "additionalProperties": False}


def _block(block: str) -> dict:
    """一個 block（meta／workflow）→ object schema。嵌套槽依 ARITY 結構
    表投影為 array-of-tables 或 inline table；嵌套槽**永不**進 block 的
    required（absence law：profile 可整體省略 view_hints/provenance/
    nodes/…，§2）。"""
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
    """FIELD_DOMAINS → 完整 schema（draft 2020-12）。純函數、确定性
    （欄次序＝表 insertion order），等值釘腿 (b) 以 byte-stable 復跑比對。"""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Argus Profile v1 — meta+workflow 宣告面（FIELD_DOMAINS 機器投影）",
        "description": (
            "Profile-Spec §6.1（REV2.2）生成鏈的中繼站：lint（validate()）"
            "與本 schema 與 Client-Agent prompt 的唯一輸入都是 "
            "argus/profiles/domains.py:FIELD_DOMAINS。本檔由 "
            "scripts/gen_profile_schema.py 機器生成——人不手抄；docs 資產，"
            "零 wire、零 openapi、零 RE-PIN。"),
        # §6.1 line 61：TOML↔JSON 映射表寫進 schema 頂部。
        "x-toml-mapping": {"array_of_tables": "rows",
                           "absent_key": "unspecified"},
        # v1 legacy 槽：v2 檔禁用（block 層 additionalProperties:false
        # 執行；此註記供 prompt 引用，「混寫＝紅」）。
        "x-v1-legacy-forbidden": {
            "meta": sorted(V1_LEGACY_META_SLOTS),
            "workflow": sorted(V1_LEGACY_WORKFLOW_SLOTS),
        },
        # 載入器面（不進 schema 的關係制約／圖律／存在性律）——誠實標記
        # schema 的邊界，防止下游誤把 docs 資產當執行期強制。
        "x-loader-only": [
            "meta 區塊缺席＝不得註冊（validate() 職責，§2）",
            "RC1–RC4 關係制約（RC4 的 row-local 雙向律由載入器執行；"
            "schema 以 x-conditional-on 註記供 prompt 引用）",
            "L1–L10 註冊圖律（endpoint／DAG／reachable／ref 存在性）",
            "ref 的 <kind>:<id> 前綴律與存在性（V3／§3.0 matrix）",
            "node-name 指針解析（L1.name）",
            "workflow.completion.requires ≥1（roster §6.1:532，"
            "載入器特別律——FIELD_DOMAINS 無 min_items 鍵，不投影）",
        ],
        "type": "object",
        "properties": {
            "meta": _block("meta"),
            "workflow": _block("workflow"),
        },
        # 頂層**不** additionalProperties:false——profile 檔合法區塊有六個
        # （§2：meta/identity/grammar/workflow/conformance/gating）；
        # identity/grammar/conformance/gating 尚未進 FIELD_DOMAINS
        # （roster 隨後刀生長），其值域無表可投影。封閉性住 block 層
        # （meta/workflow 內部，v1 legacy 槽由此禁止）。
    }


def serialize(schema: dict) -> str:
    """确定性序列化（indent=2、ensure_ascii=False、尾換行）——committed
    檔的 byte-stable 比對用同一函數。"""
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


# ------------------------------------------------------- prompt 值域投影 ---

def domain_lines(schema: dict) -> list:
    """forge prompt 的值域投影：每個**葉欄位**（含 list item，標 ``[]``）
    一條 canonical 行，sorted。格式 ``<path> :: <domain> :: <presence>``。
    forge prompt（倉庫外 ../argus-profile-forge/SKILL.md）逐字嵌入此塊；
    等值釘腿 (c) diff「prompt 塊＝＝schema 投影」，漂移即紅。

    規則：容器槽（object／array-of-objects）不自行出行——它的葉欄位
    以路徑展開（``meta.provenance.generated_by``、``workflow.nodes[].id``）；
    array-of-scalars 槽僅當帶 maxItems 時自身出行（承載上限資訊）。
    presence 自 schema 讀（required 陣列／x-conditional-on 註記）——腿 (c)
    比的是 prompt vs **schema**（腿 (b) 已釘 schema vs FIELD_DOMAINS）。"""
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
        # conditional-on 是 presence 修飾（§6.1 正交律）——只住 presence 段，
        # 值域段不重複。
        lines.append(f"{path} :: {' '.join(parts)} :: {presence}")

    def presence_of(container: dict, name: str) -> str:
        """一欄的 presence：required 陣列＞x-conditional-on 註記＞optional。"""
        if name in container.get("required", ()):
            return "required"
        frag = container["properties"][name]
        if "x-conditional-on" in frag:
            return f"conditional-on:{frag['x-conditional-on']}"
        return "optional"

    def expand(container: dict, prefix: str) -> None:
        """一層容器（block／row／inline table）→ 葉行。物件／array-of-
        objects 容器自行遞迴展開（不自行出行）；array-of-scalars 槽僅當
        帶 maxItems 時自身出行（承載上限），item 葉行恆出行。"""
        for name, frag in container["properties"].items():
            path = f"{prefix}{name}"
            t = frag.get("type")
            if t == "object":
                # inline table／carries：葉欄位以點路徑展開
                expand(frag, path + ".")
            elif t == "array":
                items = frag.get("items", {})
                if items.get("type") == "object":
                    # array-of-tables（row 槽）：row 欄位以 []. 路徑遞迴
                    expand(items, path + "[].")
                else:
                    # array-of-scalars：presence 屬欄位本身（list 存在時
                    # 逐項驗——載入器同律）；item 值域承載
                    # format/targets/maxLength。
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
    # 自檢：draft 2020-12 meta-schema 合規（jsonschema 在時；缺→跳過，
    # 等值釘tests 另行 check_schema）
    try:
        from jsonschema.validators import Draft202012Validator
        Draft202012Validator.check_schema(schema)
    except ImportError:
        pass
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"profile schema written: {out}（{len(text)} bytes，"
          f"{len(domain_lines(schema))} 條值域行）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())