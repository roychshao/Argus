"""Argus v0.0.11 A2 — F-E closed 3-class classifier (SKILL.md raw -> declared steps).

Acceptance wording (LIMIT-3, verbatim):
    verified for Latin word-boundary corpus + Z-C V4 CJK amendment
    (probe-green); broader CJK corpus pending.

Scope law (plan §1-A2 + Z-C amendment §1, implemented verbatim):
  * Input = SKILL.md RAW full text (rev2 §4.2 grammar ladder):
    stage 1 frontmatter ``name:`` -> skill_id (決定性, YAML head closed form);
    stage 2 numbered-list candidates (structural precondition R0);
    stage 3 verification-mention tokens (rev2 §4.2 階3: the literal token
    regex, prose-mention shape only, no pass-condition inference).
  * R0 structural precondition (REV5 §3.2, verbatim): candidate = numbered
    entries >= 2, line-head ``^\\d+[.)] ``, OUTSIDE fenced code blocks,
    direct host H2/H3.  Failing R0 -> not a candidate, never classified.
  * Matching law (Z-C §1 V4, superseding the REV5 §3.2 CJK-branch lines):
      - Latin entries: full-token equality (case-folded) / full-phrase
        consecutive-token equality; NEVER substring (REV5 Latin arm,
        byte-identical, untouched by the amendment).
      - CJK entries: EDGE-ANCHORED matching on maximal CJK runs of the
        tested text (run = maximal [\\u4e00-\\u9fff]+ span; run edges are
        the mechanical CJK word boundary).
          IN  w hits  <=> exists run r: r == w  or  r endswith w
                          (head-noun suffix anchor; prefix/mid-run NEVER
                          hits -- this kills counterexamples CE1/CE2/CE3).
          OUT/Q w hits <=> exists run r: r == w or r startswith w or
                          r endswith w (both run edges; mid-run never).
          BLOCK b hits <=> exists run r: r == b (FULL EQUALITY ONLY; a
                          BLOCK hit voids that heading's IN hit --
                          artifact nouns, the 4th closed set, Z-C §1).
  * Dual-literal law (Z-C §3 decision A): every CJK entry is listed as
    BOTH traditional and simplified literals; ZERO normalizer at runtime
    (no NFKC, no opencc).  opencc lives only in evidence probes.
  * Rules R0..R5' (Z-C §1):
      R2' IN hit on H_core AND OUT hit on H_core U H_qual (full title)
          -> class (ii)   [qualifier-domain collision law]
      R3' OUT hit AND NOT IN(H_core) -> class (iii)  [zero candidates,
          zero registration]
      R4' IN(H_core)-only: Q hit on full title -> (ii); else -> (i)
      R5' both sets miss -> (ii)  [uncertain never enters steps]
  * Aggregate law (彙總律, REV4 §3.2 / REV5 不變條): exactly one (i) ->
    steps established; (i) >= 2 -> not_established + ALL candidates with
    provenance, lists NEVER concatenated; (i) == 0 and (ii) >= 1 ->
    not_established + candidates[]; nothing registered -> no step claim
    (A3 renders the display-state not_observed -- this module never
    fabricates it).

Module-layer only: nothing in argus/** imports this yet (A3 wires it;
golden RUN stays 44/44 untouched by construction -- import-graph pin in
tests/test_v011_classifier.py).  Zero methodology names in code; the
closed sets below ARE the entire vocabulary (adding a word = contract
event, same discipline as REV4 §3.2; lint-pinned membership with contract
cites in the test file).
"""
from __future__ import annotations

import hashlib
import re

# ---------------------------------------------------------------- closed sets
# Latin arms: verbatim REV4 §3.2 (REV5 §3.2 逐字沿用令), frozen.
IN_LATIN = ("steps", "workflow", "procedure", "process", "playbook", "loop",
            "cycle")
OUT_LATIN = ("changelog", "release notes", "version history", "changes",
             "configuration", "config", "settings")
Q_LATIN = ("sample", "output", "example", "demo", "screenshot")

# CJK arms: traditional literals from REV4/REV5 §3.2 PLUS their declared
# simplified counterparts (Z-C §3 decision A, dual literals). Shared-form
# words (流程/程序/配置/示例) are their own simplified literal. The pair is
# per-WORD, not per-char (t2s(設定)=设定, NOT 设置 -- a different word).
# NOTE: 設置/设置 is in NO closed set (Z-C §8-2: future contract event).
IN_CJK = ("步驟", "步骤",            # 步驟/步骤
          "流程",                    # shared form
          "程序",                    # shared form (artifact sense -> BLOCK)
          "循環", "循环",            # 循環/循环
          "手順", "手顺")            # Japanese arm follows the char map (Z-C §8-4)
OUT_CJK = ("變更記錄", "变更记录",   # 變更記錄/变更记录
           "版本記錄", "版本记录",   # 版本記錄/版本记录
           "日誌", "日志",           # 日誌/日志
           "設定", "设定",           # 設定/设定
           "配置")                   # shared form
Q_CJK = ("範例", "范例",             # 範例/范例
         "樣本", "样本",             # 樣本/样本
         "輸出", "输出",             # 輸出/输出
         "示例")                     # shared form

# BLOCK = 4th closed set, 成品名詞 (artifact nouns), Z-C §1: compounds whose
# final morpheme is an IN word (同形字 程序 = procedure AND program) but
# whose whole is a NON-procedural artifact noun. Full-run-equality match
# only; a hit voids the heading's IN hit. Adding a word here = contract
# event, same discipline as IN/OUT/Q.
BLOCK_CJK = ("安裝程序", "安装程序",  # installer
             "驅動程序", "驱动程序",  # driver
             "執行程序", "执行程序")  # executable (procedural reading blocked, Z-C §8-3)

IN_SET = IN_LATIN + IN_CJK
OUT_SET = OUT_LATIN + OUT_CJK
Q_SET = Q_LATIN + Q_CJK
BLOCK_SET = BLOCK_CJK

# ------------------------------------------------------------- regex literals
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")            # CJK ideograph
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")    # maximal CJK run = word boundary
LATIN_RE = re.compile(r"[a-z0-9]+")                     # latin/digit tokens
HEAD_RE = re.compile(r"^(#{2,3})\s+(.*)$")              # direct host H2/H3
NUM_RE = re.compile(r"^\s{0,3}(\d+)[.)]\s")             # numbered entry marker
FENCE_RE = re.compile(r"^\s*```")                      # fenced-code delimiter
FRONTMATTER_RE = re.compile(r"^---\s*$")
NAME_RE = re.compile(r"^name:\s*(\S.*?)\s*$")           # rev2 §4.2 階1 (決定性)

CLASS_I, CLASS_II, CLASS_III = "(i)", "(ii)", "(iii)"


def latin_tokens(text: str) -> list[str]:
    """Case-folded Latin/digit token stream (REV5 Latin-arm substrate)."""
    return LATIN_RE.findall(text.lower())


def cjk_runs(text: str) -> list[str]:
    """Maximal CJK runs of the text -- the mechanical CJK word boundaries
    (Z-C §1: any non-CJK char -- space, latin, digit, fullwidth punct -- is
    a run delimiter)."""
    return CJK_RUN_RE.findall(text)


def hit(entry: str, text: str, kind: str = "in") -> bool:
    """Z-C §1 matching law (V4, adopted variant).

    kind == "in":   IN arm (full-equality OR head-noun suffix anchor).
    kind == "out":  OUT arm (full-equality OR either run edge).
    kind == "q":    Q arm   (same edge law as OUT).
    kind == "block":BLOCK arm (FULL EQUALITY ONLY).
    Latin entries: token/phrase equality, never substring (REV5, unchanged).
    """
    low = text.lower()
    if CJK_CHAR_RE.search(entry):
        if kind == "block":
            return any(r == entry for r in cjk_runs(low))
        for r in cjk_runs(low):
            if r == entry:
                return True
            if kind == "in":
                if r.endswith(entry):               # head-noun suffix anchor
                    return True
            else:                                   # out / q: both run edges
                if r.startswith(entry) or r.endswith(entry):
                    return True
        return False
    toks = latin_tokens(low)
    phrase = entry.split()
    if len(phrase) == 1:
        return phrase[0] in toks                    # token equality
    return any(toks[i:i + len(phrase)] == phrase   # consecutive tokens
               for i in range(len(toks) - len(phrase) + 1))


def split_qualifier(heading: str) -> tuple[str, str]:
    """H_core/H_qual split law (UNCHANGED per Z-C §1): parenthesised
    qualifiers stripped; full-width and half-width parens both delimit."""
    quals = re.findall(r"[(（]([^)）]*)[)）]", heading)
    core = re.sub(r"[(（][^)）]*[)）]", "", heading)
    return core.strip(), " ".join(quals).strip()


def classify_heading(heading: str) -> tuple[str, str]:
    """Z-C §1 rules R2'..R5' over one heading line (R0 assumed satisfied).

    Returns (class, rule) -- rule is the cited law name, for probe parity.
    Domains: IN tested on H_core ONLY (REV5 spirit unchanged); OUT tested
    on H_core U H_qual == the FULL title text (Z-C② qualifier-domain
    collision law); Q tested on the full title (REV5 R4 conservative
    widening, unchanged); BLOCK voids IN when a full core-run equals a
    BLOCK literal.
    """
    core, _qual = split_qualifier(heading)
    in_core = any(hit(w, core, "in") for w in IN_SET)
    if in_core and any(hit(b, core, "block") for b in BLOCK_SET):
        in_core = False          # BLOCK full-equality voids the IN hit
    out = any(hit(w, heading, "out") for w in OUT_SET)
    q = any(hit(w, heading, "q") for w in Q_SET)
    if in_core and out:
        return CLASS_II, "R2' IN∧OUT simultaneous (incl. qualifier domain)"
    if out:
        return CLASS_III, "R3' OUT-only exclusion hit (edge-anchored)"
    if in_core:
        if q:
            return CLASS_II, "R4' IN hit blocked by Q (trap)"
        return CLASS_I, "R4' clean IN hit -> declared steps"
    return CLASS_II, "R5' no closed-set signal -> honest uncertain"


# ------------------------------------------------------------ structural scan
def find_numbered_lists(raw_text: str) -> list[dict]:
    """R0 (verbatim REV5 §3.2): candidates = >=2 numbered entries, line-head
    ``^\\s{0,3}\\d+[.)] ``, outside fences, direct host H2/H3. Geometry is
    the probe's r0_candidates transcription (Z-C §7: 探針檔頂即參考實作)."""
    lines = raw_text.splitlines()
    out: list[dict] = []
    fence, i = False, 0
    while i < len(lines):
        ln = lines[i]
        if FENCE_RE.match(ln):
            fence = not fence
            i += 1
            continue
        m = HEAD_RE.match(ln) if not fence else None
        if m:
            title, items, j, inner = m.group(2), [], i + 1, False
            while j < len(lines):
                s = lines[j]
                if FENCE_RE.match(s):
                    inner = not inner
                    j += 1
                    continue
                if not inner:
                    if HEAD_RE.match(s):
                        break
                    n = NUM_RE.match(s)
                    if n:
                        items.append({"declared_number": int(n.group(1)),
                                      "text": s[n.end():], "line": j + 1})
                j += 1
            if len(items) >= 2:
                text_blob = "\n".join(it["text"] for it in items)
                out.append({
                    "heading": m.group(1) + " " + title,
                    "title": title,
                    "line_lo": items[0]["line"],
                    "line_hi": items[-1]["line"],
                    "item_n": len(items),
                    "items": items,
                    "sha256": hashlib.sha256(
                        text_blob.encode("utf-8")).hexdigest(),
                })
        i += 1
    return out


def frontmatter_name(raw_text: str) -> str | None:
    """rev2 §4.2 階1: frontmatter ``name:`` -> skill_id (YAML head closed
    form; decisive; body ``name:`` lines are outside the head block)."""
    lines = raw_text.splitlines()
    if not lines or not FRONTMATTER_RE.match(lines[0]):
        return None
    for k in range(1, len(lines)):
        if FRONTMATTER_RE.match(lines[k]):
            return None
        m = NAME_RE.match(lines[k])
        if m:
            return m.group(1)
    return None


def _row_key(text: str) -> str:
    """row_key = 規範化文本鍵 (REV4 §2.6 條1): lowercase, whitespace-folded,
    markdown decoration stripped -- a pure literal constant, not an ordinal."""
    t = re.sub(r"[*_`~]", "", text.lower())
    return re.sub(r"\s+", " ", t).strip()


def _verification_mention(text: str) -> bool:
    """rev2 §4.2 階3: 驗證提及 token面 -- the literal token regex IN PLACE
    (C5 律同款, no named constant); token-level only, no pass-condition
    inference (S3/S4 law untouched)."""
    return re.search(r"verify|驗證|check|expect|pytest|npm test|grep|ls",
                     text, re.IGNORECASE) is not None


def parse_skill(raw_text: str) -> dict:
    """Full A2 product face: SKILL.md raw -> declared_steps + candidates[].

    Output keys (module-layer contract, schema-spec §1/§6 field names):
      name              frontmatter skill_id (or None)
      contract_sha256   sha over the raw full text (raw 面計算, §1)
      lists             every R0 candidate, each annotated with
                        class/rule (full audit trail)
      steps_status      "established" | "not_established" | None
                        (None = 無步宣稱: nothing classifiable existed;
                        A3 renders the not_observed display state -- this
                        module never fabricates display states)
      declared_steps    assertion rows, ONLY from the single class-(i)
                        list (彙總律: (i)>=2 -> NEVER concatenated ->
                        declared_steps stays empty)
      candidates        {heading, line_lo, line_hi, item_n, sha256} rows
                        for every class-(ii) list ((i)>=2 case: ALL
                        candidate lists hang with provenance, REV4 §3.2);
                        class-(iii) lists register NOTHING (零候選零登記)
    """
    name = frontmatter_name(raw_text)
    lists = find_numbered_lists(raw_text)
    for lst in lists:
        lst["class"], lst["rule"] = classify_heading(lst["heading"])

    one = [l for l in lists if l["class"] == CLASS_I]
    two = [l for l in lists if l["class"] == CLASS_II]

    declared_steps: list[dict] = []
    if len(one) == 1:
        status = "established"
        for pos, it in enumerate(one[0]["items"], start=1):
            declared_steps.append({
                "ordinal": pos,
                "declared_number": it["declared_number"],
                "text": it["text"],
                "row_key": _row_key(it["text"]),
                "line": it["line"],
                "verification_mention": _verification_mention(it["text"]),
                "declared_shape": ("prose-mention"
                                   if _verification_mention(it["text"])
                                   else None),
            })
    elif len(one) >= 2:
        status = "not_established"       # 彙總律: never concatenate
    elif two:
        status = "not_established"
    else:
        status = None                    # 三類全空 -> 無步宣稱

    if len(one) == 1:
        cand_lists = two                     # coexist law: (ii) still shown
    else:
        cand_lists = one + two               # (i)>=2: ALL candidates w/ provenance

    candidates = [{"heading": l["heading"], "line_lo": l["line_lo"],
                   "line_hi": l["line_hi"], "item_n": l["item_n"],
                   "sha256": l["sha256"], "class": l["class"]}
                  for l in cand_lists]

    return {
        "name": name,
        "contract_sha256": hashlib.sha256(
            raw_text.encode("utf-8")).hexdigest(),
        "lists": lists,
        "steps_status": status,
        "declared_steps": declared_steps,
        "candidates": candidates,
    }
