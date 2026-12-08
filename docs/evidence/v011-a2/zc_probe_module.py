#!/usr/bin/env python3
"""pivot-migration Z-C / CJK classifier-AMENDMENT probe (design-time, READ-ONLY).

Activated by the A1p verdict `CJK: counterexample found -> Z-C required`
(commit d84b62d, docs/evidence/v011-migration/impl/cjk_probe_output.txt).
This probe implements the AMENDED matching law (Z-C spec, superseding the
REV5 §3.2 CJK-branch lines ONLY) as a re-runnable design-level control, and
re-scores it against the FULL A1p corpus: the Latin 13-leg control, the real
R0 CJK corpus (live scan), and every synthetic family — plus the 4
counterexample strings, the two ambiguity twins, the artifact-noun BLOCK
legs, and cross-script twins derived by opencc.

Rule variants under trial (trial table = section T):
  V0  REV5 §3.2 verbatim (CJK substring)            -> baseline, reproduces A1p
  V1  CJK maximal-run FULL-EQUALITY only            -> naive fix
  V2  V0 + edge anchoring (IN suffix, OUT/Q edge),
      traditional literals, OUT core-only           -> partial
  V3  V2 + BLOCK set + dual (trad+simp) literals    -> partial
  V4  V3 + qualifier-domain OUT (R2' collision on
      H_core ∪ H_qual)                              -> ADOPTED (Z-C spec)

Latin arm of hit() is IDENTICAL in every variant (full-word/full-phrase
token equality, case-folded, never substring) — REV5 §3.2 Latin-branch is
untouched by this amendment; any Latin leg going red in V4 = rejection.

Verdict bucket contract (Z-C output): every scored leg must match its
expected class under V4 -> `ALL GREEN`; counterexamples = 0, ambiguous = 0.
G1/G3 re-pins (simplified twins of body-verified shapes) are AMENDMENT
CONSEQUENCES of the script-invariance law, listed explicitly in the plan
doc §4 — they are not counted as regressions and never were (ii)-for-law,
only (ii)-for-orthography-gap.

Zero writes; touches no argus/**, no contracts/, no plans/. opencc is used
ONLY for (a) offline twin derivation and (b) hygiene verification inside
this probe run — it is NOT a classifier runtime dependency (decision Z-C③:
dual literals, zero normalizer).
"""
# ---- A2 module-backed re-run (knife gate, plan §1-A2 + Z-C §7): the V4
# (adopted-law) arm of classify() below is routed through the REAL product
# module argus.skill_parser.classify_heading; V0..V3 arms stay spec-local
# (they exist only to score why they were rejected). Green expectation:
# 80/80 legs, ruling line "CJK: ALL GREEN (Z-C V4 amendment)", exit 0.
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))))
from argus import skill_parser as _module   # THE MODULE UNDER TEST (A2)

REPO = "/workspace/artifacts/argus"
SKILLS_ROOTS = ["/root/.hermes/skills", "/home/royshao/.hermes/skills"]

# ---------------------------------------------------------------- closed sets
# Latin entries verbatim from REV5 §3.2 (frozen).
IN_LAT = ["steps", "workflow", "procedure", "process", "playbook", "loop", "cycle"]
OUT_LAT = ["changelog", "release notes", "version history", "changes",
           "configuration", "config", "settings"]
Q_LAT = ["sample", "output", "example", "demo", "screenshot"]

# CJK entries: traditional literals frozen in REV5 §3.2 (verbatim).
IN_TRAD = ["步驟", "流程", "程序", "循環", "手順"]
OUT_TRAD = ["變更記錄", "版本記錄", "日誌", "設定", "配置"]
Q_TRAD = ["範例", "樣本", "輸出", "示例"]

# Z-C③ DUAL LITERALS: simplified counterpart of every CJK entry above,
# declared explicitly (zero normalizer at classifier runtime). Shared-form
# words (流程/程序/配置/示例/手順/執行程序-arm aside) are their own simplified
# literal. NOTE the pair must be per-WORD, not per-char: t2s(設定)=设定
# (setting), NOT 设置 (which is the simplified of 設置 — a different word;
# adding 設置/设置 to OUT would be a word-addition = future contract event).
SIMP = {
    "步驟": "步骤", "循環": "循环",
    "變更記錄": "变更记录", "版本記錄": "版本记录", "日誌": "日志",
    "設定": "设定", "範例": "范例", "樣本": "样本", "輸出": "输出",
    "手順": "手顺",   # Japanese arm follows the char map (opencc audit law)
    # shared-form: 流程 程序 配置 示例 -> unchanged
}
def dual(trad_list):
    out = list(trad_list)
    for w in trad_list:
        s = SIMP.get(w)
        if s and s not in out:
            out.append(s)
    return out

IN_S, OUT_S, Q_S = dual(IN_TRAD), dual(OUT_TRAD), dual(Q_TRAD)

# Z-C②/① BLOCK: 成品名詞 (artifact-noun) closed set — compound headings
# whose final morpheme is an IN word (同形字 程序 = procedure AND program)
# but whose whole is a NON-procedural artifact noun. Match = maximal-run
# FULL-EQUALITY only; voids the IN-suffix hit for that heading. Adding a
# word here = contract event, same discipline as IN/OUT/Q.
BLOCK_TRAD = ["安裝程序", "驅動程序", "執行程序"]
BLOCK_S = ["安装程序", "驱动程序", "执行程序"]
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
LATIN_RE = re.compile(r"[a-z0-9]+")
HEAD = re.compile(r"^(#{2,3})\s+(.*)$")
NUM = re.compile(r"^\s{0,3}(\d+)[.)]\s")


def latin_tokens(text):
    return LATIN_RE.findall(text.lower())


def hit_latin(entry, text):
    """REV5 Latin arm — UNCHANGED in every variant."""
    toks = latin_tokens(text)
    phrase = entry.split()
    if len(phrase) == 1:
        return phrase[0] in toks
    return any(toks[i:i + len(phrase)] == phrase
               for i in range(len(toks) - len(phrase) + 1))


def runs(text):
    return CJK_RUN.findall(text)


def hit(entry, text, kind, variant):
    """kind in {in,out,q}; matching law depends on variant (trial axis)."""
    low = text.lower()
    if CJK_RE.search(entry):
        if variant == "V0":
            return entry in low                      # REV5 substring law
        if variant == "V1":
            return any(r == entry for r in runs(low))  # full-equality only
        # V2..V4 edge-anchored law (CJK word boundary := run edges)
        for r in runs(low):
            if r == entry:
                return True
            if kind == "in":
                if r.endswith(entry):               # head-noun suffix anchor
                    return True
            else:                                   # out / q: any run edge
                if r.startswith(entry) or r.endswith(entry):
                    return True
        return False
    return hit_latin(entry, text)


def split_qualifier(heading):
    quals = re.findall(r"[(（]([^)）]*)[)）]", heading)
    core = re.sub(r"[(（][^)）]*[)）]", "", heading)
    return core.strip(), " ".join(quals).strip()


def sets_for(variant):
    if variant in ("V3", "V4"):
        return IN_LAT + IN_S, OUT_LAT + OUT_S, Q_LAT + Q_S, BLOCK_TRAD + BLOCK_S
    return IN_LAT + IN_TRAD, OUT_LAT + OUT_TRAD, Q_LAT + Q_TRAD, \
        (BLOCK_TRAD if variant == "V2x" else [])


def _classify_spec(heading, variant):
    INset, OUTset, Qset, BLOCKset = sets_for(variant)
    core, qual = split_qualifier(heading)
    # IN domain: H_core only (unchanged REV5 spirit); OUT domain:
    #   V4 -> H_core ∪ H_qual (qualifier-domain collision law Z-C②)
    #   V0..V3 -> H_core only (REV5 R2 text)
    out_text = heading if variant == "V4" else core
    in_core = any(hit(w, core, "in", variant) for w in INset)
    if in_core and variant not in ("V0", "V1") and BLOCKset:
        # BLOCK full-equality voids IN hits whose run lexicalizes 程序=artifact
        if any(r == b for r in runs(core) for b in BLOCKset):
            in_core = False
    out = any(hit(w, out_text, "out", variant) for w in OUTset)
    q = any(hit(w, heading, "q", variant) for w in Qset)
    if in_core and out:
        return "(ii)", "R2' IN∧OUT simultaneous (incl. qualifier domain)"
    if out:
        return "(iii)", "R3' OUT-only exclusion hit (edge-anchored)"
    if in_core:
        if q:
            return "(ii)", "R4' IN hit blocked by Q (trap)"
        return "(i)", "R4' clean IN hit -> declared steps"
    return "(ii)", "R5' no closed-set signal -> honest uncertain"


def classify(heading, variant):
    """V4 (adopted law) runs through the REAL module (A2 face);
    V0..V3 remain spec-local trial arms for the trial table."""
    if variant == "V4":
        return _module.classify_heading(heading)
    return _classify_spec(heading, variant)


# BLOCK invalidation for the *dual* variant must also catch simplified
# artifact runs vs traditional IN literals (e.g. run 安装程序 vs 程序).
# Implemented above via full set membership equality (both scripts listed).

# ------------------------------------------------------------------ fixtures
def leg(label, heading, want, note=""):
    global n_legs, n_pass, fails
    got, rule = classify(heading, "V4")
    n_legs += 1
    ok = got == want
    if ok:
        n_pass += 1
        print(f"  [PASS] {label:46s} heading={heading!r:38s} class={got:5s} via {rule}")
    else:
        fails.append((label, heading, got, want, rule))
        print(f"  [FAIL ] {label:46s} heading={heading!r:38s} class={got:5s} (want {want}) via {rule}  <-- {note}")
    return got, rule


fails = []
n_legs = n_pass = 0

print("# Z-C amendment probe — V4 = adopted rule; full A1p corpus re-run + twins")
print("# closed sets: IN/OUT/Q = REV5 §3.2 traditional literals + declared simplified counterparts;")
print("# BLOCK = new 4th closed set (artifact nouns, full-equality only). Adding a word anywhere = contract event.")

print("\n# ---- (0) LATIN CONTROL: REV5 13 legs, V4 (Latin arm unchanged)")
LAT = [
    ("C1 Steps hits (positive)", "## Steps", "(i)"),
    ("C2 Stepsize must NOT hit (neg)", "## Stepsize", "(ii)"),
    ("C3 Preprocessing must NOT hit (neg)", "## Preprocessing", "(ii)"),
    ("C4 Changelog -> iii (neg-excl)", "## Changelog", "(iii)"),
    ("C5 Configuration -> iii (neg-excl)", "## Configuration", "(iii)"),
    ("C6 Workflow Configuration -> ii", "## Workflow Configuration", "(ii)"),
    ("C7 Steps (sample output) -> ii trap", "## Steps (sample output)", "(ii)"),
    ("C8 IN/OUT simultaneous -> ii", "## Process Changes", "(ii)"),
    ("T1 true skill: ## Procedure", "## Procedure", "(i)"),
    ("T2 true skill: 教學循環＋定語", "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
]
for label, h, want in LAT:
    leg(label, h, want)
for label, headings, want in [("A1 two class-(i) lists", ["## Steps", "## Workflow"], "not_established (no concat)"),
                              ("A2 one (i) + one (iii)", ["## Steps", "## Changelog"], "established"),
                              ("A3 zero (i) + one (ii)", ["## Stepsize"], "not_established + candidates[]")]:
    cls = [classify(h, "V4")[0] for h in headings]
    n1, n2 = cls.count("(i)"), cls.count("(ii)")
    got = ("established" if n1 == 1 else
           "not_established (no concat)" if n1 >= 2 else
           "not_established + candidates[]" if n2 >= 1 else "no step claim")
    n_legs += 1
    ok = got == want
    n_pass += ok
    print(f"  [{'PASS' if ok else 'FAIL'}] {label:46s} classes={cls} -> steps: {got}")

print("\n# ---- (a) REAL corpus: R0-satisfying CJK headings (live scan)")

def r0_candidates(root):
    out = []
    try:
        files = sorted(glob.glob(root + "/**/SKILL.md", recursive=True))
    except OSError:
        return out
    for f in files:
        try:
            lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        fence, i = False, 0
        while i < len(lines):
            ln = lines[i]
            if ln.strip().startswith("```"):
                fence = not fence
                i += 1
                continue
            m = HEAD.match(ln) if not fence else None
            if m:
                title, n, j, inf = m.group(2), 0, i + 1, False
                while j < len(lines):
                    s = lines[j]
                    if s.strip().startswith("```"):
                        inf = not inf
                        j += 1
                        continue
                    if not inf:
                        if HEAD.match(s):
                            break
                        if NUM.match(s):
                            n += 1
                    j += 1
                if n >= 2 and re.search(r"[\u3000-\u303f\u4e00-\u9fff\uff01-\uff60]", title):
                    out.append((f, i + 1, title, n))
            i += 1
    return out

TRUE_PROCEDURAL = {"掃描流程", "教學循環（這是他的固定模式，逐題照走）", "流程"}
seen, real = set(), []
for root in SKILLS_ROOTS:
    for f, line, title, n in r0_candidates(root):
        base = re.sub(r"^(/root|/home/[^/]+)/\.hermes/skills/", "", f)
        key = (base, title, line)
        if key not in seen:
            seen.add(key)
            real.append((base, line, title, n))
real.sort()
for base, line, title, n in real:
    want = "(i)" if title in TRUE_PROCEDURAL else None  # None = any non-(i) is safe
    got, rule = classify("## " + title, "V4")
    n_legs += 1
    ok = got == want if want else got != "(i)"
    n_pass += ok
    if ok:
        print(f"  [PASS] real:{base}:{line} n={n} heading='## {title}' class={got} via {rule}"
              + (" (body-verified true positive)" if got == "(i)" else ""))
    else:
        fails.append((f"real {base}:{line}", "## " + title, got, want or "non-(i)", rule))
        print(f"  [FAIL ] real:{base}:{line} n={n} heading='## {title}' class={got} via {rule} <-- want {want or 'non-(i)'}")
print(f"  (real R0 CJK candidates: {len(real)})")

print("\n# ---- (b1) 同形詞 collision — the 4 A1p counterexamples must now be (ii)")
CE = [
    ("W1 程序設計準則 (CE1)", "## 程序設計準則", "(ii)"),
    ("W2 惡性循環成因說明 (CE2)", "## 惡性循環成因說明", "(ii)"),
    ("W3 工作流程圖 (CE3)", "## 工作流程圖", "(ii)"),
    ("W4 安装程序 (CE4)", "## 安装程序", "(ii)"),
    ("W4t 安裝程序 (traditional twin of CE4)", "## 安裝程序", "(ii)"),
    ("W5 日誌輪轉機制 (OUT prefix edge -> iii)", "## 日誌輪轉機制", "(iii)"),
    ("W6 日誌分析流程 (IN∧OUT)", "## 日誌分析流程", "(ii)"),
    ("W7 設定同步步驟 (IN∧OUT)", "## 設定同步步驟", "(ii)"),
]
for l, h, w in CE:
    leg(l, h, w)
print("#   true-positive compounds — MUST keep (i):")
for l, h, w in [("P1 安裝步驟", "## 安裝步驟", "(i)"),
                ("P2 教學循環＋定語", "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
                ("P3 掃描流程", "## 掃描流程", "(i)"),
                ("P4 流程 standalone", "## 流程", "(i)")]:
    leg(l, h, w)
print("#   BLOCK-set artifact nouns (new closed 4th set):")
for l, h, w in [("B1 驱动程序 (driver)", "## 驱动程序", "(ii)"),
                ("B2 驅動程序 (driver, trad)", "## 驅動程序", "(ii)"),
                ("B3 執行程序 (exec program)", "## 執行程序", "(ii)")]:
    leg(l, h, w)

print("\n# ---- (b2) 連寫混排")
for l, h, w in [("M1 Workflow 步驟配置", "## Workflow 步驟配置", "(ii)"),
                ("M2 Steps 附範例輸出", "## Steps 附範例輸出", "(ii)"),
                ("M3 步驟 Configuration", "## 步驟 Configuration", "(ii)"),
                ("M4 30 天學習 workflow", "## 30 天學習 workflow", "(i)")]:
    leg(l, h, w)

print("\n# ---- (b3) 全形標點定語 + ambiguity resolutions (Z-C②)")
for l, h, w, note in [
        ("F1 步驟（示例）", "## 步驟（示例）", "(ii)", ""),
        ("F2 步驟：輸出範例", "## 步驟：輸出範例", "(ii)", ""),
        ("F3 步驟＼示例＼", "## 步驟＼示例＼", "(ii)", ""),
        ("F4 安裝步驟（配置） OUT-in-qual -> RESOLVED (ii)", "## 安裝步驟（配置）", "(ii)", "Z-C② qualifier-domain"),
        ("F5 Steps (configuration) Latin twin -> (ii)", "## Steps (configuration)", "(ii)", "script-invariance")]:
    leg(l, h, w, note)

print("\n# ---- (b4) 簡繁 dual-literal legs (Z-C③; G1/G3 RE-PINNED by script-invariance)")
for l, h, w, note in [
        ("G1 安装步骤 -> (i) (was (ii) miss-by-orthography)", "## 安装步骤", "(i)", "re-pin: trad twin 安裝步驟 is (i)"),
        ("G2 循环依赖检查 -> (ii) unchanged", "## 循环依赖检查", "(ii)", ""),
        ("G3 版本记录 -> (iii) (was (ii) miss-by-orthography)", "## 版本记录", "(iii)", "re-pin: trad twin 版本記錄 is (iii) via C-arm R3")]:
    leg(l, h, w, note)

print("\n# ---- (c) CROSS-SCRIPT TWIN LAWS (opencc-derived; script-invariance)")
try:
    import opencc
    s2t = opencc.OpenCC("s2t").convert
    t2s = opencc.OpenCC("t2s").convert
    n_twin = 0
    for base_leg in CE + [("P1", "## 安裝步驟", "(i)")] + [
            ("G1x", "## 安装步骤", "(i)"), ("G2x", "## 循环依赖检查", "(ii)"),
            ("G3x", "## 版本记录", "(iii)"), ("F4x", "## 安裝步驟（配置）", "(ii)")]:
        label, h, w = base_leg[0], base_leg[1], base_leg[2]
        for fn, tag in ((t2s, "t2s"), (s2t, "s2t")):
            ht = "## " + fn(h[3:])
            got, rule = classify(ht, "V4")
            n_legs += 1
            ok = got == w
            n_pass += ok
            n_twin += 1
            if ok:
                print(f"  [PASS] twin[{tag}] {label:40s} {ht!r:36s} class={got}")
            else:
                fails.append((f"twin[{tag}] {label}", ht, got, w, rule))
                print(f"  [FAIL ] twin[{tag}] {label:40s} {ht!r:36s} class={got} (want {w}) via {rule}")
    print(f"  (twin legs: {n_twin}; both script arms of every CJK leg scored)")
except ImportError:
    print("  [SKIP] opencc unavailable — twin section not scored")

# ---------------------------------------------------------------- trial table
print("\n# ---- (T) TRIAL TABLE: variants V0..V4 over the same scored corpus")
# rebuild corpus programmatically: all synthetic legs above + real corpus
trial_corpus = list(CE) + [
    ("P1", "## 安裝步驟", "(i)"), ("P2", "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
    ("P3", "## 掃描流程", "(i)"), ("P4", "## 流程", "(i)"),
    ("B1", "## 驱动程序", "(ii)"), ("B2", "## 驅動程序", "(ii)"), ("B3", "## 執行程序", "(ii)"),
    ("M1", "## Workflow 步驟配置", "(ii)"), ("M2", "## Steps 附範例輸出", "(ii)"),
    ("M3", "## 步驟 Configuration", "(ii)"), ("M4", "## 30 天學習 workflow", "(i)"),
    ("F1", "## 步驟（示例）", "(ii)"), ("F2", "## 步驟：輸出範例", "(ii)"),
    ("F3", "## 步驟＼示例＼", "(ii)"), ("F4", "## 安裝步驟（配置）", "(ii)"),
    ("F5", "## Steps (configuration)", "(ii)"),
    ("G1", "## 安装步骤", "(i)"), ("G2", "## 循环依赖检查", "(ii)"), ("G3", "## 版本记录", "(iii)"),
]
trial_corpus += [(f"real:{b}:{ln}", "## " + t, ("(i)" if t in TRUE_PROCEDURAL else "non-(i)")) for b, ln, t, n in real]
trial_corpus += [(l, h, w) for l, h, w in LAT]

print(f"  {'variant':8s} {'PASS/M':>8s}  failing legs")
for v in ("V0", "V1", "V2", "V3", "V4"):
    npass, bad = 0, []
    for l, h, w in trial_corpus:
        got = classify(h, v)[0]
        ok = (got != "(i)") if w == "non-(i)" else (got == w)
        npass += ok
        if not ok:
            bad.append(l)
    m = len(trial_corpus)
    if bad:
        tail = "  ".join(bad[:12]) + (f"  (+{len(bad) - 12} more)" if len(bad) > 12 else "")
    else:
        tail = "no failing legs"
    print(f"  {v:8s} {npass:4d}/{m:<4d}  {tail}")

# ---------------------------------------------------------------- hygiene
print("\n# ---- (H) hygiene: s2t round-trip over the traditional-arm literals")
try:
    import opencc
    cc = opencc.OpenCC("s2t")
    t2s = opencc.OpenCC("t2s").convert
    bad = [w for w in IN_TRAD + OUT_TRAD + Q_TRAD + BLOCK_TRAD if cc.convert(w) != w]
    # dual-literal map audit: every trad entry's opencc t2s must equal its
    # declared simplified counterpart or the literal itself (shared form)
    mism = []
    for w in IN_TRAD + OUT_TRAD + Q_TRAD:
        want = SIMP.get(w, w)
        if t2s(w) != want:
            mism.append((w, t2s(w), want))
    for w in BLOCK_TRAD:
        want = BLOCK_S[BLOCK_TRAD.index(w)]
        if t2s(w) != want:
            mism.append((w, t2s(w), want))
    print(f"  traditional arms clean: {'YES' if not bad else 'CONTAMINATED: ' + str(bad)}")
    print(f"  dual-literal map == opencc t2s: {'YES' if not mism else 'MISMATCH: ' + str(mism)}")
    n_pass += (not bad) + (not mism)
    n_legs += 2
except ImportError:
    print("  [SKIP] opencc unavailable")

# ---------------------------------------------------------------- ruling
print("\n# ---- aggregate + ruling")
print(f"  scored legs: {n_legs}  PASS: {n_pass}  FAILS: {len(fails)}")
for l, h, got, want, rule in fails:
    print(f"  FAIL: {l} heading={h!r} got={got} want={want} via {rule}")
ruling = "CJK: ALL GREEN (Z-C V4 amendment)" if not fails else "CJK: amendment NOT clean -> further Z-round required"
print("\n# ---- ruling line (output contract)")
print(ruling)
sys.exit(1 if fails else 0)
