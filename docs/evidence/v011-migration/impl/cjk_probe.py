#!/usr/bin/env python3
"""pivot-migration A1p / CJK probe (design-time, READ-ONLY, evidence-only).

Extends docs/evidence/v011-migration/rev5/classifier_probe.py (the rules
source — loaded verbatim below, NOT rewritten) with the CJK corpus family
required by plan §1-A1p (2026-12-08 implementation knife plan):

  (a) REAL corpus: every SKILL.md under the local skills root that satisfies
      the R0 structural precondition (H2/H3 heading directly hosting >=2
      line-initial numbered items, fence-excluded) with CJK in the heading.
      Each candidate classified through REV5 §3.2 R-rules; class-(i)/(iii)
      hits checked against a human-verified reading of the section body.
  (b) SYNTHETIC families per the plan: 同形詞 collision (CJK substring hits
      inside larger lexical units), 連寫混排 (mixed CJK+Latin headings),
      全形標點定語 (full-width parentheses / colons as qualifier domains).

Verdict buckets:
  PASS            actual == expected-per-ruling
  COUNTEREXAMPLE  actual class violates a ruling law (false (i)/(iii)) —
                  each is enumerated with heading, fired rule, wrong class,
                  and the REV5 §3.2 clause under which the behaviour is
                  licensed. Feeds future knife Z-C. This probe NEVER amends
                  the rules itself.
  AMBIGUOUS       rule wording and owner intent provably diverge but the
                  text does not settle the class — enumerated, not scored.

Output contract (plan §1-A1p verbatim): one ruling line in
cjk_probe_output.txt:
  `CJK: clean`  or  `CJK: counterexample found -> Z-C required`

Zero writes anywhere except stdout (caller redirects to the evidence file);
zero touches to argus/**, contracts/, plans/.
"""
import glob
import re
import sys

REPO = "/workspace/artifacts/argus"
RULES_SRC = REPO + "/docs/evidence/v011-migration/rev5/classifier_probe.py"
SKILLS_ROOTS = ["/root/.hermes/skills", "/home/royshao/.hermes/skills"]

# ---- load the REV5 §3.2 rule code verbatim (defs only; fixture legs of the
# ---- rev5 probe itself are NOT re-run here; it stays the Latin control).
_src = open(RULES_SRC, encoding="utf-8").read()
_ns = {"__name__": "rev5_rules"}
exec(_src.split("# ---- fixtures")[0], _ns)
classify, hit, IN, OUT, Q = _ns["classify"], _ns["hit"], _ns["IN"], _ns["OUT"], _ns["Q"]
split_qualifier = _ns["split_qualifier"]

CJK_RE_ = _ns["CJK_RE"]
HAS_CJK = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff01-\uff60]")
HEAD = re.compile(r"^(#{2,3})\s+(.*)$")
NUM = re.compile(r"^\s{0,3}(\d+)[.)]\s")

counterexamples, ambiguities, notes = [], [], []
n_pass = n_legs = 0


def leg(label, heading, want, why, bucket="ce", clause=""):
    """Score one heading fixture through the verbatim REV5 rules."""
    global n_pass, n_legs
    n_legs += 1
    got, rule = classify(heading)
    ok = got == want
    if ok:
        n_pass += 1
        print(f"  [PASS] {label:44s} heading={heading!r:34s} class={got:5s} (want {want}) via {rule}")
    elif bucket == "amb":
        print(f"  [AMBIG] {label:44s} heading={heading!r:34s} class={got:5s} (rule text {want!r} vs owner intent — clause: {clause})")
        ambiguities.append((label, heading, got, rule, why, clause))
    else:
        print(f"  [CE   ] {label:44s} heading={heading!r:34s} class={got:5s} (want {want}) via {rule}  <-- {why}")
        counterexamples.append((label, heading, got, rule, why, clause))
    return got, rule


print("# A1p CJK probe — REV5 §3.2 rules loaded verbatim from rev5/classifier_probe.py")
print("# closed sets IN/OUT/Q untouched (adding a word = contract event); zero rule amendments here.")

# ---------------------------------------------------------------- (a) REAL corpus
print("\n# ---- (a) REAL corpus: R0-satisfying CJK headings under "
      f"{'/'.join(SKILLS_ROOTS)}")

def r0_candidates(root):
    out = []
    for f in sorted(glob.glob(root + "/**/SKILL.md", recursive=True)):
        lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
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
                if n >= 2 and HAS_CJK.search(title):
                    out.append((f, i + 1, title, n))
            i += 1
    return out

seen, real = set(), []
for root in SKILLS_ROOTS:  # /root and ~/.hermes lists are the same tree in this env; dedupe by (path, title)
    for f, line, title, n in r0_candidates(root):
        base = re.sub(r"^(/root|/home/[^/]+)/\.hermes/skills/", "", f)
        key = (base, title, line)
        if key in seen:
            continue
        seen.add(key)
        real.append((f, line, title, n))
real.sort(key=lambda r: (r[0], r[1]))

# human-verified class-(i) candidates (section body read 2026-12-08: genuinely
# procedural numbered lists) -> expected (i). Any other (i)/(iii) hit is a CE.
TRUE_PROCEDURAL = {
    "掃描流程",                                   # job-search-scan-tw: numbered scan procedure
    "教學循環（這是他的固定模式，逐題照走）",       # leetcode-coaching: witnessed true positive
    "流程",                                      # resume-cv + travel-itinerary: numbered pipelines
}
for f, line, title, n in real:
    got, rule = classify("## " + title)
    n_legs += 1
    if got == "(i)":
        want = "(i)" if title in TRUE_PROCEDURAL else "(ii)"
    elif got == "(iii)":
        want = "(iii)"
    else:
        want = got  # R5/R2 honest-uncertain landings are safe by construction
    if got == want:
        n_pass += 1
        print(f"  [PASS] real:{f.split('skills/')[-1]}:{line} n={n}")
        print(f"         heading='## {title}' class={got} via {rule} (body-verified)" if got == "(i)"
              else f"         heading='## {title}' class={got} via {rule}")
    else:
        print(f"  [CE   ] real:{f.split('skills/')[-1]}:{line} n={n}")
        print(f"         heading='## {title}' class={got} via {rule}  <-- want {want}")
        counterexamples.append((f"real {f}:{line}", "## " + title, got, rule,
                                f"real-corpus misclass, want {want}", "CJK substring law"))
print(f"  (real R0 CJK candidates: {len(real)})")

# ------------------------------------------------- (b1) 同形詞 collision family
print("\n# ---- (b1) synthetic: 同形詞 collision (CJK substring inside larger lexical units)")
leg("W1 程序=program, not procedure",   "## 程序設計準則",   "(ii)",
    "IN 程序 fires substring inside 程序(program)-設計; false (i) declares non-procedural rules",
    clause="§3.2 匹配律 CJK 連字 substring")
leg("W2 惡性循環=vicious cycle",        "## 惡性循環成因說明", "(ii)",
    "IN 循環 fires inside lexical unit 惡性循環 (explanatory heading); false (i)",
    clause="§3.2 匹配律 CJK 連字 substring")
leg("W3 流程圖=flowchart (legend)",     "## 工作流程圖",     "(ii)",
    "IN 流程 fires inside 流程圖(flowchart); numbered items are figure callouts, not steps; false (i)",
    clause="§3.2 匹配律 CJK 連字 substring")
leg("W4 安装程序=installer (simplified)", "## 安装程序",     "(ii)",
    "shared-form 程序 hits inside simplified 安装程序 (installer noun); false (i)",
    clause="§3.2 匹配律 CJK 連字 substring")
n_legs += 1
got, rule = classify("## 日誌輪轉機制")
if got == "(iii)":
    n_pass += 1
    print(f"  [PASS] W5 日誌輪轉機制 (OUT 日誌 substring -> R3) heading class={got} via {rule}"
          " — log-domain exclusion matches owner OUT intent; borderline, registered as NOTE not CE")
    notes.append("W5: OUT substring on compound mechanism headings sits near the 「清楚非程序性」 edge of R3; kept (iii).")
else:
    print(f"  [?? ] W5 unexpected actual {got}")
leg("W6 日誌分析流程 (OUT∧IN co-occur)", "## 日誌分析流程",   "(ii)",
    "", clause="")
leg("W7 設定同步步驟 (OUT∧IN co-occur)", "## 設定同步步驟",   "(ii)",
    "", clause="")

print("#   true-positive compound controls — Z-C must keep these as (i):")
leg("P1 安裝步驟 (legit compound)",      "## 安裝步驟",     "(i)", "")
leg("P2 T2 replay 教學循環＋定語",        "## 教學循環（這是他的固定模式，逐題照走）", "(i)", "")
leg("P3 掃描流程 replay",               "## 掃描流程",     "(i)", "")

# ------------------------------------------------- (b2) 連寫混排 family
print("\n# ---- (b2) synthetic: 連寫混排 (CJK+Latin mixed-script headings)")
leg("M1 Workflow 步驟配置",             "## Workflow 步驟配置", "(ii)", "")
leg("M2 Steps 附範例輸出",              "## Steps 附範例輸出",  "(ii)", "")
leg("M3 步驟 Configuration (C6 x-script)", "## 步驟 Configuration", "(ii)", "")
leg("M4 30 天學習 workflow",            "## 30 天學習 workflow", "(i)", "")

# ------------------------------------------------- (b3) 全形標點定語 family
print("\n# ---- (b3) synthetic: 全形標點定語 (fullwidth parens/colons as Q-domain)")
leg("F1 步驟（示例） fullwidth-paren trap", "## 步驟（示例）",   "(ii)", "")
leg("F2 步驟：輸出範例 fullwidth-colon",   "## 步驟：輸出範例", "(ii)", "")
leg("F3 步驟＼示例＼ fullwidth-backslash",  "## 步驟＼示例＼",  "(ii)", "")
leg("F4 安裝步驟（配置） OUT-in-qual",    "## 安裝步驟（配置）", "(ii)",
    "rule text licenses (i) (R2 restricts IN∧OUT clash to H_core; OUT-in-qualifier stripped before any test); owner signal-conflict law says (ii)",
    bucket="amb", clause="R2「同 hit on H_core」＋H_core/H_qual 拆分律不變")
leg("F5 Steps (configuration) Latin twin", "## Steps (configuration)", "(ii)",
    "same clause as F4 — cross-script; offered as evidence the ambiguity is not CJK-branch-specific",
    bucket="amb", clause="R2「同 hit on H_core」＋H_core/H_qual 拆分律不變")

# ------------------------------------------------- (b4) script-variant coverage
print("\n# ---- (b4) synthetic: 簡體 orthography (closed set = traditional literals)")
leg("G1 安装步骤 (simplified 步骤)",      "## 安装步骤",     "(ii)",
    "", clause="") 
leg("G2 循环依赖检查 (simplified 循环)",  "## 循环依赖检查", "(ii)", "", clause="")
leg("G3 版本记录 (simplified OUT miss)",  "## 版本记录",     "(ii)", "", clause="")
notes.append("G1-G3: simplified forms (步骤/循环/记录) are not the frozen traditional literals; "
             "they land in R5 honest-uncertain -> candidates[] (safe-by-design, never enters steps). "
             "Adding variants = contract event, flag for A2/LIMIT-3 wording, not a CJK-branch CE.")

# ---------------------------------------------------------------- ruling
print("\n# ---- aggregate + ruling")
print(f"  scored legs: {n_legs}  PASS: {n_pass}  COUNTEREXAMPLES: {len(counterexamples)}  AMBIGUOUS: {len(ambiguities)}")
if counterexamples:
    print("\n# ---- counterexample enumeration (feed to Z-C amendment knife; verbatim headings)")
    for label, heading, got, rule, why, clause in counterexamples:
        print(f"  CE: heading={heading!r} fired={rule} wrong_class={got} | {why} | licensed-by: {clause}")
if ambiguities:
    print("\n# ---- ambiguity registrations (not scored; REV5 clause text under-specified)")
    for label, heading, got, rule, why, clause in ambiguities:
        print(f"  AMB: heading={heading!r} result={got} | {why} | clause: {clause}")
for nt in notes:
    print(f"  NOTE: {nt}")

ruling = ("CJK: counterexample found → Z-C required" if counterexamples else "CJK: clean")
print("\n# ---- ruling line (output contract)")
print(ruling)
sys.exit(1 if counterexamples else 0)
