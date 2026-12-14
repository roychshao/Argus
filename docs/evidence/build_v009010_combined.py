#!/usr/bin/env python3
# Argus v0.0.9 + v0.0.10 combined-report knife — HTML/PDF generator (self-contained, re-runnable byte-identical)
# Usage: python3 docs/evidence/build_v009010_combined.py
# Re-run conditions: the two branch tips and all screenshot files as this script claims; any product-code move = this file void, must re-pin.
import base64, hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_HTML = os.path.join(ROOT, "docs/evidence/argus-v009-010-combined-report.html")

# ------------------------------------------------------------- pins ----
# Re-pin knife four (12/07, v0.0.10.1 patch-insert landed): owner 12/07 attribution ruling
# "belongs to 0.0.10.1" — post-approval knife group M6–M9 + P-093/P-094 (+ P-094 close knife
# 41bc05d + docs 80b3b88, ROADMAP v0.0.11 opening section cadfbbd, patch-insert trio 1a8e13a,
# close-out docs eb71cc3 + ledger ad32c34, golden corroboration 9f3cdaa) enter the version via
# patch-insert = tag v0.0.10.1 (local annotated, peel = 9f3cdaa = heads/v0.0.10 current tip).
# Part-four table owner-pending rows turn CLOSED; knife-three original preserved truthfully in
# git history.
# Re-pin knife three (12/07, M9 Relations fold + U1 six-plane figure re-shoot absorbed): on top
# of knife two, add untagged post-approval knife M9 (086c49a, web-plane fold + evidence plane);
# tip10 re-pinned = M9 code-knife tip (this knife's own docs-only landing passed via the escape
# hatch). Knife-two original preserved truthfully in git history.
# tip re-check changed to peel form (branch and tag same name = rev-parse ambiguity would read
# the tag object sha; v0.0.10.1 has no same-name branch, but per convention re-check uniformly
# in peel form).
PINS = dict(
    tip9="aca24385dfc56a6390bbfc10b0affd53915d6ba9",          # tag v0.0.9 (peel)
    tag10="ec4c1b5bcc99b89ee50c58424e15e5a05c272401",          # tag v0.0.10 (peel = approval lineage)
    tag101="9f3cdaadc195e683d43f214d63b04b3449174958",         # tag v0.0.10.1 (peel = patch-insert close-out tip)
    tip10="9f3cdaadc195e683d43f214d63b04b3449174958",          # heads/v0.0.10 branch tip (on-disk current = v0.0.10.1 tip)
    openapi="bfea40b99ea4e57d8f5cb1df9742d2ddcacff69228f4a0ec216bf4f9a181ec3b",
    appbase9="d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590",
    appbase10="e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a",
    appbase101="91c8ba48d3a245be6580be7a75f46bfc4ba03c93b8eb445706d7b3082d8da8b9",  # trio 1a8e13a re-pin
    golden="e4b868bc2fc46ba7d3cc7d2b4f39b399f046bf5f84524932deed5086826084e9",        # M2 4-way proof roster
    golden_now="1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2",    # post-approval current pin (M7 = M8 each re-run unchanged; v0.0.10.1 tip swap-leg rebuild matches)
)
# On-disk actual re-check (this disk, this knife): peeled tags + branch tip + openapi sentinel + GOLDEN x3 + corroboration
for k, cmd in {
    "tip9": "git rev-parse v0.0.9^{commit}", "tag10": "git rev-parse v0.0.10^{commit}",
    "tag101": "git rev-parse v0.0.10.1^{commit}",
    "tip10": "git rev-parse heads/v0.0.10",
    "openapi": "sha256sum contracts/argus.openapi.yaml",
}.items():
    got = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True).stdout.split()[0]
    if k == "tip10" and got != PINS[k]:
        # Convention: the report knife's own docs-only landing pushes the branch tip forward — the pass
        # conditions are: pinned tip is an ancestor of current disk AND zero byte change to argus/web/contracts/tests.
        anc = subprocess.run(f"git merge-base --is-ancestor {PINS['tip10']} {got}",
                             shell=True, cwd=ROOT).returncode == 0
        zero = subprocess.run(f"git diff --stat {PINS['tip10']}..{got} -- argus web contracts tests",
                              shell=True, cwd=ROOT, capture_output=True, text=True).stdout.strip() == ""
        if not (anc and zero):
            sys.exit(f"tip10 moved WITHOUT docs-only guarantee (ancestor={anc}, zero-code-diff={not zero}) — this file must re-pin, refuse to produce")
        continue
    if got != PINS[k]:
        sys.exit(f"PIN MISMATCH {k}: disk={got} != build-pin={PINS[k]} — this file must re-pin, refuse to produce")
if open(os.path.join(ROOT, "docs/evidence/v010-m2/GOLDEN.sha256")).read().strip() != PINS["golden"]:
    sys.exit("GOLDEN manifest mismatch (M2 4-way roster) — refuse")
for m in ("v010-m7", "v010-m8"):   # Empirical anchor for post-approval knife group zero wire drift: the two knives' GOLDEN current pins must be equal
    if open(os.path.join(ROOT, f"docs/evidence/{m}/GOLDEN.sha256")).read().strip() != PINS["golden_now"]:
        sys.exit(f"GOLDEN.sha256 mismatch in {m} — post-approval golden-standard drift claim does not hold, refuse to produce")
# v0.0.10.1 close-out re-check corroboration (9f3cdaa): the 43/44-leg claim file must contain the current-pin hash — absent = refuse to produce
_reverify = os.path.join(ROOT, "docs/evidence/v010-101/golden-reverify.txt")
if not (os.path.exists(_reverify) and PINS["golden_now"] in open(_reverify).read()):
    sys.exit("golden-reverify.txt absent or does not contain current pin 1bfc11af — 43/44 label-leg claim has no corroboration, refuse to produce")

# ------------------------------------------------------- screenshots ----
SHOTS = [  # (path, figid) — each file's sha goes into the roster table
    ".superpowers/h2-probe/task-hierarchy-d1440.png",
    ".superpowers/h2-probe/task-hierarchy-drill.png",
    ".superpowers/h2-probe/task-hierarchy-list-m390.png",
    "docs/evidence/v010-m9/shots/u1r-03-task-provenance-1440.png",
    "docs/evidence/v009-w1/before_rework_run_1440.png",
    "docs/evidence/v009-w1/after_rework_expanded_1440.png",
    "docs/evidence/v009-w1/before_rail_1440.png",
    "docs/evidence/v009-w1/after_rail_lanes_1440.png",
    "docs/evidence/v010-m9/shots/u1r-05b-dense-fan-1440.png",
    "docs/evidence/v010-m9/shots/u1r-06-laneless-caption-1440.png",
    "docs/evidence/v010-m9/shots/u1r-01-dashboard-1440.png",
    "docs/evidence/v010-m9/shots/u1r-02-rundetail-1440.png",
    "docs/evidence/v010-m9/shots/u1r-07-empty-partial-1440.png",
    "docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png",
    "docs/evidence/v009-n1/n1-03-wtseg-390-track.png",
    "docs/evidence/v010-m4/m4-before-task-1440.png",
    "docs/evidence/v010-m4/m4-after-task-1440.png",
    "docs/evidence/v010-m4/m4-before-task-390.png",
    "docs/evidence/v010-m4/m4-after-task-390.png",
    "docs/evidence/v010-m5/m5-before-rundetail-1440.png",
    "docs/evidence/v010-m5/m5-after-rundetail-1440.png",
    "docs/evidence/v010-m5/m5-after-click-raw-events-1440.png",
    "docs/evidence/v010-m5/m5-after-strip-390.png",
    "docs/evidence/v010-m6/m6-before-recognized-1440.png",
    "docs/evidence/v010-m6/m6-after-recognized-1440.png",
    "docs/evidence/v010-m6/m6-before-noprofile-1440.png",
    "docs/evidence/v010-m6/m6-after-noprofile-1440.png",
    "docs/evidence/v010-m6/tile-after-recognized-verification.png",
]
def img_tag(relpath, width=None):
    raw = open(os.path.join(ROOT, relpath), "rb").read()
    b64 = base64.b64encode(raw).decode()
    style = f' style="max-width:{width}cm"' if width else ""
    return f'<img src="data:image/png;base64,{b64}"{style}/>'
SHA = {}
for s in SHOTS:
    raw = open(os.path.join(ROOT, s), "rb").read()
    SHA[s] = (hashlib.sha256(raw).hexdigest()[:16], f"{len(raw):,} B")

def fig(relpath, caption, width=None):
    return (f'<figure><figcaption><b>Fig | {os.path.basename(relpath)}</b> (source = '
            f'<code>{os.path.dirname(relpath)}</code>) — {caption}</figcaption>'
            + img_tag(relpath, width) + "</figure>")

# ------------------------------------------------------------- body ----
CSS = """
@page { size: A4; margin: 12mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Noto Sans TC","PingFang TC","Microsoft JhengHei",
  -apple-system,sans-serif; font-size: 9.7pt; line-height: 1.42; color: #2d2a24;
  margin: 0; }
h1 { font-size: 19pt; margin: 0 0 4px; color: #3c3527; }
h2 { font-size: 13pt; margin: 16px 0 5px; color: #3c3527;
  border-bottom: 2px solid #b8ae97; padding-bottom: 3px; page-break-after: avoid; }
h3 { color: #504630; }
h4 { font-size: 9.8pt; margin: 8px 0 2px; page-break-after: avoid; }
p, li { margin: 4px 0; }
table { border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 5px 0; }
th, td { border: 1px solid #b8ae97; padding: 2px 5px; vertical-align: top;
  text-align: left; }
th { background: #efe8d4; }
code, .mono { font-family: "SF Mono",Consolas,monospace; font-size: 8.6pt;
  background: #f3efe2; padding: 0 3px; border-radius: 3px; overflow-wrap: anywhere; }
pre { font-family: "SF Mono",Consolas,monospace; font-size: 7.8pt; background: #f6f1e3;
  border: 1px solid #b8ae97; border-radius: 4px; padding: 6px 8px; margin: 5px 0;
  white-space: pre-wrap; overflow-wrap: anywhere; page-break-inside: avoid; }
figure { margin: 6px 0; page-break-inside: avoid; }
figure img { width: 100%; border: 1px solid #b8ae97; border-radius: 4px; }
figcaption { font-size: 8pt; color: #5c5242; margin-top: 3px; }
.meta { font-size: 9pt; color: #5c5242; }
.legend { background: #efe8d4; border-left: 4px solid #8a7a2a; padding: 6px 10px;
  font-size: 9pt; margin: 8px 0; }
.part { page-break-before: always; }
ul { padding-left: 18px; }
.ok { color: #4a5d23; font-weight: bold; }
.warn { color: #8a3324; font-weight: bold; }
blockquote { margin: 6px 0; padding: 6px 12px; border-left: 4px solid #7a6a3a;
  background: #f6f1e3; font-size: 9.6pt; }
"""

BUILD_PIN = (
    f"BUILD PIN: approval lineage = annotated tags (controller landed) v0.0.9 <code>{PINS['tip9'][:7]}</code>"
    f" (peel matches) + v0.0.10 <code>{PINS['tag10'][:7]}</code> (peel matches); patch-insert "
    f"v0.0.10.1 <code>{PINS['tag101'][:7]}</code> (peel matches = on-disk <code>heads/v0.0.10</code> current tip; "
    "attribution ruling = owner 12/07 \"belongs to 0.0.10.1\", see part-four table row 3). "
    "Sentinels at build time: <code>contracts/argus.openapi.yaml</code> sha256 "
    f"<code>{PINS['openapi'][:8]}…</code> (RE-PIN chain <code>041871c0…→f2d3aaac…(H1)→"
    "bfea40b9…(K1 current disk, this-disk recompute matches)</code>; v0.0.10 full chain incl. post-approval knife group + patch-insert zero byte change to openapi = RE-PIN exempt); "
    f"APP_BASE <code>{PINS['appbase9'][:8]}…</code> (v0.0.9) → <code>{PINS['appbase10'][:8]}…</code>"
    f" (v0.0.10) → <code>{PINS['appbase101'][:8]}…</code> (v0.0.10.1 trio 1a8e13a re-pin, only diff = version line); "
    "golden-standard M2 roster <code>docs/evidence/v010-m2/GOLDEN.sha256</code> = "
    f"<code>{PINS['golden'][:12]}…{PINS['golden'][-4:]}</code> (4-way byte-EQUAL); post-approval current pin "
    f"<code>v010-m7/v010-m8 GOLDEN.sha256</code> = <code>{PINS['golden_now'][:12]}…{PINS['golden_now'][-4:]}</code>"
    " (post-approval knife group every re-run same value = zero wire drift headline; v0.0.10.1 shipped tip live re-check = "
    "43/44 legs byte-for-byte equal, only differing leg = instance version-label leg (trio itself), swap-leg rebuild matches current pin — "
    "<code>docs/evidence/v010-101/golden-reverify.txt</code>, this script has verified that file is on register). "
    "<code>interpretation.PRODUCED_BY</code> deliberately kept at <code>@0.0.7.1</code>"
    " (\"stamp follows scan logic\" precedent — each version's scan zero change, full ruling in CHANGELOG sections). "
    "REGEN RULE: any tip move voids this file, must re-run via <code>docs/evidence/build_v009010_combined.py</code>"
    " (on-disk pin re-check mismatch = refuse to produce) + chromium --print-to-pdf. No tag, no merge, "
    "no approval flag flipped — release approval belongs to the owner."
)

HTML = f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<!-- BUILD PIN (machine): tags={PINS['tip9']}|{PINS['tag10']}|{PINS['tag101']} ; branch heads/v0.0.10={PINS['tip10']} ; openapi={PINS['openapi']} ; appbase9={PINS['appbase9']} ; appbase10={PINS['appbase10']} ; appbase101={PINS['appbase101']} ; golden={PINS['golden']} ; golden_now={PINS['golden_now']} -->
<title>Argus v0.0.9 + v0.0.10 — Complete Report of Features and Mechanisms</title>
<style>{CSS}</style></head><body>

<h1>Argus v0.0.9 + v0.0.10 — Complete Report of Features and Mechanisms</h1>
<p class="meta">baseline = approval lineage <code>aca2438</code> (tag <code>v0.0.9</code>) +
<code>ec4c1b5</code> (tag <code>v0.0.10</code> = approval-settlement tip, M1–M5 lineage) +
patch-insert <code>9f3cdaa</code> (tag <code>v0.0.10.1</code> = post-approval knife-group close-out tip, patch-insert
convention precedent v0.0.8.1, owner 12/07 attribution ruling "belongs to 0.0.10.1") ·
on-disk current branch tip <code>heads/v0.0.10 = 9f3cdaa</code> (= tag v0.0.10.1 peel) ·
produced 2026-12-07 ·
per owner 12/07 instruction "after 0.0.10 is done, combine 0.0.9+0.0.10 into one report for me" (format follows
<code>argus-v008-0081-combined-report</code> precedent).
<b>Approval status (12/07 settlement): Roy "approve 0.0.9, 0.0.10" — both versions personally approved</b>: ROADMAP ✅
flag flipped, CHANGELOG two section titles turn "personally-approved delivery"; <b>annotated tags on-disk re-check already on register</b>
(controller landed): <code>v0.0.9</code> peel = <code>aca2438</code>,
<code>v0.0.10</code> peel = <code>ec4c1b5</code> (tag notes "post-approval rulings
ride as later versions"), <code>v0.0.10.1</code> peel = <code>9f3cdaa</code> (local
annotated) — the post-approval M6/M7/M8 + P-093/P-094 + M9 knives are <u>not within the v0.0.10 approval tag line</u>,
<b>already attributed to <code>v0.0.10.1</code> via patch-insert per owner 12/07 ruling</b> (precedent v0.0.8.1, part-four table row 3
CLOSED; release trio <code>1a8e13a</code> = within the version-string redline exception protocol).
Lineage: v0.0.8 <code>a5998ac</code> → v0.0.8.1 <code>686cc89</code> (Roy 12/06 personally approved, tag on register) →
v0.0.9 <code>aca2438</code> (64 commits: 56 non-merge + 8 merge) → v0.0.10
<code>ec4c1b5</code> (knife group M1/M2 + M2-1 + wrap-up knife T4 + combined-report knife + M3 stop knife + M4
<code>8640720</code> / M5 <code>18497f8</code> micro-knife + approval-settlement knife) → post-approval → patch-insert
<code>9f3cdaa</code> (M6 <code>bab9956</code> / M7 <code>8676cc8</code> + merge
<code>5f1775e</code> / M8 <code>002ffb3</code> + merge <code>67b198c</code> + F-M8-1
<code>64762d2</code> / P-093 close knife <code>d19135b</code> / M9 Relations fold <code>086c49a</code>
+ figure re-shoot <code>0221206</code> / P-094 close knife <code>41bc05d</code> + register table <code>80b3b88</code> /
ROADMAP v0.0.11 opening section <code>cadfbbd</code> / patch-insert trio <code>1a8e13a</code> / close-out docs
<code>eb71cc3</code> + ledger <code>ad32c34</code> / golden corroboration <code>9f3cdaa</code>).
This file's HTML source = reproducible generation (see final section "Rebuild rules").</p>

<div class="legend">Reading guide: Part one = one-page overview (two versions one sentence + on-disk numbers); Part two = v0.0.9
<b>features chapter</b> (task hierarchy / rework analysis / workflow visualization / UI refinement / v-next account clearing /
runtime neutrality and MEP architecture convergence); Part three = v0.0.10 <b>mechanisms chapter</b> (profile contract six blocks /
superpowers PROFILE real code / derivator parameterization and bidirectional traps / golden-standard 4-way EQUAL / dual-arm portability /
M1 hole-closure record / M4·M5 UI honesty-plane micro-knife / post-approval knife group M6–M9 + P-093/P-094 = 3.8, already pinned v0.0.10.1);
Part four = open-items and risks table (truthfully listed, no hiding); self-check = traceability table + screenshot roster + rebuild rules.
All terms rest on the common foundation of <u>pure read-only derivation</u> (R-B iron law) and the <u>honesty law</u> (absent ≠ 0, never attribute);
every claim carries a <code>file:line</code>, screenshot number, or test name. UI screenshots are in English (site-wide English-ization ruling 2A/3A),
figure captions in Traditional Chinese.</div>

<div class="part"></div>
<h2>Part One · One-page overview</h2>
<p class="meta"><b>{BUILD_PIN}</b></p>

<h3>Two versions in one sentence</h3>
<ul>
<li><b>v0.0.9 (features version)</b> — turns "what tasks exist, how many rework rounds, what the workflow looks like" into an on-screen expandable
observation plane: task hierarchy (FK-only containment edges), rework three decisive signals, workflow lanes visualization,
§5 UI refinement, v-next register account clearing. <b>Pure READ plane</b>: zero new event kinds, collector / Event
Protocol zero change, adds <code>argus/tasks.py</code> + <code>argus/rework.py</code> two read-time
pure-derivation modules + RunDetail additive <code>tasks</code> / <code>rework</code> keys.</li>
<li><b>v0.0.10 (mechanisms version)</b> — turns the methodology layer from scattered code into <u>enshrined data</u>: Methodology Evidence
Profile (Strategy + Specification + Registry, SPL variability discipline; the word "Hybrid" retires) lands as
registry 6th slice, superpowers ported into the first complete Profile; acceptance <u>does not rely on claims</u>, relies on 44 endpoints
golden-standard <b>4-way byte-for-byte equality</b>. <b>Zero new-feature plane</b>: wire zero change, contracts pure append
§19/§20 = RE-PIN exempt (web plane: M1–T4 zero diff; approval-settlement knife recorded truthfully — M4/M5 two micro-knives separately touch
UI honesty plane, see 3.7). Post-approval knife group M6–M9 + P-093/P-094 already per owner 12/07 attribution ruling via patch-insert
<u>pinned as v0.0.10.1</u> (3.8; tag on register = <code>9f3cdaa</code>). MEP body (3.1–3.6) <b>zero UI change</b> — the feature face is entirely carried by Part Two
v0.0.9 §5.4 matrix 65 legs (real-machine plane = CHECKLIST item 5).</li>
</ul>

<h3>On-disk numbers (each version's wrap-up knife measured + post-approval knife group each knife's archived verdict — this report does not re-run the board, value sources cited item by item)</h3>
<table>
<tr><th>Gate</th><th>v0.0.8.1 baseline (combined-report R1 board)</th><th>v0.0.9 T4 (tag aca2438)</th><th>v0.0.10 tag line (tip ec4c1b5 = T4 + M4/M5)</th><th>Post-approval on-disk current (heads tip 9f3cdaa = tag v0.0.10.1: + M6–M9 + P-093/P-094 + trio)</th></tr>
<tr><td>pytest full board</td><td class="mono">963 passed + 4 skipped (main-tree reconciliation 966 + 1)</td><td class="mono">1039 passed + 0 skipped</td><td class="mono">1123 passed + 0 skipped ×2 count consistent (M4/M5 untouched — diff all in web)</td><td class="mono">1212 passed + 1 skipped (chain 1123→1136 (M7 + 13)→1204 (M8 + 68)→ + 6 (F-M8-1)→1210 + 1 (P-093 close knife measured)→<b>1212 + 1</b> (P-094 merge-trailer pin + 2); M9 / patch-insert trio = pytest untouched = close-out knife re-run same value; environmental skips counting differs slightly per knife, truthfully cite each knife's archived file)</td></tr>
<tr><td>vitest</td><td class="mono">812</td><td class="mono">971 / 39 files (chain 812→869→948→962→965→971, only increases never decreases)</td><td class="mono">988 / 40 files (chain 971→972 (M4)→988 (M5), zero loss)</td><td class="mono">1003 / 40 files (chain 988→991 (M6)→992 (M7)→992 (M8 web zero diff)→994 (P-093)→1003 (M9 fold pin + 9), zero loss; patch-insert trio zero web touch = constant)</td></tr>
<tr><td>golden-standard digest (44 endpoints)</td><td class="mono">n/a</td><td class="mono">n/a</td><td class="mono">e4b868bc…084e9 (M2 4-way EQUAL)</td><td class="mono"><b>1bfc11af…f231d2 unchanged throughout</b> (M7 BEFORE@33f369d×2 = AFTER×2; M8 before×2 = after×2; P-093 and M9 web-only RE-PIN exempt) — post-approval knife group <u>zero wire drift</u>; v0.0.10.1 shipped tip live re-check = <b>43/44 legs byte-for-byte equal, only differing leg = <code>/api/v1/instance</code> version-label leg (trio 0.0.10→0.0.10.1 itself), swap-leg rebuild matches current pin 1bfc11af</b> (<code>docs/evidence/v010-101/golden-reverify.txt</code>); the difference from the M2 roster = also the instance version-label leg (T4 trio legal move)</td></tr>
<tr><td>e2e trio</td><td class="mono">30 + 23 legs all green</td><td class="mono">30 + 23 + 44 legs ×2 all green</td><td class="mono">30×2 raw byte-equal / 23, 44 ×2 normalized byte-equal; M4/M5 each ran one more round all green</td><td class="mono">M6/M7/M8 each knife ×2 all green + M9 ×1 (v0081 30 / v5 23 / r5 44 legs = 97 legs); v0.0.10.1 close-out knife at shipped tip ×2 all green (byte-equal after normalization; m6/m7/m8/m9 trio + close-out archived)</td></tr>
<tr><td>tsc / build</td><td class="mono">0 errors / green</td><td class="mono">0 errors / 423.16 kB</td><td class="mono">0 errors / 423.45 kB (+ 0.29 kB = M4/M5 web plane, "same size" corroborating evidence truthfully invalidated)</td><td class="mono">0 errors / 422.09 kB (M6 dismantle ladder −1.9 kB then constant; M9 fold + 0.56 kB web plane, recorded truthfully; patch-insert trio zero web touch = constant)</td></tr>
<tr><td>release trio</td><td class="mono">0.0.8.1</td><td class="mono">0.0.9</td><td class="mono">0.0.10</td><td class="mono">0.0.10.1 (patch-insert trio <code>1a8e13a</code> — within the version-string redline exception protocol, precedent v0.0.8.1; APP_BASE same-knife re-pin e70d78ea…→91c8ba48…)</td></tr>
<tr><td>CONTRACT_VERSION / PRODUCED_BY</td><td class="mono">0.0.3 / @0.0.7.1</td><td class="mono">0.0.3 / @0.0.7.1 (deliberate)</td><td class="mono">0.0.3 / @0.0.7.1 (deliberate)</td><td class="mono">0.0.3 / @0.0.7.1 (deliberate — post-approval knife group + patch-insert scan logic still zero change, golden identity is the evidence; patch-insert does not bump contract = ADR-0004)</td></tr>
</table>
<p class="meta">Sources = <code>CHANGELOG.md</code> "on-disk" two sections (v0.0.9 / v0.0.10) +
<code>CHANGELOG.md</code> §v0.0.10.1 (patch-insert close-out section: board 1212 + 1 / 1003 verdict) +
post-approval knife ledger <code>docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md</code> each DONE line
+ each knife's archived file <code>docs/evidence/v010-m7/</code> / <code>v010-m8/</code>
(<code>gates-verdicts.txt</code> + <code>pytest-run2/3.txt</code> + <code>GOLDEN.sha256</code>) +
<code>.superpowers/sdd-v010/m6-report.md</code> / <code>p093-report.md</code> /
<code>m9-report.md</code> / <code>p094-report.md</code> (vitest 991 / 994 / 1003,
pytest 1210 + 1→1212 + 1 verdict — M9 / trio re-run same value). Golden-standard current pin 1bfc11af is directly re-checked by this build script
<code>v010-m7/v010-m8 two GOLDEN.sha256 equal and matching</code> + <code>v010-101/golden-reverify.txt
swap-leg rebuild claim on register</code> before passing.</p>

<h3>One sentence before→after</h3>
<p>On-disk curve: <b>966+1 → 1039 → 1123 → 1212+1</b> (pytest, zero loss); <b>812 → 971 → 988 → 994 → 1003</b> (vitest);
feature plane v0.0.9 adds three observation planes + clears one old account, mechanism plane v0.0.10 converges <code>≈4.0k LOC</code> of scattered methodology code
into <u>one auditable Profile module + one single adaptation point</u>, on-screen and wire not one byte changed
— until owner's two change orders (M4 remove misleading affordance, M5 fact-gate anchor navigation) touched <u>two
registered UI honesty planes</u> (3.7); post-approval knife group (M6 dismantle ladder + in-section order, M7 evidence-gate refactor,
M8 runner table 7→19, P-093 / P-094 close accounts, M9 Relations fold) again touched <u>three web planes + one global identification table</u>, wire still
zero drift (3.8: shipped tip re-check = 43/44 legs equal, only differing leg = instance version-label leg = trio itself).
Approval status: v0.0.9 / v0.0.10 two versions Roy 12/07 personally approved = tag on register; post-approval knife group already per owner 12/07
attribution ruling pinned as <b>v0.0.10.1</b>@<code>9f3cdaa</code> (patch-insert, tag on register).</p>

<div class="part"></div>
<h2>Part Two · v0.0.9 — Features (knife group N1/H1/H2/K1/W1/U1/F1 + design knives D1/D2)</h2>
<p class="meta">Scope canonical = <code>docs/instructions/2026-12-06-argus-v009-instruction.txt</code>
(owner 12/06 instruction five groups); knife ledger = <code>docs/superpowers/plans/2026-12-06-argus-v009-ledger.md</code>;
approval package = <code>docs/evidence/argus-v009-approval-package.&#123;html,pdf&#125;</code>.</p>

<h3>2.1 Task hierarchy (H1 backend + H2 UI)</h3>
<p><b>What it does</b>: the task tree of each run (identity = <code>stage_marker(plan_task)</code> +
<code>worker_spawned(goal_excerpt)</code> + superpowers descriptor refs) + containment edges + drill-down
to evidence. Three laws nail down the observation boundary (<code>CHANGELOG</code> v0.0.9 "law" section +
<code>contracts/semantic-pipeline.md</code> §16):</p>
<ul>
<li><b>Containment edges only accept FK</b>: the only source of parent edges = <code>worker_spawned</code> trace's
<code>worker_id</code>→<code>parent_worker_id</code> (normalizer session-FK walk,
<code>argus/adapters/hermes.py:287-315</code>). Name similarity, time adjacency, spawn order, same run,
prose declaration <u>never</u> generate edges = anti-inference six-form (mutation empirical, <code>tests/test_v009_h1_tasks.py</code>,
H1 four independent mutations die as designed).</li>
<li><b>Missing targets are not repaired, only stated</b>: cycles / duplicate id / missing target / conflicting parent edge rendered truthfully as unresolved +
data-quality warning, provenance preserved, not silently rearranged into a fake hierarchy.</li>
<li><b>fact gate ≠ methodology gate</b>: <code>tasks</code> key presence = the run has task fact — generic
(non-methodology) run with fact shows the tree plane; dependency edges in the current nine-kind vocabulary <u>zero carry</u> = always "Not observed"
standing sentence (minimal additive instrumentation <code>depends_on[]</code> proposal already registered, this version <u>does not do</u>).</li>
</ul>
{fig(".superpowers/h2-probe/task-hierarchy-d1440.png", "Tree plane (1440px): Task Hierarchy rendered with demo-42-r01 (recognized superpowers, tasks 5) — solid edges = FK-provable containment relations, not one generated by inference. H2 knife probe archived (<code>drive.py</code> same-round DOM geometry probe, branch <code>v0.0.9-h2</code>@<code>8be7c85</code> ).", 16)}
{fig(".superpowers/h2-probe/task-hierarchy-drill.png", "drill-down: task node expanded to evidence rows (mechanical / file-landed / claim-only three levels inherit v0.0.8.1 evidence law — self-report is still not evidence).")}
{fig(".superpowers/h2-probe/task-hierarchy-list-m390.png", "390px list fallback: narrow screen uses nested list plane (H2 ruling — 360px same law), Tree|List keyboard open/close + visible focus.", 8)}
{fig("docs/evidence/v010-m9/shots/u1r-03-task-provenance-1440.png", "task provenance plane (U1 §5.4 matrix leg). This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten): the source of each edge (session-FK reference) is auditable on-screen.", 16)}

<h3>2.2 Rework analysis (K1 + ReworkSection)</h3>
<p><b>What it does</b>: rework only accepts three <u>decisive signals</u> (everything else is not counted, §17 pure append):
① ledger <code>Task N: fix round R/5</code> line (v0.0.8.1 <code>LEDGER_LINES</code> same table same source —
<code>FIX_ROUND_RE</code> lives in <code>argus/evidence_grammar.py</code>, downstream zero re-parse, R15 extension);
② <code>order_notes</code> phase-rank retires (<code>argus/steps.py:189</code> = dashboard hotspot
same unit, equality pin); ③ verification failed→re-run chain (<code>derive_verifications</code>
kwarg <code>attempt_trace</code> default OFF = existing-call byte equality). linkage graded
confirmed / inferred; <b>no denominator no rate, cause never inferred</b> — standing note original
"Observed repetition; cause not inferred."</p>
{fig("docs/evidence/v009-w1/before_rework_run_1440.png", "before (v0.0.8.1 render baseline): rework is only one number in dashboard hotspot, run plane has no carry.", 15)}
{fig("docs/evidence/v009-w1/after_rework_expanded_1440.png", "after (W1 knife, tip <code>94a85af</code> ): run-level ReworkSection expanded — three lanes each with its own source, attempt sequence expandable to raw event verbatim.")}

<h3>2.3 Workflow visualization (W1 lanes + u1 plane after collision fix)</h3>
<p><b>What it does</b>: workflow phases (WORKFLOW descriptor) + <code>_worker_groups</code> +
<code>occurred_at</code> interval-overlap evidence → lanes plane = the <u>second plane</u> of the steps projection (rail left as-is).
Connection lexicon: solid line = explicit fact; sequence only runs along the time axis for positioning; <b>parallelism is only claimed where interval overlap is provable</b>; never from
adjacency create causal edges. task identity belongs to lane1 not hung on a lane → run-level plane carries the row.</p>
{fig("docs/evidence/v009-w1/before_rail_1440.png", "before: rail linear list — parallel delegation has no visual carry (v0.0.8.1 baseline).", 15)}
{fig("docs/evidence/v009-w1/after_rail_lanes_1440.png", "after: lanes — workers overlapping in the same window hang on parallel lanes; the honest sentence \"Parallelism not established\" states truthfully where intervals are unprovable (tip <code>94a85af</code> ).")}
<p><b>Collision fix (U1 P2-1)</b>: dense-fan exact same-edge bucketing once produced <b>18 overlap boxes</b> in demo-42-r01;
fix = <b>proximity bucketing</b> (threshold 34% = <code>.wf-node-slot</code> max-width law inference provably zero collision,
F1 MAJOR-1 source pin literal 34∪CSS equality pin + adversarial geometry fixture 6 tests — mutation 34→20 three planes hit red = teeth present).
demo collision <b>18→0</b>, collision legs switched to hit the demo body into the §5.4 matrix.</p>
{fig("docs/evidence/v010-m9/shots/u1r-05b-dense-fan-1440.png", "Post-fix dense fan plane. This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten): overlap boxes 0 (collision legs re-verified on current plane = 0).")}
{fig("docs/evidence/v010-m9/shots/u1r-06-laneless-caption-1440.png", "laneless honesty plane: when verification-retry falls <u>outside</u> any lane window, it states via caption, not force-stuffed into a lane (probe run = u1-laneless). This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten).")}

<h3>2.4 UI refinement (U1 §5 — reading order + render matrix)</h3>
<p>§5.2 reading order lands: rework + verification moved above artifacts (header zone numbering changed back to truth:
Verification = 4, Artifacts = 5 — reading order is <u>presentation order not zone number</u>); W1 P3 a–d all closed;
§5.4 render matrix <b>65 legs 0 RED</b> (five viewports 1440/1024/768/390/360: horizontal overflow 0, label overlap 0,
chip clipping 0; touch floor ≥40px; drawer / Tree|List keyboard open/close; dense plane 5/5 real mouse opens drawer).</p>
{fig("docs/evidence/v010-m9/shots/u1r-01-dashboard-1440.png", "dashboard (1440px): rework hotspot and workflow plane displayed side by side under same-source facts (equality pin: two planes same unit same number). This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten).")}
{fig("docs/evidence/v010-m9/shots/u1r-02-rundetail-1440.png", "RunDetail reading-order panorama current plane: Timeline→Methodology (identification card→task tree→facets column incl. <b>Relations fold disclosure row</b>)→Verification→Artifacts→Raw Events last. This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten).")}
{fig("docs/evidence/v010-m9/shots/u1r-07-empty-partial-1440.png", "honest mixed plane: steps present but rework key absent = \"No rework observed.\" + \"Parallelism not established\" — absent ≠ 0 on-screen (8KB minimal = truly honest empty state, not a crash plane).This plane has been <b>re-shot</b> at <code>086c49a</code> (current tip <code>9f3cdaa</code> web plane zero diff) (u1r_*, M4 affordance removal + M6 in-section order + M9 Relations fold all reflected; original image truthfully preserved in <code>docs/evidence/v009-u1/</code>, history not rewritten).", 12)}

<h3>2.5 v-next account clearing (N1)</h3>
<p>M-B4 (JSX line-wrap colon seamlessly adjoining), F-FIN-B1 (<code>ds-chip-label</code> ghost class — <u>delete</u> +
global class-guard defense line, incidentally surfacing ds-section / ds-tooltip two documented-negative = owner optional items
not touched without authorization), F-FIN-B2 (stale describe five→six) three cases delisted (commit + test/render <u>dual evidence</u> verified item by item,
<code>6b4d480</code>); wt-seg ≤390 slivers exception + zone-6 +10px trade-off review <u>maintains registration</u>
(reason for not absorbing has render evidence, not silent).</p>
{fig("docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png", "M-B4 fix plane: \"Non-workflow skills: Not observed\" has a space after the colon ({\" \"} carrier + render-text pin ×2).")}
{fig("docs/evidence/v009-n1/n1-03-wtseg-390-track.png", "wt-seg @390: 22px drawn + 40px transparent hit column — exception band rendered truthfully per v0.0.8 registration plane (review maintains, not delisted).", 10)}

<h3>2.6 Runtime neutrality and MEP architecture convergence (D1/D2 design knives + evaluation dual volumes)</h3>
<p>During v0.0.9 the owner separately dispatched an <u>out-of-scope evaluation knife</u> (noted truthfully): three architectures (adapter / declarative MEP /
hybrid) re-evaluation dual volumes = <code>docs/evidence/argus-mep-architecture-evaluation.pdf</code>
(<code>.superpowers/arch-eval-mep/report.md</code> + adversarial review <code>report-review.md</code>
"SOUND — only 3 precision fixes"). Core evaluation findings:</p>
<ul>
<li><b>"Hybrid" collapses into Strategy + Specification + Registry</b>: the live path has long <u>only ingested data</u>
— <code>runtimes_registry.py:73</code> only imports <code>SKILL_STEPS, WORKFLOW, _MARKER_RE</code>;
the adapter's <i>behavior</i> (<code>classify</code> / <code>detect_superpowers</code>) is not on the production path
(grep: no <code>.classify(</code> call originates outside <code>argus/adapters/</code>). "The adapter's name does not match its reality,
it is actually a registry-dispatched data bag" — hence the word "Hybrid" retires, SPL variability discipline finalized (owner 12/07 ratified).</li>
<li><b>microkernel formally REJECTED</b>: cites <code>argus/backend/runtimes_registry.py:31-33</code>
"What the registry is NOT — No template method, no plugin framework, no entry-point scanning"
+ anti-plugin ruling + fakeflow empirical evidence (81-line test-only module, zero Core edits to onboard a new methodology).</li>
<li><b>Design knives D1/D2 (code diff 0)</b>: ADR-0006 / contracts §18 / profile contract lands owner's
<u>six rulings</u> (table below); P-091/P-092 move from frozen into v0.0.10 governance.</li>
</ul>
<p><b>Six-rulings table (owner 12/06 design preset + 12/07 MEP finalized; original =
<code>docs/instructions/2026-12-06-v009-owner-decisions.txt</code>)</b>:</p>
<table>
<tr><th>#</th><th>Topic</th><th>Ruling (English verbatim gist)</th><th>Landing</th></tr>
<tr><td>1</td><td>Identity</td><td>Only accept Deterministic Fingerprint or Explicit Declaration</td><td>profile <code>identity</code> section = authoritative declaration plane (v0.0.10 §3.2)</td></tr>
<tr><td>2</td><td>Observation</td><td>Allow <code>grammar_scoped</code>, not restricted by whether identity is confirmed</td><td><code>OBSERVATION_GATES</code> two values (v0.0.10 wire branch leaves P-091 later knife)</td></tr>
<tr><td>3</td><td>Profile</td><td>Unified registration unit; blocks modular, optional, independently versioned</td><td>six blocks typed slots + register-time validate (§19)</td></tr>
<tr><td>4</td><td>Grammar conflict</td><td>Multiple profiles can render in parallel; preserve provenance; <b>zero automatic arbitration</b></td><td>conflict dual-list lineage (v0.0.8.1 4A) extension</td></tr>
<tr><td>5</td><td>UI</td><td>Methodology Identity and Observed Engineering Evidence clearly separated; partial evidence never presented as conformant</td><td>rail / drawer faceting + three-level shape+word dual encoding</td></tr>
<tr><td>6</td><td>External profile</td><td>Prefer research of SDD methodologies whose <u>data can actually be obtained</u> (Spec Kit / OpenSpec); do not fabricate evidence</td><td>Q6 = owner 12/07 order to pause ("don't do open spec, spec kit") = data decision, leaves P-091 exit condition</td></tr>
</table>
<p><b>Runtime neutrality law (owner 12/07 mid-course order, original "Profile cannot depend on runtime; the same profile
cannot only run through hermes")</b>: Profile only keys on the runtime-neutral canonical plane (args content, paths,
command text, ledger lines); runtime-specific vocabulary <u>only allowed</u> to live in runtime slice / read-path mapping (v0.0.6 vocabulary law).
The execution plane is fulfilled by v0.0.10 §20 + dual-arm golden standard (see 3.5).</p>
<p><b>A-1 settlement (12/07 owner ruling A, absorbed between T4 knives — steering recorded truthfully)</b>: r5 walker was once 41/44 —
3 red = ②/⑦ chrome probe hit 5 demo-corpus <code>goal_excerpt</code> task titles = <u>source-data rendering,
not UI copy degradation</u>. Ruling = probe gets <u>structural exemption</u> for the two data carriers <code>[data-testid="task-node"]</code> / <code>task-edges</code>
(3A lineage: run title = corpus data), other chrome/copy planes scanned as usual →
current <code>e2e_v008_r5</code> <b>44/44 ALL GREEN ×2</b> (ruling original entered in register <code>7d6df37</code>).</p>

<div class="part"></div>
<h2>Part Three · v0.0.10 — Mechanisms (MEP Phase 1: tag-line knife group M1 + M2 + M2-1 + wrap-up knife T4 + M3 stop knife + M4/M5 micro-knives + post-approval knife group M6–M9 / P-093/P-094 = patch-insert v0.0.10.1)</h2>
<p class="meta">Scope canonical = ROADMAP v0.0.10 sections ①–⑤ + <code>docs/architecture/
methodology-migration.md</code> §6-§8 + <code>docs/architecture/methodology-evidence-profile.md</code>;
knife ledger = <code>docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md</code>; M2 delivery report =
<code>docs/evidence/v010-m2/REPORT.md</code>. MEP body (3.1–3.6) <b>zero UI change</b>
(M1→T4 zero byte diff to <code>web/</code>) — the feature face is entirely carried by Part Two v0.0.9 §5.4 matrix
65 legs (real-machine plane = CHECKLIST item 5); before approval settlement the owner separately issued two UI honesty-plane
change orders = <b>M4/M5</b> (3.7, with new screenshots and archived files); the <b>M6/M7/M8 + P-093/P-094 + M9</b>
after approval (tag <code>ec4c1b5</code>) see 3.8 — all within this report's absorption scope, already per owner 12/07
attribution ruling pinned via patch-insert as tag <code>v0.0.10.1</code>@<code>9f3cdaa</code> (not within the approval-line
tag <code>v0.0.10</code>).</p>

<h3>3.1 Profile contract six blocks</h3>
<p>A Methodology Evidence Profile = <b>six blocks of dataclass-of-data pure Python module</b>
(<code>argus/profiles/__init__.py</code>), enumerative declaration, <u>zero runtime schema validator</u>
(carrier by test not by framework):</p>
<table>
<tr><th>Block</th><th>typed slots (excerpt)</th><th>Role / legal source</th></tr>
<tr><td><code>meta</code></td><td>id / name / stability (development | candidate | stable)</td><td>identity registration form; each block carries its own <code>version</code> (independent version = six-ruling 3)</td></tr>
<tr><td><code>identity</code></td><td><code>fingerprints[]</code> (pattern + cite) / <code>declared_ok</code></td><td>identity-fingerprint authoritative plane (single-fingerprint single-point, §20) — Deterministic Fingerprint or Explicit Declaration (six-ruling 1)</td></tr>
<tr><td><code>grammar</code></td><td>contract_paths / lines / scripts / claims / checks five-family rows</td><td>evidence grammar = which file paths / line types / commands / prose / checks carry evidence</td></tr>
<tr><td><code>workflow</code></td><td>phases / phase_order / skill_steps / evidence_classes</td><td>skill→phase mapping + abstract event-class roles (<code>delegation</code> / <code>artifact</code> / <code>tool-call</code>) — runtime-specific names <u>must not</u> enter</td></tr>
<tr><td><code>conformance</code></td><td>pins / counterexamples (test_id) + provenance</td><td>the methodology's "what counts as conforming" auditable declaration, pinned to on-disk test id (existence pinned by collection)</td></tr>
<tr><td><code>gating</code></td><td><code>observation_gate</code>∈&#123;identity_scoped|grammar_scoped&#125;</td><td>observation gate (six-ruling 2); current disk only identity_scoped in service (grammar_scoped wire branch = P-091 later knife)</td></tr>
</table>
<p>Four laws (§19/§20 contract codification): <b>single-table law</b> — the live table is unique = <code>argus.profiles.PROFILES</code>,
the direct gate and runtime-slice gate write to <u>the same object</u> (object identity proven by test); <b>validate-before-mutation</b>
— malformed profile never half-lands; <b>freeze-on-gate-pass</b> — <code>MappingProxyType</code> view shrouds
<u>the same batch of dicts</u> (no copy, no dual source) = trust-after-register; <b>withdrawal law</b> — three-slice withdrawal only
pops keys where "the table still points to the same object and has no co-owner", when cross-gate replacement / shared objects <u>preserve + warn</u> (honest downgrade,
never silent spec↔table drift).</p>

<h3>3.2 superpowers PROFILE real-code excerpt (identity fingerprint + provenance-citation law)</h3>
<p>First complete Profile = <code>argus/profiles/superpowers.py</code> (554 lines). Identity block excerpt (verbatim):</p>
<pre># ------------------------------------------------------------ identity ----
# The marker regex moved VERBATIM from argus/adapters/superpowers.py:42
# (contracts/semantic-pipeline.md §2 sentinel string; VERIFIED@hermes
# main git.14c58b5 probe of 2026-11-30). The compiled object below is
# the ONE object the registry fingerprint aggregate binds
# (interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE — M-3 pin
# kept green through the shim re-export): profile identity.fingerprints
# is the authority, RuntimeSpec.fingerprints bridges to it (owner
# ruling 12/07, single-adaptation-point law M-6).
MARKER_PATTERN = 'superpowers:[A-Za-z0-9][A-Za-z0-9._-]*'
_MARKER_RE = re.compile(MARKER_PATTERN)
…
    identity=IdentityBlock(
        fingerprints=({{"pattern": MARKER_PATTERN,
                       "cite": "contracts/semantic-pipeline.md §Evidence"
                               " (identity-plane sentinel, verbatim); "
                               "VERIFIED@hermes git.14c58b5; moved from "
                               "argus/adapters/superpowers.py:42"}},),
        declared_ok=True),                       # SP-STRONG-02 path</pre>
<p><b>MARKER_PATTERN is an "identity fingerprint" not a classifier</b>: <code>superpowers:&lt;slug&gt;</code> is
the sentinel string written into <u>any</u> raw bytes (file, command, ledger line) when a superpowers skill lands —
match = the decisive fact "this session was orchestrated by superpowers" (six-ruling 1's Deterministic Fingerprint leg).
It holds across runtime: <b>the same marker string hits in foreign-runtime shaped events</b>
(<code>test_identity_fingerprint_arm_agnostic…</code> = identity-arm-agnostic proof). Precisely because it is a pure-text fingerprint,
during porting it is migrated <u>character-by-character</u> (moved VERBATIM) + the same compiled object bridged via registry (
<code>interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE</code> held by object-identity pin —
if you start a separate implementation = two fingerprints = drift, test goes red immediately).</p>
<p><b>Provenance-citation law</b>: every row of every block carries a <code>cite</code> string, noting item by item "from which file
which line, per which contract, which VERIFIED@ probe it was moved from" (example line above: <code>contracts §2 sentinel;
VERIFIED@hermes git.14c58b5; moved from adapters/superpowers.py:42</code>). The grammar /
workflow / conformance / gating block rows are <u>expression-derived</u> from <code>evidence_grammar.py</code>
table, <code>check_grammars.py</code> rows and descriptor table (the latter migrated verbatim, profile is now the proprietor) —
cite = legal history, never referenced for execution (§20: "cites are legal history, never matchers"), drift is
structurally <u>impossible</u> via derivation expressions.</p>

<h3>3.3 Derivator parameterization + bidirectional-trap regression</h3>
<p><code>steps.derive_sdd_evidence(…, *, methodology=None)</code> = keyword-only parameterization, default
bound to the module table <u>original object</u> = all existing calls byte-equal; the grammar matcher family
(<code>script_of_command</code> / <code>script_task_n</code> / <code>classify_append</code> /
<code>matched_ledger_lines</code> / <code>matched_claims</code>) adds an optional rows parameter the same way.
The methodology→rows resolution happens in only <u>one place</u> (<code>steps._evidence_view</code>) (the single adaptation point,
roster pinned — the only read point for <code>profiles.PROFILES</code> outside the registry gate is guarded by test).
"No profile = no evidence plane, silent inheritance of global rows forbidden" is locked by a set of <u>bidirectional traps</u> regression
(<code>tests/test_v010_m2_port.py</code>):</p>
<ul>
<li><code>test_trap_direction_foreign_tag_claims_nothing</code> — a fakeflow-tagged run, bytes
<u>verbatim are</u> superpowers contract landing: zero records, gate dead-closed (prevents the "global grammar mis-catch" direction).</li>
<li><code>test_trap_direction_superpowers_claims_everything</code> — same batch of bytes, superpowers
tag: file-landed records show (prevents the "over-tightening leaks evidence" direction).</li>
<li><code>test_trap_mutation_silent_global_fallback_is_dead</code> — deliberately change the resolver to the <u>forbidden
form</u> (profile-absent→global legacy rows) → the foreign leg immediately becomes non-empty = bidirectional traps have teeth, green state is not tautological repetition.</li>
<li><code>test_wire_gone_without_profile</code> — runtime unregister → superpowers tag plane also clears
(live table, no snapshot).</li>
</ul>

<h3>3.4 Golden-standard 4-way EQUAL (44 endpoints + scrub note)</h3>
<p>Whether porting behavior is preserved is not endorsed by claims: the same corpus (sdd_home famA–famE via the real <code>/ingest</code>
front door + fakeflow trap flow) runs <u>all wire endpoints</u> on old and new code, per response <code>json.dumps(sort_keys)</code>
+ SHA-256 → <code>before(8b51f41)×1 + after×2 + committed manifest</code> <b>4-way equality</b>
= <code>e4b868bc…084e9</code> (44/44 per-column manifest match, <code>docs/evidence/v010-m2/
golden/manifest.json</code> + <code>golden_wire.py</code> is the comparator itself — no shadow mechanism):</p>
<table>
<tr><th>Endpoint family</th><th>Leg count</th><th>Note</th></tr>
<tr><td><code>/api/v1/instance</code> | <code>/api/v1/stats</code></td><td>2</td><td>version plane + six-plane statistics</td></tr>
<tr><td><code>/api/v1/runs</code> (+ methodology=superpowers / =fakeflow / status=done three filter legs)</td><td>4</td><td>list plane (methodology filter is the identity plane)</td></tr>
<tr><td><code>/api/v1/runs?limit=1&amp;cursor=…</code> pagination</td><td>6</td><td>cursor pagination stability</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;</code> detail</td><td>6</td><td>RunDetail (tasks / rework / sdd_evidence keys all in the payload)</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;/interpretation</code></td><td>7</td><td>famA–E + trap one leg per flow</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;/events?limit=5</code> pagination</td><td>20</td><td>raw plane all pages per flow</td></tr>
<tr><td><b>Total</b></td><td><b>44</b></td><td>= manifest key count (this-disk re-check)</td></tr>
</table>
<p><b>scrub = two columns, and only scrapes the <u>declaration columns</u></b>: <code>created_at</code> (wall clock at scan time) and
<code>interpretation_id</code> (uuid7) — symmetric scraping, not one byte of the rest is touched. no-scrub attack re-check:
raw diff = <u>exactly 12×2 declaration leaves</u>, content minus id then byte-for-byte same (review seat independent re-derivation). The golden standard is also
the mutation killer of the "global fallback" prohibition: <b>MUT-1</b> — falling back the read gate shifts the golden standard + 4 tests red.</p>

<h3>3.5 Dual-arm portability golden standard (runtime-neutrality law fulfilled)</h3>
<p><code>test_portability_dual_arm_identical_profile_observations</code>: <u>one</u> logical
superpowers corpus (marker-bearing call, contract-path ledger write,
<code>bash scripts/task-brief 2</code> command, assistant claim prose) lands via <u>two doors</u> —
(arm one) live <code>/ingest</code> (foreign runtime id <code>xrun</code> + payload raw twins),
(arm two) importer (real-format state.db home + sqlite-row raw twins) — the <code>sdd_evidence</code> multiset supplied by the profile
(task_n / status / line-kind / text / strength / path×script/green,
zero id columns) <b>identical item-by-item and non-empty</b>. This is the extension of the v0.0.7/7.1 dual-arm multiset-equality pattern to the evidence plane,
<u>passes on first run</u> — the derivator is inherently arm-blind, because every row it stacks keys on canonical bytes.
Companion static plane: matcher-column reflective full-six-block audit + 10-token runtime vocabulary directory double-verification <b>ZERO hits</b>
(the only remaining raw-grep hits are all substring false-positives in PROVENANCE cite — disPatch / authorized /
VERIFIED@hermes, none is a matcher); the runtime coupling plane (<code>WRITE_CHANNELS</code> tool names,
<code>_call_command</code> per-runtime arg keys) structurally <u>cannot enter</u> the profile — the grammar block
in the §19 roster has no channels slot at all (<code>test_portability_runtime_coupling_lives_in_the_slice</code>).
§20 RUNTIME-NEUTRALITY LAW pure append names these execution carriers.</p>

<h3>3.6 M1 hole-closure record (review five MINOR + M2-1 empty pin)</h3>
<table>
<tr><th>Hole (discovery seat)</th><th>Content</th><th>Closure (landing point)</th></tr>
<tr><td><b>M-C</b> cross-owner withdrawal hole</td><td>when a profile is registered in runtime A and withdrawn in runtime B, an unguarded pop would clear <u>others'</u> table entries along with it</td><td>§20 withdrawal law: three slices uniformly "same object and no co-owner" guard + preserve + warn = honest downgrade (<code>_withdraw_slice</code>)</td></tr>
<tr><td><b>M-D</b> cross-gate pop hole (live reproduction)</td><td>direct-gate withdrawal may accidentally kill entries written by the runtime-slice gate (two gates same table but different owner records)</td><td>same-law convergence: pop only when ownership-record is on register (dual-gate writes mutually visible via single-table identity pin)</td></tr>
<tr><td><b>M-3</b> shallow immutability</td><td>transition hole before the freeze law lands: nested slots still mutable after register (top-level frozen dataclass can't cover dict inner slots)</td><td><code>freeze()</code> deep shroud: MappingProxyType / frozenset view shrouds <u>the same batch</u> of containers + mutable inner-slot row test (remove freeze→TypeError)</td></tr>
<tr><td><b>M-4</b> lint scope overclaim</td><td><code>test_import_direction.py</code> claim scope too broad (counts non-profiles files too)</td><td>scope correction + §19 deferral wording sync (coverage-matrix check belongs to the porting knife = M2 already implemented, reading §19 and spec §4.2 is no longer two faces)</td></tr>
<tr><td><b>M-5</b> cosmetic §19 title stray §</td><td>"## 19. §Profile-Registration" has one extra § — fix-BOTH is mechanically impossible (would mint a <code>-</code> line hitting its own pure-additive pin)</td><td><b>fix-NEITHER</b> (sentinel and title mutually consistent, M1 test green as-is) + <code>FIX_ROUND_RE</code> kept in evidence_grammar module = second-data-source prohibition (M2 declaration deviation ③ approved item by item)</td></tr>
<tr><td><b>M2-1</b> empty-pin freeze pin (only MINOR before T4)</td><td>registry-gate freeze pin slot chose an <u>existing</u> tuple = assertion idling (remove freeze all green = false teeth)</td><td>closed in place <code>3e3a6e1</code>: change to carry a mutable inner-slot row (dict slot→TypeError) + <b>negative control</b> (mutation remove freeze→that test must go red, measured RED→back to green) — empty pin turns from coverage into a real pin</td></tr>
</table>

<h3>3.7 M4 / M5 — UI honesty-plane micro-knives (owner 12/07 change order, landed before approval settlement)</h3>
<p><b>Origin</b>: M3 "make the dependency plane real" knife <b>stopped</b> per owner order (<code>b60a245</code> = zero
commit, only ran 20 steps of investigation, worktree and branch already cleaned); change-order direction = "don't do the dependency graph,
remove the misleading source directly". From this arose two micro-knives, both <u>only touch web + evidence</u>:
zero wire, zero contracts, backend zero diff, pytest 1123 untouched.</p>
<p><b>M4 (<code>8640720</code>) — misleading-affordance removal law</b>: TaskHierarchy's
Tree|List toggle (original <code>TaskHierarchy.tsx:304-312</code> buttons + mode
<code>useState</code>) removed as a whole group — <b>an option that doesn't change the fact plane is not an option</b>: the two
faces both consume one set of FK containment facts, toggling only creates the illusion "user can pick a view = two truths".
Containment nesting = the wide plane's only face (F-1 fact layer preserved); list face <b>always in DOM</b>,
narrow container ≤719px uses lanes-face mode CSS <b>to carry the flip</b> (zero JS width branch);
"Dependencies: Not observed" disclosure row as-is (<b>disclosure is not an option</b>). Added regression
pin: "M4 REGRESSION — toggle gone but nested rows still render" (no named button, no
aria-pressed). vitest 971→972.</p>
{fig("docs/evidence/v010-m4/m4-before-task-1440.png", "before (@1440, baseline <code>0243006</code> dist): Tree / List two toggle buttons + aria-pressed present — the misleading source M4 removes.", 15)}
{fig("docs/evidence/v010-m4/m4-after-task-1440.png", "after (@1440): toggle buttons 0, named elements 0, aria-pressed 0; nested rows still render, companion face in DOM but hidden — fact layer not one less, options not one more.", 15)}
{fig("docs/evidence/v010-m4/m4-before-task-390.png", "before (@390): old narrow plane relies on JS branch to pick face.", 8)}
{fig("docs/evidence/v010-m4/m4-after-task-390.png", "after (@390): CSS carries the flip = flat stacked rows (companion ≥2 rows) + two viewports horizontal overflow 0 — narrow-screen honesty plane carried by the theme layer, zero JS width branch.", 8)}
<p><b>M5 (<code>18497f8</code>) — anchor-navigation fact-gate law</b>: RunDetail anchor chips row
("Section anchors") = an independent row directly below Run Overview, the list produced by <u>pure derivation
<code>anchorModel</code></u>, same display gate as section mount — <b>unobserved sections
must not imply existence on the navigation plane</b>: absent face zero chip, empty-shell section zero chip, statement-empty face
is already rendered so kept. Real buttons + <code>scrollIntoView</code> (never href-hash, F-T4-R1),
label = section accessibility name (EN law, zero brackets), touch 40px token floor, narrow viewport <b>wrap</b>
no horizontal scroll (@390/@360 overflow 0 measured), <code>scroll-margin-top</code> avoids sticky
header; IntersectionObserver current-view highlight <u>deliberately not done</u> (zero JS branch safe then omit entirely —
ruling see m5-report). Fold feature zero introduction (controller ruling maintained). vitest 972→988.</p>
{fig("docs/evidence/v010-m5/m5-before-rundetail-1440.png", "before (@1440, baseline <code>bc2d5f4</code> dist): no navigation row — sections can only be found by scrolling.", 15)}
{fig("docs/evidence/v010-m5/m5-after-rundetail-1440.png", "after (@1440): 5-chip single row (distinct-tops==1) — list = the run's rendered sections after the fact gate, not a hardcoded roster.", 15)}
{fig("docs/evidence/v010-m5/m5-after-click-raw-events-1440.png", "click landing empirical (@1440): Raw Events chip→scroll landing clean (scroll-margin doesn't fight sticky header).", 15)}
{fig("docs/evidence/v010-m5/m5-after-strip-390.png", "after (@390): chips wrap into 2 rows, overflow 0 — touch floor and no-horizontal-scroll law follow discipline in narrow viewport.", 8)}
<p class="meta">Two knives on-disk verdict: vitest <b>988</b> / 40 files (971→972→988 zero loss) /
tsc 0 / build 423.45 kB / pytest 1123 untouched / e2e trio each one run all green
(<code>.superpowers/sdd-v010/m4-e2e-*</code> + <code>m5-e2e-*</code> archived) /
opencc sweep zero simplified (during the M5 sweep one U+786E character was caught and corrected — the sweep happens within the knife, not as an after-the-knife patch).</p>

<h3>3.8 Post-approval knife group M6 / M7 / M8 + P-093/P-094 + M9 — already pinned as patch-insert v0.0.10.1 per owner attribution ruling</h3>
<p><b>Tone-setting (honesty law)</b>: what Roy 12/07 approved is <u>lineage not directory</u> — tag
<code>v0.0.10</code> lands on <code>ec4c1b5</code> (approval-settlement knife tip, includes M1–M5), tag notes
"post-approval rulings ride as later versions". The post-approval knife group ordered by the owner afterward (M6 dismantle
ladder, M7 refactor, M8 identification-table expansion, P-093/P-094 close accounts, M9 Relations fold) all land <u>on the branch,
outside the v0.0.10 tag</u> — <u>not part of</u> the approved v0.0.10 deliverable; their version attribution has already been
ruled by owner 12/07 ("belongs to 0.0.10.1") closed via <u>patch-insert</u> (convention precedent = v0.0.8.1 <code>24608ab</code>) =
release trio <code>1a8e13a</code> (within the version-string redline exception protocol) + local annotated tag
<code>v0.0.10.1</code>@<code>9f3cdaa</code> (part-four table row 3 CLOSED).
 headline honest statistics: these knives <u>every golden-standard re-run is the same digest</u>
 <code>1bfc11af…f231d2</code> (M7 BEFORE@33f369d×2 = AFTER×2, review seat independent quadruple derivation;
 M8 before×2 = after×2; P-093 / M9 web-only RE-PIN exempt) = <b>post-approval knife group zero wire drift</b>;
 and already upgraded from claims to shipped-tip measurement — <code>golden_wire.py</code> against <code>9f3cdaa</code>
 re-run = <b>43/44 legs byte-for-byte equal, only differing leg = <code>/api/v1/instance</code> version-label leg
 (trio 0.0.10→0.0.10.1 itself, precedent v0.0.8.1 isomorphic), swap-leg rebuild aggregate matches the pin value
 <code>1bfc11af</code></b> (<code>docs/evidence/v010-101/golden-reverify.txt</code>).
 The only differing leg from the M2 proof roster <code>e4b868bc…084e9</code> = also the instance version-label
 (T4 release-trio 0.0.9→0.0.10 legal text change, 43/44 endpoints byte-for-byte same).</p>
<p><b>M6 (<code>bab9956</code>) — Methodology ladder retirement + in-section order refresh</b> (owner 12/07 order):
dashboard's Methodology ladder component + mount point removed as a whole group (derivator and 8 tests retained — data layer untouched,
what retires is the <u>presentation layer with no fact carrier</u>); RunDetail in-section order refresh = certification card before
task tree, rework moved after records; chip roster re-derivation (same 5, order ascending — M5 fact-gate
law untouched). Before/after evidence <code>docs/evidence/v010-m6</code> (recognized / noprofile two planes
× before/after + verification tile order leg). On-disk: vitest 988→991, pytest 1123 untouched,
build 423.45→421.52 kB. Zero wire, zero contracts.</p>
{fig("docs/evidence/v010-m6/m6-before-recognized-1440.png", "before (@1440, recognized run): Methodology ladder component present — the presentation layer M6 removes per owner order.", 15)}
{fig("docs/evidence/v010-m6/m6-after-recognized-1440.png", "after (@1440): ladder 0 (facts: <code>ladder:0 / ladderHead:0</code>), in-section order = certification→task tree→…→rework rendered in new order; overflowX 0.", 15)}
{fig("docs/evidence/v010-m6/m6-before-noprofile-1440.png", "before (@1440, noprofile run): ladder afterimage plane of a run with no methodology profile.", 15)}
{fig("docs/evidence/v010-m6/m6-after-noprofile-1440.png", "after (@1440, noprofile run): ladder 0 + fact-gate honesty plane as-is (absent ≠ 0 law not loosened by retiring the component).", 15)}
{fig("docs/evidence/v010-m6/tile-after-recognized-verification.png", "order-refresh geometry leg (@1440): verification tile new y order (certification before task tree, rework moved after records — render empirical, facts JSON archived).", 10)}
<p><b>M7 (<code>8676cc8</code>, merge <code>5f1775e</code>) — evidence-gate refactor knife</b> (owner order
"M6 done, auto-continue"; karpathy three laws + ADR-0005/0006): <b>5 landed</b> — ①grammar
gate changed to profiles live-derived (register emits column / delist removes column pin, incl. throwaway profile end-to-end leg),
②skill-steps bridge retires, ③<code>trace</code> Literal widened to str (zero wire touch —
FROZEN enum untouched at wire layer), ④global test-identification move <code>TEST_OBSERVED</code>
(byte-ident migration + redline pin DECLARED AMENDMENT four lines), ⑤<code>runRow</code> roster;
<b>8 REJECTED all evidenced into register</b> (<code>docs/evidence/v010-m7/DEBT.md</code> journal —
"no casual beautifying" proven by the rejection list, not claims). Review <b>ACCEPT</b> (golden standard four runs independent re-derivation
same hash; bridge-removal experiment double HARD RED); F1 (gate only pins existing plane) by controller in-place absence pin
+ negative control settled (<code>cbb033b</code>). On-disk: pytest 1120+3→1133+3 (+13 pins),
vitest 991→992, golden current pin <code>1bfc11af</code> first seen = constant after M6.</p>
<p><b>M8 (<code>418158f</code> + <code>002ffb3</code>, merge <code>67b198c</code>) —
global test-runner identification table 7→19 rows</b> (owner 12/07 double ruling: identification table <u>stays global, doesn't enter
profile</u> — methodology must not bind language/framework, planes law <code>330a3e0</code>; but the table must expand):
added 12 rows (rspec / phpunit / dotnet test / Maven-Surefire / Gradle (incl. mvnw wrapper
arm) / GoogleTest / ctest / prove / mix / unittest / nose2 / mocha), <b>12/12 targets all up,
0 rejected cite</b> — each row three-piece set = positive output cite official docs + negative example (0 tests false-green one-way law) +
near-counter-example, forbid writing pattern by impression (R15 registry law). Golden standard <b>byte-equal unchanged</b>
(corpus has no new runner events = delta empty), no wire enum change = RE-PIN exempt; +68 three-piece-set pins
(pytest 1201+3). Review caught <b>F-M8-1</b> (failure guard fails on word-first colon vocabulary:
<code>Failed: N</code> / <code>Failures: N</code> / <code>"errors": N</code> word order)
closed in place <code>64762d2</code>: word-order-free vocab + 6 pins incl. anti-over-guard plane; golden still untouched.
Discipline settles into a skill (argus-runner-row-expansion).</p>
<p><b>P-093 close knife (<code>d19135b</code> + docs <code>3d9f44a</code>) — register coverage gap close-out</b>
(P-094 merge-trailer policy truthfully still open, see part-four table): dual task-kind parent
conflict fixture completes <u>model + render dual plane</u> (<code>web/src/tasksModel.test.ts</code>:
branches=3, <code>edge</code> undefined, two-leg annotation, conflict in list not fixed, §14 copy law;
<code>web/src/views/TaskHierarchy.test.ts</code>: three columns visible, zero "Child tasks" nesting,
first-screen dual parent annotation + conflict flag); negative control = mutate <code>edges.length === 1</code>
into <code>&gt;= 1</code> (h2-review M2 body) → <u>exactly these two pins red</u>, 45 green
(<code>docs/evidence/v010-p093/negative-control.txt</code>). vitest 992→994 zero loss,
pytest 1210+1 untouched (web-only = RE-PIN exempt). Register P-093 marked closed (delist record leaves trace);
<u>this node has no new screenshot</u> — the conflict plane lives in tests and the existing h2-probe tree plane (2.1), not re-shot.</p>
<p><b>M9 (<code>086c49a</code>) — Relations fold + U1 six-plane figure re-shoot</b> (owner 12/07
order "The left side of Relations is also too empty, make relations foldable"): RunDetail methodology facets column's
Relations plane changed to <u>in-place disclosure convention</u> (TaskHierarchy/V3 family = aria-expanded button + conditional
body, not hide-and-destroy); summary row = "Relations — N edges observed" + zero-state honest text
"No relations observed" (EN, zero brackets, §14 copy law). <b>Default law</b>: edges = expand (no
law says hide facts), zero edges = fold (exactly the dead-white case), one Enter away to expand the full sentence. Folded state
Relations gathered into one row, Evidence completeness connects to flow — five viewports (1440/1024/768/390/
360) measured zero overflow, zero collision, touch ≥40px, Tab/Enter/Escape keyboard legs all green. Pure rule lives in
<code>runModel.relationsDisclosure</code> (fold Model law — view only takes first-paint rule);
vitest 994→1003 (+9 pins), pytest <b>1210 + 1 untouched</b> (web-only = RE-PIN exempt), golden RE-PIN exempt
(same P-093 precedent), e2e trio one run all green. <u>This knife separately re-shoots</u> six v009-u1 era figures in the report
(u1-01/02/03/05b/06/07 — Tree|List affordance already removed by M4, old plane outdated) =
<code>docs/evidence/v010-m9/shots/u1r-*</code> (same route same seed, current tip + Part A on-machine;
original image truthfully preserved <code>docs/evidence/v009-u1/</code>, history not rewritten); m4-before/after contrast pair
<u>untouched</u> (that's the deliberate before). Determinism = re-run ×2, roster four planes byte-for-byte equal, incl. uuid7
declaration-leaf three (u1r-02/03 + fold viewport) truthfully declare rotation (m6 precedent), <code>determinism.txt</code>
per-file verdict on register.</p>
<p><b>P-094 close knife (code <code>41bc05d</code> + register table <code>80b3b88</code>) — merge-trailer discipline into law</b>
(final-review-B §3 MINOR-1 policy landed): settlement merges henceforth all go through
<code>scripts/settle_merge.sh</code> (precise <code>Co-authored-by</code> trailer +
<code>--no-ff</code> + dirty-tree reject) + pure-string pins ×2 (negative control = remove trailer / remove flags = die,
<code>docs/evidence/v010-p094/negative-control.txt</code>). Inventory truthful: full lineage 30 missing-
trailer merges (roster <code>docs/evidence/v010-p094/inventory.txt</code>) pinned on tag lineage or
cascade descendants = <u>zero rewrite</u>, this knife only forward-looking. pytest 1210→<b>1212 + 1</b> (+2 pins, zero loss),
backend zero diff, bash -n green.</p>
<p><b>Patch-insert close-out (trio <code>1a8e13a</code> + docs <code>eb71cc3</code> + ledger
<code>ad32c34</code> + golden corroboration <code>9f3cdaa</code>)</b>: owner 12/07 attribution ruling
"belongs to 0.0.10.1" landed — release trio 0.0.10→0.0.10.1 (<code>query.RELEASE_VERSION</code> +
<code>app.py</code> FastAPI version + <code>test_backend_api</code> pin; APP_BASE same-knife re-pin
<code>e70d78ea…</code>→<code>91c8ba48…</code>, only diff = version line; <code>CONTRACT_VERSION</code>
kept 0.0.3, <code>PRODUCED_BY</code> deliberately kept @0.0.7.1 — scan logic zero change); tag
<code>v0.0.10.1</code> local annotated lands on the close-out tip (pre-approval, truthful); the close-out knife separately runs e2e trio
97 legs×2 all green + pip-install clean venv leg (import→0.0.10.1). Corroboration knife (<code>9f3cdaa</code>)
live-runs <code>golden_wire.py</code> against shipped tip = 43/44 label-leg re-check (see this section headline paragraph).</p>
<p class="meta">Post-approval knife group on-disk verdict: vitest <b>1003</b> / 40 files (988→991→992→994→1003
zero loss) / tsc 0 / build 422.09 kB / pytest <b>1212 passed + 1 skipped</b> (P-094 close knife measured =
<code>.superpowers/sdd-v010/p094-report.md</code>, patch-insert close-out knife re-run same value; chain P-093 = 1210 + 1) / golden
<b>1bfc11af unchanged throughout</b> (shipped tip swap-leg rebuild matches) / e2e trio each knife ×2 all green (<code>docs/evidence/v010-m7/trio</code> /
<code>v010-m8/trio</code> + <code>m6-e2e-*</code> + <code>m9-e2e-*</code> archived) / opencc each knife within-knife sweep zero simplified.</p>

<div class="part"></div>
<h2>Part Four · Open-items and risks table (truthfully listed, no hiding)</h2>
<table>
<tr><th>#</th><th>Item</th><th>Status</th><th>Pointer / note</th></tr>
<tr><td>1</td><td>v0.0.9 approval gate</td><td class="ok">APPROVED — Roy 12/07 personally approved; tag landed</td><td>ROADMAP ✅ flag flipped; annotated tag <code>v0.0.9</code> peel = <code>aca2438</code> (controller action completed, this knife on-disk re-check matches)</td></tr>
<tr><td>2</td><td>v0.0.10 approval gate</td><td class="ok">APPROVED — Roy 12/07 personally approved; tag landed</td><td>tag <code>v0.0.10</code> peel = <code>ec4c1b5</code> (approval-settlement knife tip = M1–M5 + settlement lineage). The post-approval M6–M9 + P-093/P-094 are <u>not within the tag line</u> (3.8) — the approval judgment covers that lineage, not branch current state; those knives are now separately versioned = rows 3/4</td></tr>
<tr><td>3</td><td>Post-approval knife group version attribution</td><td class="ok">CLOSED — owner 12/07 ruling "belongs to 0.0.10.1"</td><td><code>bab9956</code> / <code>8676cc8</code> / <code>002ffb3</code> + <code>64762d2</code> / <code>d19135b</code> / <code>086c49a</code> + <code>41bc05d</code> these knives closed via <u>patch-insert</u> (convention precedent v0.0.8.1 <code>24608ab</code>, ROADMAP "patch-insert position convention" entry) = release trio <code>1a8e13a</code> + tag <code>v0.0.10.1</code>@<code>9f3cdaa</code> (row 4); evidence = CHANGELOG §v0.0.10.1 + ledger close-out section. This report = knife-four re-pin (original "one-ruling-settles trio + lineage-column re-pin" fulfilled as agreed)</td></tr>
<tr><td>4</td><td>v0.0.10.1 patch-insert pin</td><td class="ok">APPROVED (attribution ruling = owner 12/07 "belongs to 0.0.10.1"); release approval gate not flipped</td><td>annotated tag <code>v0.0.10.1</code> peel = <code>9f3cdaa</code> = heads/v0.0.10 current tip (local, truthfully noted pre-approval); board 1212 + 1 / vitest 1003 / golden swap-leg rebuild matches (<code>docs/evidence/v010-101/golden-reverify.txt</code>); docker host plane 0/4 see row 5</td></tr>
<tr><td>5</td><td>Docker / GX10 real-machine plane</td><td class="warn">NOT RUN (each version segment)</td><td><code>docker/CHECKLIST.md</code>: v0.0.9 segment <b>0/6</b>, v0.0.10 segment <b>0/6</b>, v0.0.10.1 segment <b>0/4</b> (sandbox plane already all green, only items real-machine can close); open items of v0.0.8.1 (0/5), v0.0.8 (0/8) and earlier segments truthfully carried on account (sandbox has no daemon — instruction explicitly forbids substituting local tests)</td></tr>
<tr><td>6</td><td>P-093</td><td class="ok">CLOSED — 12/07 close knife</td><td>dual task-kind parent conflict fixture model + render dual plane shipped (<code>d19135b</code>, delist record <code>3d9f44a</code>); negative control = h2-M2 mutation exactly red these two pins (<code>docs/evidence/v010-p093/negative-control.txt</code>); vitest 994 zero loss. Detail 3.8</td></tr>
<tr><td>7</td><td>P-094</td><td class="ok">CLOSED — 12/07 close knife</td><td>merge-trailer policy landed (<code>41bc05d</code> + register delist record <code>80b3b88</code>): settlement merges forward all go through <code>scripts/settle_merge.sh</code>; lineage 30 missing-trailer merges roster on register (<code>docs/evidence/v010-p094/inventory.txt</code>) = zero rewrite. The v-next table at this point only <u>P-091 (mechanism leg merged, two legs not closed) / P-092 (design into register, implementation not started)</u> remain on register</td></tr>
<tr><td>8</td><td>P-091</td><td class="warn">Mechanism merged, two legs not closed = not delisted</td><td>①grammar_scoped wire branch (this version deliberately not wired — current-board unrecognized run behavior identical to v0.0.9, needs self-provided additions + RE-PIN); ②Q6 real external Profile dual-axis verification</td></tr>
<tr><td>9</td><td>Q6 (redefined = Hermes Kanban methodology)</td><td class="warn">Design knife in progress</td><td>owner 12/07 order to redefine (ROADMAP v0.0.11 section <code>cadfbbd</code> opening section = Superseded chain replaces Spec Kit/OpenSpec line); scope draft finalized by design knife before work starts. Truthful report: ROADMAP that section now marked "not started" = cadfbbd timepoint, design knife running in parallel (this knife did not read its work files, only existence re-check)</td></tr>
<tr><td>10</td><td>C-1 / C-2 (D2 carry doc knife)</td><td>Awaiting doc knife</td><td>C-1 = §18 PROPOSED mark regularized; C-2 = OpenSpec citation line re-pin</td></tr>
<tr><td>11</td><td>M2 adapters re-export eight-edge retirement</td><td>Into register (NOTE-1)</td><td>migration §8.5 naming-knife scope: import identity now <u>load-bearing</u> via <code>runtimes_registry.py:82</code> single point + FINGERPRINTS object pins ×2 + five-file adapter-path import pins, this knife cannot remove</td></tr>
<tr><td>12</td><td><code>depends_on[]</code> instrumentation</td><td>Registration suggestion (not commitment)</td><td>only by adding <code>depends_on[]</code> to task-bearing tool_call payload can dependency edges close — instruction §0 prohibition: no data source to fill = fake column, this version does not do</td></tr>
<tr><td>13</td><td>owner optional items (surfaced by N1)</td><td>Not touched</td><td>ds-section / ds-tooltip documented-negative; "1 rework instance attach(s)…" syntax (both-or-neither law)</td></tr>
<tr><td>14</td><td>A-1</td><td class="ok">Closed</td><td>owner 12/07 ruling A (structural exemption) → e2e_v008_r5 44/44 ×2; <b>not a defect introduced by this version</b></td></tr>
</table>
<p class="meta">Register (v-next) prose and ROADMAP "open" section <u>this knife only read-and-cross-check matches</u>:
P-091 mechanism leg merged, two legs not closed / P-092 design into register / P-093 closed (delist record) / P-094 closed (delist record,
<code>80b3b88</code>) — ROADMAP and this table consistent item by item (<code>docs/ROADMAP.md</code> v0.0.10 section open-items segment + v-next table +
v0.0.11 section; mismatch reported not changed. This knife = pure report re-pin, zero ROADMAP/CHANGELOG edits outside this evidence directory.</p>
<p class="meta">Version-string board (trio exception protocol, same case per version): <code>query.RELEASE_VERSION</code> =
0.0.9 / 0.0.10 / 0.0.10.1 (patch-insert trio <code>1a8e13a</code>) three layers move together; <code>CONTRACT_VERSION</code> kept 0.0.3 (v0.0.9 additive does not bump contract = ADR-0004;
v0.0.10 has no additive at all); <code>interpretation.PRODUCED_BY</code> deliberately kept
<code>@0.0.7.1</code> — "stamp follows scan logic, not release label" precedent (v0.0.6→v0.0.9 one vein) +
statement ruling: the derivator <u>signature</u> moved (= v0.0.10 scope ③ body), but what the stamp follows is the
<u>scan logic</u> that produces the interpretation record, re-stamping = swearing a lie at existing records; "behavior preserved" is endorsed by golden standard 4-way EQUAL <u>measured</u>.
Full text = CHANGELOG two sections release-trio.</p>

<div class="part"></div>
<h2>Self-check · Traceability table (Roy instruction → this report section → evidence)</h2>
<table>
<tr><th>#</th><th>Owner instruction (date · context)</th><th>This report landing point</th><th>Evidence (screenshot / test / file)</th></tr>
<tr><td>1</td><td>12/06 v0.0.9 instruction five groups (v-next clearing / task hierarchy / rework / workflow / UI refinement)</td><td>2.1–2.5</td><td>CHANGELOG v0.0.9 section; test_v009_h1_tasks.py / test_v009_k1_rework.py; §5.4 matrix 65 legs</td></tr>
<tr><td>2</td><td>12/06 six rulings (design preset)</td><td>2.6 table → 3.1/3.2 landed</td><td>owner-decisions.txt verbatim; profiles/__init__.py; §19</td></tr>
<tr><td>3</td><td>12/07 MEP finalized "just use strategy+specification+registry / build superpowers then cross-check against the original (don't do open spec, spec kit) / for all other questions choose your recommendation"</td><td>2.6 + Part Three entirely</td><td>ROADMAP v0.0.10 section; CHANGELOG seven laws; golden standard 4-way EQUAL</td></tr>
<tr><td>4</td><td>12/07 A-1 ruling A</td><td>2.6 A-1 settlement</td><td><code>7d6df37</code>; e2e_v008_r5 44/44 ×2 (v010-m2/e2e-r5-normalized-run&#123;1,2&#125;.txt archived)</td></tr>
<tr><td>5</td><td>12/07 runtime-neutrality mid-order</td><td>3.5 + 2.6</td><td>test_portability_dual_arm… (passes on first run); §20 pure append; REPORT.md A.1 audit table</td></tr>
<tr><td>6</td><td>12/07 "after 0.0.9 is done, continue" + wrap-up delivery = one combined report (format follows v008-0081 precedent)</td><td>this document entirely</td><td>28 screenshots (list + sha below); build script on register</td></tr>
<tr><td>7</td><td>12/07 change order: don't do dependency graph (M3 stop knife), Tree option "directly remove" + anchor navigation (M4/M5)</td><td>3.7 + one-page overview curve</td><td><code>8640720</code> / <code>18497f8</code>; <code>docs/evidence/v010-m4/</code> + <code>v010-m5/</code> (before/after four pairs + facts JSON); m4/m5-report archived</td></tr>
<tr><td>8</td><td>12/07 approval order "approve 0.0.9, 0.0.10" = approval-settlement knife</td><td>front approval status + Part Four table rows 1/2</td><td>ROADMAP ✅ (two sections); CHANGELOG title turns to personally-approved delivery; ledger settlement line; tag current board on register (controller landed, this knife peel re-check)</td></tr>
<tr><td>9</td><td>12/07 post-approval follow-up orders: M6 dismantle ladder + in-section order, M7 debt knife auto-continue, M8 identification table "keep global + expand", P-093 close-out</td><td>3.8 + Part Four table rows 3/6/7</td><td><code>bab9956</code> / <code>8676cc8</code> + <code>5f1775e</code> / <code>418158f</code> + <code>002ffb3</code> + <code>64762d2</code> / <code>d19135b</code>; <code>docs/evidence/v010-m6</code> (5 planes) + <code>v010-m7/DEBT.md</code> (5 landed/8 rejected) + <code>v010-m8/JOURNAL.md</code> + <code>v010-p093/negative-control.txt</code>; each knife log DONE line</td></tr>
<tr><td>10</td><td>12/07 post-approval follow-up order: "The left side of Relations is also too empty, make relations foldable"</td><td>3.8 (M9) + 2.1/2.3/2.4 six-plane re-shoot</td><td><code>086c49a</code> (vitest 1003 = +9 fold pins); <code>docs/evidence/v010-m9/</code> (u1r_shots.py 60 legs×2 run + facts + determinism.txt + 11 planes u1r PNG); <code>.superpowers/sdd-v010/m9-report.md</code> + m9 trio archived; report = knife-three re-pin</td></tr>
<tr><td>11</td><td>12/07 attribution ruling "belongs to 0.0.10.1" + P-094 close knife + v0.0.11 opening section (Q6 redefine)</td><td>front lineage / 3.8 / Part Four table rows 3/4/7/9</td><td>trio <code>1a8e13a</code> + tag <code>v0.0.10.1</code>@<code>9f3cdaa</code> (this knife peel on-disk re-check); CHANGELOG §v0.0.10.1; ledger close-out section; <code>docs/evidence/v010-101/golden-reverify.txt</code> (43/44 label-leg); <code>41bc05d</code> + <code>80b3b88</code> + <code>cadfbbd</code>; report = this knife (knife-four) re-pin</td></tr>
</table>

<h4>Screenshot roster (all real app + real <code>/ingest</code> gate rendered; source directory + commit pin noted per file)</h4>
<table><tr><th>File (relative to repo root)</th><th>sha256 (first 16)</th><th>Size</th></tr>
""" + "\n".join(
    f"<tr><td><code>{s}</code></td><td class='mono'>{SHA[s][0]}…</td><td class='mono'>{SHA[s][1]}</td></tr>"
    for s in SHOTS) + """
</table>
<p class="meta"><b>Rebuild rules</b>: ① this HTML and PDF = produced by <code>docs/evidence/build_v009010_combined.py</code>
— all dynamic values pinned to three tags (peel) + branch tip + sentinel on-disk re-check, mismatch = <u>refuse to produce</u> (this file at run time already checked
<code>git rev-parse v0.0.9&#123;^commit&#125;</code> / <code>v0.0.10&#123;^commit&#125;</code> = approval lineage (tag landed by
controller, strict check no exemption) + <code>v0.0.10.1&#123;^commit&#125;</code> = patch-insert pin (knife-four new, peel form per convention) +
<code>heads/v0.0.10</code> (allows this knife's own docs-only advance: ancestor check +
argus/web/contracts/tests zero diff before pass) + <code>sha256sum openapi</code> + <code>GOLDEN.sha256</code>×3
(M2 roster + M7/M8 current-pin equality) + <code>v010-101/golden-reverify.txt</code> contains current-pin hash (43/44 label-leg
claim corroboration, absent = refuse production));
images taken from committed PNG (this re-pin knife exception truthfully noted = ①b); ② screenshots per file cited from
v0.0.9 each knife <u>committed</u> render evidence (<code>v009-n1</code> / <code>v009-w1</code> / <code>v009-u1</code>
directory + PROVENANCE/facts files) + H2 probe archived <code>.superpowers/h2-probe</code> (drill image =
<code>task-hierarchy-drill.png</code>) + approval-settlement knife adds M4/M5 micro-knife <u>committed</u> before/after evidence
(<code>v010-m4</code> / <code>v010-m5</code>) + this re-pin knife adds M6 before/after evidence
(<code>v010-m6</code>, seed 42 corpus + facts JSON), their sha roster as above,
change one byte and the roster mismatches; ①b = M9 re-shoot knife: six <code>v009-u1</code> era planes (Tree|List
affordance no longer exists) re-shot against current tip via <code>docs/evidence/v010-m9/u1r_shots.py</code>
as <code>shots/u1r-*</code> (same route same seed, Part A fold on-machine), original image <u>untouched</u>;
determinism re-run ×2 per-file verdict see <code>docs/evidence/v010-m9/determinism.txt</code>; P-093 close knife has no new screenshot (conflict plane lives in test dual plane +
<code>negative-control.txt</code>, truthfully cite path not re-shoot);
③ simplified-character sweep = opencc-convention sandbox equivalent (this board has no opencc loaded) = common simplified-character blacklist scan + traditional/simplified
mixed detection, zero hits (term EN original words and owner Chinese quotes per v008 package convention KEEP + DECLARE: future zh→EN
sweep knife forbidden to convert).</p>

</body></html>"""

html = HTML
open(OUT_HTML, "w", encoding="utf-8").write(html)
print("HTML:", OUT_HTML, f"{os.path.getsize(OUT_HTML):,} B")

# Simplified blacklist scan (sandbox opencc equivalent — only collects simplified-only glyphs; hit→print context for manual review)
SIMP = set("与这为产对开关运轮汇报额预统规则谢让议艺术显单记设测验贝"
           "领国际别长门问阳场厂尘极级应术样机书"  # scoping = traditional/simplified shared characters not listed; remainder are simplified-only
           "众复离严导属历厉双变观词译诚话询该详误语说请读调谈谓赠赵赶跃态陈险难价"
           "众复级极应达离严导层属历厉双变观词译诚话询该详误语说请读调谈谓赠赵赶跃态陈险难价"
           "优伞体佣侣侦储们会网刚删杂刘协杀权则诊鉴银锁镜马驹驾骑鸟鸡鸣鸿鹏齐齿华厅"
           "发涂陆队证")
hits = sorted({c for c in html if c in SIMP})
print("SIMP-LIKE HITS:", hits if hits else "none")
for c in hits:
    i = html.index(c)
    print("  ctx", c, repr(html[max(0, i - 18):i + 18]))
if hits:
    sys.exit("SIMP hits need adjudication — fix wording or whitelist with note")

# PDF
out_pdf = OUT_HTML.replace(".html", ".pdf")
r = subprocess.run(["chromium", "--headless", "--disable-gpu", "--no-sandbox",
                    "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}",
                    "file://" + OUT_HTML], capture_output=True, text=True, timeout=240)
if not os.path.exists(out_pdf):
    print(r.stderr[-2000:]); sys.exit("PDF FAILED")
import pypdf
n = len(pypdf.PdfReader(out_pdf).pages)
print("PDF:", out_pdf, f"{os.path.getsize(out_pdf):,} B", f"pages={n}")
