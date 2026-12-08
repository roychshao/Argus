#!/usr/bin/env python3
"""pivot-migration REV5 / F-E closed 3-class classifier probe (design-time, READ-ONLY).

Transcribes the REV5 §3 rule set (word-boundary / full-phrase matching of the
three CLOSED sets, plus structural preconditions) and runs it over the eight
owner-named control strings plus the two true-skill shapes (REV4 P-S10).
Prints one verdict line per fixture. Zero deps beyond stdlib; touches no repo
state. Expected outputs are pinned in
docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev5.md §3.4.

Matching law (the REV5 fix of REV4 §3.2's substring defect):
  * Latin-script set entries match only as FULL WORDS / FULL PHRASES
    (token equality / consecutive-token equality, case-folded) — never as a
    substring.  "Steps" hits; "Stepsize" does NOT; "Preprocessing" does NOT
    hit "process".
  * CJK set entries match as contiguous CJK substring (no word segmentation
    exists in raw text; the owner-named negative controls are all Latin; the
    教學循環 ⊃ 循環 true-hit of P-S10 requires substring — asymmetry is
    stated and justified in the design doc, not hidden).
"""
import re
import sys

# ---- closed sets (verbatim REV5 §3.2; adding a word = contract event) ----
IN = ["steps", "workflow", "procedure", "process", "playbook", "loop", "cycle",
      "步驟", "流程", "程序", "循環", "手順"]
OUT = ["changelog", "release notes", "version history", "changes",
       "configuration", "config", "settings",
       "變更記錄", "版本記錄", "日誌", "設定", "配置"]
Q = ["sample", "output", "example", "demo", "screenshot",
     "範例", "樣本", "輸出", "示例"]

LATIN_RE = re.compile(r"[a-z0-9]+")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def latin_tokens(text):
    return LATIN_RE.findall(text.lower())


def hit(entry, text):
    """Full-word/full-phrase (Latin) or contiguous-substring (CJK) match."""
    low = text.lower()
    if CJK_RE.search(entry):
        return entry in low                       # CJK: contiguous substring
    toks = latin_tokens(low)
    phrase = entry.split()
    if len(phrase) == 1:
        return phrase[0] in toks                  # token equality, not substring
    return any(toks[i:i + len(phrase)] == phrase
               for i in range(len(toks) - len(phrase) + 1))


def split_qualifier(heading):
    """H_core = heading with ALL parenthesised qualifiers stripped; H_qual = stripped text."""
    quals = re.findall(r"[(（]([^)）]*)[)）]", heading)
    core = re.sub(r"[(（][^)）]*[)）]", "", heading)
    return core.strip(), " ".join(quals).strip()


def classify(heading):
    """REV5 §3.2 rules R2-R5 (R0 structural precondition assumed satisfied by fixture)."""
    core, qual = split_qualifier(heading)
    in_core = any(hit(w, core) for w in IN)
    out_core = any(hit(w, core) for w in OUT)
    qual_q = any(hit(w, qual) for w in Q) if qual else False
    core_q = any(hit(w, core) for w in Q)
    if in_core and out_core:
        return "(ii)", "R2 IN∧OUT simultaneous (no preemptive exclusion)"
    if out_core:
        return "(iii)", "R3 OUT-only exclusion hit"
    if in_core:
        if qual_q or core_q:
            return "(ii)", "R4 IN hit blocked by Q qualifier (trap)"
        return "(i)", "R4 clean IN hit -> declared steps"
    return "(ii)", "R5 no closed-set signal -> honest uncertain"


# ---- fixtures: the 8 owner-named controls + true-skill shapes + aggregates ----
FIXTURES = [
    # (label, heading (as it appears in SKILL.md), expected class)
    ("C1 Steps hits (positive)",            "## Steps",                     "(i)"),
    ("C2 Stepsize must NOT hit (neg)",      "## Stepsize",                  "(ii)"),
    ("C3 Preprocessing must NOT hit (neg)", "## Preprocessing",             "(ii)"),
    ("C4 Changelog -> iii (neg-excl)",      "## Changelog",                 "(iii)"),
    ("C5 Configuration -> iii (neg-excl)",  "## Configuration",             "(iii)"),
    ("C6 Workflow Configuration -> ii",     "## Workflow Configuration",    "(ii)"),
    ("C7 Steps (sample output) -> ii trap", "## Steps (sample output)",     "(ii)"),
    ("C8 IN/OUT simultaneous -> ii",        "## Process Changes",           "(ii)"),
    ("T1 true skill: ## Procedure",         "## Procedure",                 "(i)"),
    ("T2 true skill: 教學循環＋定語",       "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
]

# multi-class-(i) aggregate law (REV4 §3.2 彙總律, unchanged): >=2 class-(i)
# lists => not_established, lists NEVER concatenated. Simulated over ## Steps + ## Workflow.
AGG = [("A1 two class-(i) lists", ["## Steps", "## Workflow"], "not_established (no concat)"),
       ("A2 one (i) + one (iii)", ["## Steps", "## Changelog"], "established"),
       ("A3 zero (i) + one (ii)", ["## Stepsize"], "not_established + candidates[]")]

rc = 0
print("# REV5 F-E classifier probe — verdicts (heading fixtures)")
for label, heading, want in FIXTURES:
    got, rule = classify(heading)
    ok = "OK " if got == want else "FAIL"
    rc += (got != want)
    print(f"  [{ok}] {label:38s} heading={heading!r:50s} class={got:5s} (want {want}) via {rule}")

print("# REV5 F-E aggregate-law probe (class-count summary)")
for label, headings, want in AGG:
    cls = [classify(h)[0] for h in headings]
    n1, n2 = cls.count("(i)"), cls.count("(ii)")
    got = ("established" if n1 == 1 else
           "not_established (no concat)" if n1 >= 2 else
           "not_established + candidates[]" if n2 >= 1 else "no step claim")
    ok = "OK " if got == want else "FAIL"
    rc += (got != want)
    print(f"  [{ok}] {label:38s} classes={cls} -> steps: {got} (want {want})")

sys.exit(1 if rc else 0)
