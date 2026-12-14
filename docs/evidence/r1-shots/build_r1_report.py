# Argus R1 knife — combined v0.0.8 + v0.0.8.1 feature/mechanism report builder.
# Generates English HTML (EN UI screenshots + EN captions) with
# ALL 14 fresh screenshots base64-embedded (self-contained source), then
# chromium headless -> A4 PDF at docs/evidence/argus-v008-0081-combined-report.pdf.
# Byte-reproducibility rule: every dynamic value is PINNED to the base commit
# 634afe6 (branch v0.0.8.1-r1) — images come from the committed shot set, git
# numbers are computed with explicit rev refs at that base, no build-time
# timestamps.  Regenerate:  python build_r1_report.py   (must reproduce both
# HTML and PDF byte-for-byte at the same base; screenshots regenerate via
# .superpowers/r1_shots.py copied into docs/evidence/r1-shots/r1_shots.py).
# Sweep: zero simplified chars via opencc s2t round-trip equality (precedent
# = .superpowers/sdd-v008/build_pkg_v3.py).
import base64
import hashlib
import io
import subprocess
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]                        # .../wt-r1
SHOTS = WT / "docs" / "evidence" / "r1-shots"
OUT_HTML = WT / "docs" / "evidence" / "argus-v008-0081-combined-report.html"
OUT_PDF = WT / "docs" / "evidence" / "argus-v008-0081-combined-report.pdf"
BASE = "634afe6"                                  # pinned product tip (docs commit rides on top)


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=True, cwd=str(WT)).stdout.strip()


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fig(shot, cap, top=1150, width=None):
    """Embed a committed screenshot; optionally crop the top N px (tall
    full-page faces would otherwise tile across many PDF pages — the crop is
    stated honestly in the caption, the raw full PNG rides in the repo).
    Auto-caps rendered height at 22 cm so no face spills across a page."""
    p = SHOTS / shot
    data = p.read_bytes()
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    h = min(top or im.height, im.height)
    if h < im.height:                    # crop default keeps big faces 1-page
        buf = io.BytesIO()
        im.crop((0, 0, im.width, h)).save(buf, format="PNG")
        data = buf.getvalue()
        cap += f" (top {h}px of the full-page screenshot; full original = docs/evidence/r1-shots/{shot})"
    iw, ih = im.width, h
    w_cm = 17 if width is None else min(17, width)
    w_cm = min(w_cm, round(11.5 * iw / ih, 1))
    b64 = base64.b64encode(data).decode()
    return (f'<figure style="max-width:{w_cm}cm"><img '
            f'src="data:image/png;base64,{b64}"/>'
            f'<figcaption>{cap}</figcaption></figure>')


def fig_pair(shot_a, shot_b, cap, top=900, gap=12):
    """Side-by-side composite of two mobile-width full-page faces (pair()
    precedent from build_pkg_v3): top crop of both, stitched."""
    from PIL import Image
    ia = Image.open(SHOTS / shot_a).convert("RGB")
    ib = Image.open(SHOTS / shot_b).convert("RGB")
    h = min(top, ia.height, ib.height)
    canvas = Image.new("RGB", (ia.width + ib.width + gap, h), (255, 255, 255))
    canvas.paste(ia.crop((0, 0, ia.width, h)), (0, 0))
    canvas.paste(ib.crop((0, 0, ib.width, h)), (ia.width + gap, 0))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f'<figure style="max-width:17cm"><img '
            f'src="data:image/png;base64,{b64}"/>'
            f'<figcaption>{cap} (each = top {h}px of the full page; see the screenshot list for full originals)'
            f'</figcaption></figure>')


# ---------------------------------------------------------------- shots
S = {f.name: f for f in SHOTS.glob("*.png")}
assert len(S) == 14, f"expected 14 fresh shots, found {len(S)}"

FACTS = __import__("json").loads((SHOTS / "r1-facts.json").read_text())
IDENT = FACTS["identities"]
assert FACTS["red"] == [], "shot matrix carried RED legs"

SHOT_ROWS = "".join(
    f"<tr><td><code>{n}</code></td><td class='mono'>{sha256(p)[:16]}…</td>"
    f"<td class='mono'>{p.stat().st_size:,} B</td></tr>"
    for n, p in sorted(S.items()))

# live-computed identities (this tip, this corpus, through the real app)
IDENT_ROWS = "".join(
    f"<tr><td><code>{k}</code></td><td>{'✅ measured TRUE' if v else '❌'}</td></tr>"
    for k, v in sorted(IDENT.items()))

# ---------------------------------------------------------------- citations
C = {
    "changelog8": "CHANGELOG.md:150-440 (v0.0.8 section)",
    "changelog81": "CHANGELOG.md:7-148 (v0.0.8.1 section)",
    "design8": "docs/superpowers/specs/2026-12-04-argus-v008-design.md §1–§7.5",
    "design81": "docs/superpowers/specs/2026-12-05-argus-v0081-design.md §1–§5",
    "ledger8": "docs/superpowers/plans/2026-12-04-argus-v008-ledger.md",
    "ledger81": "docs/superpowers/plans/2026-12-05-argus-v0081-ledger.md",
    "dur_law": "argus/backend/query.py:1194-1224 (_duration_state four states)",
    "dur_facet": "argus/backend/query.py:1835-1847 (invalid_n⊆missing_n comment + facet key)",
    "dur_ms": "argus/backend/query.py:362 (_run_duration_ms single definition point)",
    "stats": "argus/backend/query.py:1367 (stats_view read-time pure derivation)",
    "usage_fact": "argus/backend/query.py:1307 (_usage_fact twin law)",
    "events": "argus/events.py:36 (KINDS 9-value vocabulary), :77 (run_status payload keys)",
    "mask": "argus/evidence_grammar.py:211 (_mask_shell_text grammar-view mask)",
    "grammar": "argus/evidence_grammar.py:144/:319/:354/:380/:460 (LEDGER_LINES/SDD_SCRIPTS/WRITE_CHANNELS/APPEND_CHANNELS/CLAIMS)",
    "derive": "argus/steps.py:1296 (derive_sdd_evidence, query-time pure derivation)",
    "runmodel": "web/src/runModel.ts:297 (zeroSpan/invalidSpan discrimination)",
    "trend": "web/src/trendModel.ts:203 (bridges) + web/src/views/TrendChart.tsx:146 (trend-bridge)",
    "pill": "web/src/views/StatsCards.tsx:169/:345/:395 (invalid pill three render faces)",
    "rd": "web/src/views/RunDetail.tsx:844/:855/:895/:951/:959 + events-page :659 (six zones)",
    "rail": "web/src/views/SuperpowersWorkflow.tsx:460/:542/:615+ (rail/drawer/evidence section)",
    "copy_en": "docs/copy-en.md (zh→EN crosswalk 245 pairs = 231 T4 + 14 T5)",
    "skill_inv": "docs/evidence/skill-step-inventory-2026-12-04.md",
    "steps52": "argus/adapters/superpowers.py:255 (SKILL_STEPS, English verbatim)",
    "basis": "argus/check_grammars.py:51 (NOT_OBSERVED_BASIS) / argus/backend/query.py:72 (TOKEN_COST_ABSENT_REASON)",
    "pipe15": "contracts/semantic-pipeline.md:284 (§15 pure append)",
    "checklist": "docker/CHECKLIST.md (v0.0.8 segment 0/8; v0.0.8.1 segment 0/5)",
    "roadmap": "docs/ROADMAP.md:216/:223 (v0.0.8/v0.0.8.1 sections, ✅ flags both not flipped)",
    "vnext": "docs/ROADMAP.md:231-235 (v-next formal register section)",
    "trio": "argus/backend/query.py:124 (RELEASE_VERSION=0.0.8.1) /:81 (CONTRACT_VERSION=0.0.3) / argus/backend/interpretation.py:90 (PRODUCED_BY @0.0.7.1)",
}

def cite(**kw):
    return "; ".join(f"{v}" for v in kw.values())

# ---------------------------------------------------------------- HTML
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

TRENDS_SVG = """
<svg viewBox="0 0 820 120" role="img" aria-label="six-stage pipeline">
 <defs><marker id="ar" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
 <path d="M0,0 L7,3.5 L0,7 z" fill="#5c5242"/></marker></defs>
 <g font-size="11" font-family="sans-serif" fill="#2d2a24">
  <rect x="4"   y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="63"  y="49" text-anchor="middle">Agent activity</text>
  <text x="63"  y="63" text-anchor="middle" font-size="9">Hermes state.db</text>
  <rect x="146" y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="205" y="49" text-anchor="middle">Collector System</text>
  <text x="205" y="63" text-anchor="middle" font-size="9">Integration+Ingestion</text>
  <rect x="288" y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="347" y="49" text-anchor="middle">Normalizer</text>
  <text x="347" y="63" text-anchor="middle" font-size="9">native→unified 9-kind</text>
  <rect x="430" y="30" width="150" height="44" rx="6" fill="#efe8d4" stroke="#8a7f66" stroke-width="2"/>
  <text x="505" y="49" text-anchor="middle">three stores (separated)</text>
  <text x="505" y="63" text-anchor="middle" font-size="9">Raw append-only | Canonical facts | interpretation revision</text>
  <rect x="604" y="30" width="96" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="652" y="49" text-anchor="middle">Query</text>
  <text x="652" y="63" text-anchor="middle" font-size="9">read-time pure derivation</text>
  <rect x="724" y="30" width="92" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="770" y="49" text-anchor="middle">Dashboard</text>
  <text x="770" y="63" text-anchor="middle" font-size="9">four views EN</text>
  <line x1="122" y1="52" x2="146" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="264" y1="52" x2="288" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="406" y1="52" x2="430" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="580" y1="52" x2="604" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="700" y1="52" x2="724" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <text x="347" y="16" text-anchor="middle" font-size="10" fill="#6b5f49">Event Protocol = the only cross-layer contract (HTTP /ingest and CLI import = the same-door model)</text>
  <text x="505" y="100" text-anchor="middle" font-size="9" fill="#6b5f49">ADR-0001 interpretation-layer separation / ADR-0002 deterministic recognition / ADR-0004 capabilities negotiated version</text>
 </g>
</svg>"""


def main():
    n8 = len(git("log", "--oneline", "--no-merges", "v0.0.7.1..634afe6").splitlines())
    n81 = len(git("log", "--oneline", "--no-merges", "a5998ac..634afe6").splitlines())

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<title>Argus v0.0.8 + v0.0.8.1 — Complete Feature &amp; Mechanism Report</title>
<style>
@page {{ size: A4; margin: 12mm 12mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Noto Sans TC","PingFang TC","Microsoft JhengHei",
  -apple-system,sans-serif; font-size: 9.7pt; line-height: 1.42; color: #2d2a24;
  margin: 0; }}
h1 {{ font-size: 19pt; margin: 0 0 4px; color: #3c3527; }}
h2 {{ font-size: 13pt; margin: 16px 0 5px; color: #3c3527;
  border-bottom: 2px solid #b8ae97; padding-bottom: 3px; page-break-after: avoid; }}
h3 {{ color: #504630; }}
h4 {{ font-size: 9.8pt; margin: 8px 0 2px; page-break-after: avoid; }}
p, li {{ margin: 4px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 5px 0; }}
th, td {{ border: 1px solid #b8ae97; padding: 2px 5px; vertical-align: top;
  text-align: left; }}
th {{ background: #efe8d4; }}
code, .mono {{ font-family: "SF Mono",Consolas,monospace; font-size: 8.6pt;
  background: #f3efe2; padding: 0 3px; border-radius: 3px; overflow-wrap: anywhere; }}
figure {{ margin: 6px 0; page-break-inside: avoid; }}
figure img {{ width: 100%; border: 1px solid #b8ae97; border-radius: 4px; }}
figcaption {{ font-size: 8pt; color: #5c5242; margin-top: 3px; }}
.meta {{ font-size: 9pt; color: #5c5242; }}
.legend {{ background: #efe8d4; border-left: 4px solid #8a7a2a; padding: 6px 10px;
  font-size: 9pt; margin: 8px 0; }}
.part {{ page-break-before: always; }}
.kv {{ font-size: 9pt; }}
ul {{ padding-left: 18px; }}
.ok {{ color: #4a5d23; font-weight: bold; }}
.warn {{ color: #8a3324; font-weight: bold; }}
blockquote {{ margin: 6px 0; padding: 6px 12px; border-left: 4px solid #7a6a3a;
  background: #f6f1e3; font-size: 9.6pt; }}
</style></head><body>

<h1>Argus v0.0.8 + v0.0.8.1 — Complete Feature &amp; Mechanism Report</h1>
<p class="meta">Base commit = <code>{BASE}</code> (branch <code>v0.0.8.1-r1</code>,
product code byte-identical to the v0.0.8.1 tip) · produced 2026-12-06 ·
per owner directive 12/06: "write the complete features and mechanisms of versions 0.0.8 and 0.0.8.1 into the report, with screenshots".
This version is <u>all pending Roy approval</u>: no tag, ROADMAP ✅ flag not flipped (latest git tag on disk = v0.0.7.1).
All {n8} non-merge commits (v0.0.7.1..{BASE}), of which the v0.0.8.1 chain has {n81}.
This file's HTML source = reproducibly generated (see "Rebuild rules" in the last section).</p>

<div class="legend">Reading guide: Part I = product panorama (six-stage pipeline + three-store separation); Part II = v0.0.8
Advanced Observability feature list + mechanism laws; Part III = v0.0.8.1 evidence landing; Part IV = extreme and
honesty-face live measurements; Part V = open items and pointers; last page = traceability self-check table. UI screenshots are English (site-wide Englishification ruling
2A/3A); captions are English (translated from the original Traditional-Chinese captions); every claim carries a <code>file:line</code>, screenshot number, or test name.</div>

<h2>Part I · Product Panorama</h2>
<p>Argus is a local, read-only agent-session replay and methodology observation platform: it never writes to the agent source
(<code>state.db</code> is opened only via the sqlite <code>mode=ro</code> URI); all observation runs through
the one-way pipeline "ingest → normalize → three stores → read-time derivation → panel". The six-stage pipeline responsibility split is settled
(<code>docs/ROADMAP.md:250</code>, <code>docs/architecture.md</code> §0–§2):</p>
{TRENDS_SVG}

<h3>Raw / Canonical / Interpretation three-way separation (the shared architecture chassis of both report versions)</h3>
<ul>
<li><b>Raw = append-only raw archive</b>; <b>Canonical = pure-fact event stream</b> (the 9-kind vocabulary table never moves,
{C['events']}); <b>Interpretation = revisionable, never overwritten</b> (ADR-0001).
One-sentence principle: "Activity = what happened; Workflow = how activities compose into a flow; Methodology = which development
methodology the flow conforms to. Insufficient evidence must not over-infer." (docs/architecture.md §2)</li>
<li><b>R-B iron law</b>: all new stats and new evidence derivation across both versions are uniformly = <u>read-time pure derivation</u> — not into
storage, not into the revision comparison tuple ({C['stats']}; {C['derive']}). Lesson source = v0.0.6
"reading a record must distort".</li>
<li><b>Honesty law</b>: state only observations; missing is never fabricated — absent ≠ 0 (absent≠not-asserted), never attribute
(4A), a claim is not evidence (ADR-0002). This law grew in v0.0.8 into the stats
three ledgers n/missing_n/invalid_n, and in v0.0.8.1 into the three-tier evidence law.</li>
</ul>

<h2>Part II · v0.0.8 — Advanced Observability + Site-wide Englishification</h2>
<p class="meta">Scope ruling = design §4 (Roy 12/04: <b>1B 2A 3A 4A</b>); knife path = T1–T6 +
redesign R1–R5 + post-approval polish V1–V5 ({C['changelog8']}; {C['design8']}).
Stats = <code>GET /api/v1/stats</code> read-time six-face deepening ({C['stats']}).</p>

<h3>2.1 Feature list (item by item: what it does → screenshot → data provenance expandability)</h3>

<h4>(1) Run duration (per run and aggregate)</h4>
<p>What it does: the run-list Duration column, RunDetail zone-1, and stats avg/p50 all come from a <u>single
definition point</u> <code>_run_duration_ms</code> (the decoy pin proves all faces move together, {C['dur_ms']};
R3b owner ruling B). Screenshots: <b>S03</b> (KPI "17 runs counted · invalid 1"),
<b>S04/S05</b> (table column), <b>S06</b> (zone-1). Provenance expandable: each run's start/end = canonical
<code>run_started</code>/<code>run_status</code> event reconciliation — panel numbers can expand via RunDetail
zone-6 to the carrying event's <code>event_id</code> and <code>raw_ref</code>.</p>

<h4>(2) Token usage (when the source provides it; owner-1B widened contract)</h4>
<p>What it does: the <code>run_status</code> terminal-state payload optionally carries <code>usage</code> eight sub-fields
({C['events']}); no data = the key is <u>wholly absent</u>, never emit an empty object. The StatsCards seventh card
"Token &amp; Cost" big number = <u>server canonical sum</u> (may be &gt; the sum of the four columns — cache_write also counts,
frontend self-summing forbidden — F-T5-R1 discrimination pin); all absent = the single line "Source provided no token or cost
data." ({C['basis']}, rendered only on the n_runs_with_usage==0 leg = double-leg pin). Screenshots: <b>S01</b>
TOKENS 320, "2 runs with usage · missing 18", <b>S03</b>. Provenance: usage enters
canonical with the terminal-state event; expansion path same as (1). Three usage-semantics declarations (first-arrival-is-fact = re-import is a conflict, not a backfill; twin facts =
read the <u>last run_status carrying non-empty usage</u> ({C['usage_fact']}); the live-first arm =
the push end never carries usage, missing_n counted honestly) — {C['changelog8']} "usage semantics" section.</p>

<h4>(3) Tool usage stats (by_tool)</h4>
<p>What it does: aggregates across runs by tool name: calls/ok/failed/<b>unanswered honest third column</b> + p50;
call-result paired by name-FIFO (anti-time-guessing law), pending the third state. Screenshot: <b>S01</b>
the "TOOL PERFORMANCE — 11 TOOLS" table (incl. the "pairing keys on tool name, FIFO — never
sequence adjacency" note). Provenance: each row is derived from canonical tool_call/tool_result pairing;
pending = has call, no result = the honest third column, not 0.</p>

<h4>(4) Worker performance (delegation flow only)</h4>
<p>What it does: worker fold cards (completed/failed/…) + p50/avg; the status fold uses the existing
<code>_project_status</code> — <b>interrupted is never folded into done</b>. Screenshot: <b>S01</b>
"WORKER PERFORMANCE — 11 STREAMS". Provenance: the worker event stream (spawned/status); counting recognizes
only status events.</p>

<h4>(5) Failure analysis (count distribution, zero cause vocabulary = ruling 4A)</h4>
<p>What it does: failure_facets = exit_code histogram (deduplicated by result event) + by_stage_kind +
verification five-state count — <u>deliberately no cause attribution</u> (wording iron law semantic-pipeline).
Screenshot: <b>S01</b> "FAILURE ANALYSIS — COUNTS ONLY, NO CAUSE CLAIMS".</p>

<h4>(6) Bottleneck recognition</h4>
<p>What it does: same-cohort nearest-rank p50 slowest step/tool + rework hotspots (<b>counts, no
attribution</b>). Screenshot: <b>S01</b> "BOTTLENECKS — SLOWEST BY P50" + "REWORK HOTSPOTS".</p>

<h4>(7) Trends (historical trends) + Stats face</h4>
<p>What it does: read-time bucketing (≤7 days=hour, &gt;7 days=day, both-end closed-interval pin); every bucket in the interval must appear;
count-series no-event bucket = <b>true 0</b>, token-series unobserved = null connected by a <b>dashed bridge</b>
(§7.5a owner ruling, see 2.2). Screenshots: <b>S02</b> (bridge + legend "Dashed bridge — nothing
observed in between, visual continuity only"), <b>S01</b> (35 DAYS full chart). Provenance:
each bucket is counted by the parsed event clock; faces with an absent carrier use the <code>missing</code> ledger ({C['changelog8']}
T2 section) + the unbucketed ledger row (S02 bottom edge "N of M runs … outside dated buckets"), honestly
marked.</p>
{fig("r1-01-dashboard-1440.png", "<b>S01 Dashboard @1440</b> — four-zone redesign (design §6) + V-cycle faces: KPI band (incl. invalid pill, Tokens honest state), Trends + Methodology distribution, Tool/Worker performance, Failure/Bottlenecks/Rework. Corpus = demo:42 seed + sdd_home five runs + 3 live injections (live run at this tip).", top=1420)}
{fig("r1-04-runs-1440.png", "<b>S04 Runs Explorer @1440</b> — table main view + master-detail (≥1280); six columns incl. the R3b Duration column (absent = key does not appear = honest).")}

{fig_pair("r1-05-runs-390.png", "r1-14-rundetail-390-full.png", "<b>S05+S14 @390 side by side</b> — Runs Explorer narrow-screen paged + RunDetail @390 all columns reachable, zero horizontal overflow (V3 touch law + settlement knife N-3 leg).")}

<h3>2.2 Mechanisms (the six laws of v0.0.8, law by law: law → carrier → evidence)</h3>

<h4>M1 Duration validity law (four states, single law)</h4>
<p>Both endpoints parseable and delta≥0 ⇒ <b>VALID</b>; delta&lt;0 ⇒ <b>INVALID</b> (clock skew,
never enters aggregation); endpoint missing ⇒ <b>UNMEASURED</b> (an absent key is never filled with 0); stamp present but unparseable
⇒ <b>INVALID</b> (controller 12/05 ruling and the "incomplete" split counting); <b>zero ⇒ valid measurement</b>.
A naive ISO stamp is treated as UTC at read time = F-T2-R12 formally codified (A/B 500→200 empirical proof). Contract touchpoint = the facet
additive optional <code>invalid_n</code> (emitted only when &gt;0; <b>invalid ⊆ missing</b>:
missing_n still = runs−count, semantics unchanged, {C['dur_facet']}; three render faces {C['pill']}).
<b>Raw events zero overwrite</b> = canonical row sha256 byte-for-byte equality pin before/after the stats call.
Carriers: {C['dur_law']}, frontend {C['runmodel']}. Evidence:
<code>tests/test_v008_v1_duration.py</code> (mutations a–f all annihilated: legs
191/203/219/240/342/358), <code>tests/test_v008_v1_naive_utc.py</code>, screenshot <b>S03</b> (invalid pill
"17 runs counted · invalid 1" live shot), <b>S07</b> (zero-span true-position micro-tick).</p>
{fig("r1-03-stats-invalid-pill-1440.png", "<b>S03 KPI band @1440</b> — absent face + invalid pill: P50 duration annotation 'avg 29min · 17 runs counted · invalid 1'; Tokens card '2 runs with usage · missing 18' (missing≠0 doctrine on screen).")}
{fig("r1-07-timeline-zero-tick-1440.png", "<b>S07 dual-track timeline + zero-span micro-tick @1440</b> — corpus injection <code>r1-zero</code>: a worker segment with started==ended (the second-level clock norm) is drawn as a <b>true-position tick</b>, not stretched to the window end (F-R4-R1 correction law; the running-to-end face belongs only to ended-absent).")}

<h4>M2 Trend-connect ruling (§7.5a owner steer)</h4>
<blockquote>"How can it be called a Trend if it is not connected" — Roy 12/05.</blockquote>
<p>Ruling: count-series (runs_n/failed_n/tool_calls) in-window no-event buckets change to <u>true 0</u> (window = the full-corpus
cohort, the identity is established — 0 = this store, this window, truly no start, not fabricated); usage/token series truly unobserved stay
null, the gap connected to adjacent real points by a <u>dashed bridge</u> (edge gap is not cross-connected = never draw an unseen claim; hover
annotates interpolated range). This is a <b>metrics definition change = owner explicit authorization</b>, not
implementation drift; the original gap-ring carrier retires with per-item reasons recorded (<code>trendModel.test.ts</code> flip-add
resolution). Carrier: {C['trend']}. Evidence: screenshot <b>S02</b> (bridge≥1 DOM assertion + true 0 at bucket values),
e2e_v5 leg A (live).</p>
{fig("r1-02-trends-bridge-1440.png", "<b>S02 Trends close-up @1440</b> — 35-day day buckets: count-series true 0 hugs the baseline (solid dots); the two real points of the Tokens out series (12-03/12-05 live injections) are crossed by a dashed bridge over the null gap; unbucketed ledger row at the bottom edge.")}

<h4>M3 Three-corpus-channel Englishification (the channel split for site-wide EN)</h4>
<p>Three channels, three methods: <b>(1) frontend copy</b> — 26 files, 3,523 CJK characters → 0, the language-law pin
<code>copy.test.ts</code> (zero CJK, zero fullwidth, zero " (...)" explanatory suffixes; the bracket scan uses the RAW segment set
+ per-hit content suppression F-T4-R7); semantics are carried instead by badge shape / panel position / tiered chips / title +
truncate. <b>(2) backend on-screen strings via the API</b> — constant single point ({C['basis']}) + relations
basis fragments + 52 SKILL_STEPS entries changed to SKILL.md <u>English verbatim</u> ({C['steps52']}; the evidence anchor
{C['skill_inv']} — incidentally fixes the existing contradiction where the contract claimed verbatim while the content was a Chinese paraphrase) + the openapi
zh description language line (zero shape lines). Double sweep prevents recurrence = source-code AST zero-Han scan + five wire render
leg truth probes (<code>tests/test_v008_wire_language.py</code>, F-T3-R2 mutation double-kill).
<b>(3) demo / synthetic corpus</b> = data content is not interface copy (ruling 3A, kept as-is) — the S01 top
"Demo data — synthetic" flag is exactly this rule's on-screen face. The full zh→EN crosswalk table = {C['copy_en']};
neither side may paraphrase.</p>

<h4>M4 RunDetail six-zone information architecture (§7.2 reading order)</h4>
<p>Run Overview → Execution Timeline → Methodology (the cockpit rail moves to this zone's carrier) →
Artifacts → Verification → <b>Raw Events last</b> (search + kind/worker filter + the inline
inspector demoted to second tier). First-screen density budget = only zones 1–2 expanded; observability zero loss (four badges / five states / absent ≠ 0 /
evidence drill all retained). Carrier: {C['rd']} (six-zone testid anchors: run-overview :844 /
execution-timeline :855 / methodology-zone :895 / artifacts-zone :951 /
verification-zone :959 / events-page :659). Evidence: S06 + the vitest six-zone full-order pin
(f041bcc) + e2e_v5 leg D DOM order. <b>purge lesson (self-appearing fix in the same knife)</b>: since R4 the
<code>wt-tone-${{status}}</code> template string was killed by the Tailwind purge of all tone rules = the online
timeline kept drawing empty cream — fixed with a static tone table + a <u>bidirectional purge pin</u> (V2 fix <code>f041bcc</code>).
Lesson: a dynamically assembled class must have a literal anchor, and the gate must pin both directions, "injected → killed".</p>
{fig("r1-06-rundetail-sixzones-1440.png", "<b>S06 RunDetail six-zone top @1440</b> (demo-42-r01: superpowers recognized run, 6 stages) — zone 1 summary + four badges, zone 2 dual-track timeline enters the first screen first; zones 3–6 below per reading order.")}

<h4>M5 Touch / keyboard laws (§7.3)</h4>
<p>Primary interactive controls ≥40px touch height (the M-B3 old-ledger two cases settled); <code>.wt-seg</code> drawn
22px + 40px transparent hit column; keyboard 57 stops zero unlooped, 51 disclosures all flippable; the 20/20-cell matrix
zero overflow zero collision. <u>Registered exception (not silent)</u>: ≤390px wt-seg slivers raw tab_tiny 4 items =
the sole named registration face (the settlement knife supplements the RunDetail@390 leg, honestly reporting the count). Evidence: <code>e2e_v5.py</code>
touch legs (23 evidence rows ×2) + S05/S14.</p>

<h4>M6 Progressive-disclosure directive landed (Roy 12/04 §5 steer)</h4>
<p>"No screen may present a large amount of information at the start" → the InterpretationPanel evidence list is collapsed into a default-collapsed
disclosure (measured 236px→1142px, +906px of secondary details retreating one strike); expansion honest = the six new faces with zero
event_id/raw_ref carriers → <u>no click-to-expand provided</u> (honest absence); existing carrier paths (interpretation
evidence rows, verification/artifact raw hop) expand as before. Evidence: S11/S12 (hop expansion faces) +
<code>InterpretationPanel.test.ts</code>.</p>
{fig("r1-11-artifacts-lane-1440.png", "<b>S11 Artifacts three-state track @1440</b> (demo-42-r10) — each dot = one artifact event, x axis = occurrence time; legend three states = Success solid ✓ / Failed ✕ / Not observed dashed ring (a call to a write tool ≠ file creation success).")}
{fig("r1-12-verification-zone-1440.png", "<b>S12 Verification zone @1440</b> — five states (passed/failed/partial/not_observed/n-a) + the 'running a test command does not mean the tests passed' wording law + the raw hop expansion carrier.")}
{fig("r1-13-raw-events-search-inspector-1440.png", "<b>S13 Raw Events search + inline inspector @1440</b> — zone 6: searching 'tool' narrows + row-expand inline inspector (zero modal) + evidence anchors (canonical #seq · event_id · raw_ref). Clock-shaped query terms use the honest zero-hit copy (F-R4-R2: clock is not in searchable fields).")}

<div class="part"></div>
<h2>Part III · v0.0.8.1 — Superpowers Evidence Landing (pure READ face)</h2>
<blockquote>Core law (owner 12/05 ruling = canonical): <b>"what the agent says about itself is not evidence —
only what a superpowers skill lands in a contract file counts."</b> ({C['changelog81']}:9;
design §1 wording: "what the agent says about itself does not count; only what lands in a file per a superpowers skill counts as evidence")
</blockquote>
<p class="meta">Scope ruling = design §4 all A (1A script+green pairing, 2A per-run attribution, 3A rail
chip + drawer, 4A conflict double-column); knife path = T1–T3 + micro-knives T2f/T2g + closeout knife T4 + costume closeout knives
T5/T5b ({C['ledger81']}). Red-line self-proof: events / collector / storage / interpretation /
ingest / sse / normalizers <b>byte zero-move</b> against lineage base <code>ea8ec66</code>
(<code>test_redline_files_zero_diff_vs_base</code>); openapi pure additive RE-PIN
<code>041871c0…</code>; §15 pure append ({C['pipe15']}).</p>

<h3>3.1 Three-tier evidence law (+ conflict + dedup)</h3>
<table>
<tr><th>Tier</th><th>Acceptance criteria (all from fact-stream verifiable events)</th><th>Semantics / red-line</th></tr>
<tr><td><b>mechanical</b></td><td>command-face tool_call invokes a registered script by <b>call position</b>
(SDD_SCRIPTS five names: task-done / task-brief / task-start / review-package / sdd-workspace)
and the paired tool_result is green (structural <code>exit_code==0</code>, otherwise live-arm status)</td>
<td>task-done writes the done row only when all tests are green = the strongest signal; <b>red / unanswered (green=false / null)
is never promoted — missing data != pass</b></td></tr>
<tr><td><b>file-landed</b></td><td>dual channel (controller ruling): (1) write-semantics tool
WRITE_CHANNELS — path hits contract grammar and the <u>content</u> carries a ledger row; (2) append
command (cat/tee/printf/echo <code>&gt;&gt;</code> or <code>tee -a</code> contract path)
whose <u>verbatim bytes</u> carry a ledger row</td><td>landing is auditable; non-contract-path redirection = zero declaration</td></tr>
<tr><td><b>claim-only</b></td><td>the same row type appears only in assistant prose (message event)</td>
<td>status is always <code>not_observed</code>, <b>never promoted</b> (ADR-0002)</td></tr>
</table>
<p><b>Conflict law (4A)</b>: a claim diverging from the ledger → double-column side-by-side + tiering, no cause attribution. <b>Strongest
dedup</b>: same row, multi-channel takes the strongest; tie takes the earliest seq. <b>Attribution law (2A)</b>: an evidence row is counted at the run that actually wrote
it (cross-run pointers are not double-counted). Grammar-table source = {C['grammar']} (stdlib + hashlib, zero I/O;
derivation code zero methodology vocabulary — source-code scan pin). Carrier and render: {C['derive']}, {C['rail']}.</p>

<h3>3.2 Costume law — this version's hardest attack/defense face</h3>
<p>A "name/symbol <u>wearing a command costume</u>" does not count as a declaration. Three channels sealed layer by layer (owner 12/06 three rulings
T5 + addendum T5b):</p>
<ul>
<li><b>F-T1-R1 call-position law</b>: a script name counts as a call only when it stands at the <b>segment head</b>;
<code>git commit -m '...task-done...'</code>, <code>grep -rn task-done</code>,
<code>cat scripts/task-done.sh</code> = <u>zero declaration</u>; <code>make task-done</code> =
an acceptable low declaration; the trailing-<code>\\b</code> pin prevents <code>task-doneX</code> mismatches.</li>
<li><b>F-A1 + F-A2 grammar-view mask</b> (T5): the command first passes <code>_mask_shell_text</code>,
a same-length mask (depth-0 quote regions and heredoc bodies blanked, quote characters and line structure preserved) — <code>;</code>, <code>&amp;&amp;</code>, <code>&gt;&gt;</code> inside quotes /
heredoc are no longer segment head
or redirection: real grammar verbatim as before, all costumes zero declaration (the quoted path <code>&gt;&gt; "$F"</code> is collaterally
demoted to a low declaration = the safe direction, noted).</li>
<li><b>F-B5 comment channel</b> (T5b): at depth 0, blanked from a word-head <code>#</code> to end-of-line (bash
executes nothing after a word-head #) — <code>echo done # x; task-done 5</code> whole row zero declaration;
mid-word <code>a#b</code> is still grammar as before, <code>#</code> inside quotes does not open a comment, real grammar before the # /
on the next line declares as before (bidirectional control pin). Carrier: {C['mask']}.</li>
<li><b>F-A3 = ruling A (owner 12/06): landing-confirmation face</b> — a write / append whose <u>paired result is
structurally red</u> (exit_code≠0 or live-arm status ruling vocabulary) → <b>zero declaration</b> (the row is discarded outright,
not demoted to claim-only, symmetric with 1A); green or unanswered → file-landed as before. <code>_pair_stream</code>
is the sole pairing carrier (reuse, no new law); wire shape zero change (openapi untouched, no RE-PIN).
<b>F-A4 unchanged</b>: file-landed proves an auditable <u>landing</u>, not that the content is true.</li>
</ul>
<p>Attack/defense settlement ({C['ledger81']}:16-22): dual-seat final review — Seat A attack matrix, 18 probes (7 BREACHED
→ T5 all flipped to zero declaration / 11 controls each as before) → the whole batch permanently pinned into
<code>tests/test_v0081_attacks.py</code> (25 + 6 = <b>31 pins</b>, this disk live-run 31 passed);
Seat B addendum re-verify first REOPEN (F-B5 comment channel) → T5b landing then CLOSED = dual-seat mutual proof closed.
Representative pin names: <code>test_d1_commit_msg_costume_never_mechanical</code>,
<code>test_heredoc_narration_body_costume</code>, <code>test_b5_comment_lead_declares_nothing</code>,
<code>test_fa3_red_append_corpus_zero_evidence_lines</code>, <code>test_d7_prose_claim_never_promotes</code>.</p>

<h3>3.3 UI carrier: rail chips semantics + drawer three tiers + honest empty state</h3>
<p>Each tier one form, shape+word <u>double encoding</u> (color vision not trusted): mechanical = solid anchor, landed = hollow
anchor, claim = warning outline (design §2.4). drawer evidence list per-task (row body + jump to Raw Events
anchor); non-green never chip (a red/unanswered script run = a result word, not a rank badge — the correct 1A reading). <b>Honest
empty state, two faces</b>: a non-superpowers run (famD) = the <code>sdd_evidence</code> key <u>absent</u>
(absent ≠ empty array = methodology carrier not observed; the gate lives at EVIDENCE_METHODOLOGIES in the wire layer) + no rail
no chips; recognized but zero evidence (famE) = the quiet line "No SDD evidence recorded for this run",
not an error, not a guess. meta-window attribution converges (F4→T2f/T2g): the evidence lane and the hints lane share <u>the same
rows source</u> — lesson registered: "before accusing a claim of fabrication, first falsify the probe itself" (T2g reversal,
{C['changelog81']}:76-80).</p>
{fig("r1-08-methodology-rail-chips-1440.png", "<b>S08 Methodology rail + evidence chips @1440</b> (famA all-mechanical corpus) — tier chip clusters hang under the phase nodes (solid anchor = mechanical; this run's five registered scripts all green-paired).")}
{fig("r1-09-evidence-drawer-tiers-1440.png", "<b>S09 evidence drawer three tiers + claim-only trap @1440</b> (famC) — Task 3 'prose says done, ledger has no carrier' = status <b>Not observed</b>, the claim row still rides claim-only tiering, visible (≥3-row DOM assertion); Task 2 conflict pair = claim-only + file-landed <b>double-column side-by-side</b> (4A), the file level holds status.", top=1450)}

{fig("r1-10-evidence-empty-famE-1440.png", "<b>S10 honest empty state @1440</b> (famE recognized but zero evidence) — the drawer emits only the quiet line; no fabrication, no error.")}

<div class="part"></div>
<h2>Part IV · Extreme and Honesty Faces (the evidence disk shared by both versions)</h2>

<h3>4.1 Boundary corpus a–h (V4a design §7.4 → test faces)</h3>
<p>All pinned in <code>tests/test_v008_v4a_edge_corpus.py</code>; this report additionally re-verifies key faces via <u>live injection
into the real app</u> (S03/S07 + the live column of the table below). General rule = missing must not produce misleading analysis:
denominator + n/missing_n/invalid_n honest per face; "no crash" does not count as a pass.</p>
<table>
<tr><th>Face</th><th>Test leg (file:test-name excerpt)</th><th>Measured semantics</th></tr>
<tr><td>bulk ≥10k events</td><td>test_bulk_10k_events_all_faces_exact_under_ceiling:269</td>
<td>hand-computed point values all correct (p50/avg/cohort==total 5400); measured stats <b>330ms</b> / list
<b>83ms</b> / detail <b>373ms</b> (re-measure 376/97/421ms same magnitude) — <b>NOT an SLO</b>,
30s = the honest ceiling gatekeeper preventing an O(n²) regression</td></tr>
<tr><td>long-running run</td><td>test_long_running_multiday…:381</td><td>the run enters only the <b>START-day</b> cohort; p50 nearest-rank exact</td></tr>
<tr><td>multi worker parallel</td><td>test_multi_worker_interleaved…:423</td><td>name-FIFO pairing <u>does not cross streams</u> (K4 mutation pin)</td></tr>
<tr><td>tool failure/retry/rework</td><td>test_tool_failure_retry_rework…:480</td><td>the red-green-incomplete verification face reads <b>PARTIAL</b>, never a silent pass</td></tr>
<tr><td>missing combinations</td><td>test_missing_combo_faces…:575</td><td>usage/duration/verification missing combinations uniformly n/missing_n, honest (absent≠0)</td></tr>
<tr><td>zero-duration</td><td>test_zero_duration_run…:643</td><td>0 = valid measurement: duration_ms:0 <b>present</b>, counted in count, no ledger (K6 mutation pin); timeline true-position tick (S07)</td></tr>
<tr><td>clock skew</td><td>test_clock_skew_single_corpus_sweeps_every_face:669</td><td>one corpus same-sweeps the worker/tool/trends/bottleneck/list faces = expected literal values; negative numbers in the stats JSON <b>zero tolerance</b> (test_no_negative_number_anywhere:219); raw events zero overwrite (:342)</td></tr>
<tr><td>malformed</td><td>test_malformed_requests_answer_honest_4xx_never_500:770 + run_detail endpoint leg:358</td><td>stamp present but unparseable = INVALID split (controller ruling); detail honest 4xx, must not 500</td></tr>
<tr><td>empty store</td><td>test_empty_store_true_zeros…:738 + test_empty_corpus_stats_shape(v1):321</td><td>true 0 with grounded wording, no ledger row; fetch state = Loading + Retry / zone-6 ErrorPanel + Retry (V4b: stats-loading/stats-retry, no-datasource must not falsely claim "no runs")</td></tr>
</table>

<h3>4.2 Identity list (this tip, this corpus, <u>live-computed TRUE</u>)</h3>
<table><tr><th>Identity / assertion</th><th>R1 live disk (demo:42 + sdd_home 83 events + 3 injection runs = 20 runs)</th></tr>
{IDENT_ROWS}</table>
<p class="meta">Source = <code>docs/evidence/r1-shots/r1-facts.json</code> (this report's screenshots,
same-round product); test-face provenance = <code>test_vtn2_failed_cohort_identity…:152/:202/:243</code>
(store door + /ingest door dual corpus) + <code>test_v008_stats.py</code> (sum(runs_n) /
sum(failed_n) base form). The ledger relation of invalid⊆missing: <b>missing_n ≡ runs − count,
semantics unchanged</b> ({C['dur_facet']}).</p>

<h3>4.3 replay idempotence + no-poison (the honest chassis evidence)</h3>
<ul>
<li><b>Front-door law</b>: all corpus goes only through <code>POST /ingest</code> (origin=live, each event has its own
raw twin) — no secret-key shortcut (T3 design; the five fam streams, 83 events).</li>
<li><b>Replay</b>: the same batch of events resent → all duplicate; the evidence face <u>byte-equal</u>; the canonical
rows digest stable (e2e_v0081 leg E: 28 duplicate / 83 rows). This disk live re-verify = the three
replay rows above (252 rows, whole-store byte stable). The <b>first-arrival-is-fact</b> exception is honestly declared: a store grown after the usage column,
re-import always rejected with id-conflict = a conflict, not a backfill (R1 front-door law, CHANGELOG v0.0.8).</li>
<li><b>Read-face no-poison</b>: all stats/evidence fixes live in the read-derivation path — canonical row
sha256 before/after equality pin × both versions (v0.0.8 V1, v0.0.8.1 leg E).</li>
</ul>
<div class="part"></div>

<h2>Part V · Open Items and Pointers (honestly listed, nothing hidden)</h2>

<h3>5.1 Docker / GX10 NOT RUN full roster (sandbox has no daemon / no GX10 — not a new gap this cycle)</h3>
<table>
<tr><th>Version segment</th><th>Status</th><th>Item names (item by item)</th></tr>
<tr><td><b>v0.0.8</b> ({C['checklist']})</td><td class="warn">NOT RUN 0/8</td>
<td>1 usage-bearing replay (same dataset-id rejected=0) | 2 mixed-offset cohort via UI |
3 stats-face expansion honestly absent | 4 Token &amp; Cost card real data | 5 version + EN copy spot-check |
6 route walkthrough (stage filter only via worker carrier) | 7 responsive matrix real device 15 cells | 8 timeline collision
re-measure + zero-cross face</td></tr>
<tr><td><b>v0.0.8.1</b></td><td class="warn">NOT RUN 0/5</td>
<td>1 version spot-check (0.0.8.1 / contract 0.0.3 / produced_by @0.0.7.1) | 2 real home evidence face
(this repo's own v0.0.8.1 ledger is the ready-made corpus) | 3 costume-command real-corpus regression | 4 replay-idempotent real-device face |
5 UI real-render face (drawer-open five windows + three-tier chip naked-eye re-verify + empty state one screen each)</td></tr>
<tr><td><b>v0.0.3.2 / 0.0.4 / 0.0.5 / 0.0.6 / 0.0.7 / 0.0.7.1</b></td><td class="warn">NOT RUN, each segment honestly carried</td><td>prior versions' unclosed items (docs/ROADMAP.md:38) — neither version claims to resolve them</td></tr>
</table>

<h3>5.2 v-next formal register ({C['vnext']}, the sole register)</h3>
<ul>
<li><b>M-B4</b>: the JSX line break makes the colon and value seamlessly adjacent ("Non-workflow skills:Not observed") =
<code>web/src/views/SuperpowersWorkflow.tsx:436</code></li>
<li><b>F-FIN-B1</b>: the <code>ds-chip-label</code> ghost class (JSX render, CSS zero declaration) =
<code>web/src/components/StatusChip.tsx:54</code></li>
<li><b>F-FIN-B2</b>: stale describe (five columns → six columns) =
<code>web/src/views/RunsList.test.ts:90</code></li>
</ul>
<p class="meta">Also: ≤390px wt-seg slivers = <u>touch-law named registration exception</u> (not v-next,
see M5); zone-6 row height +10px trade-off = V3 record. Both versions' v-next face knives must check that section before starting work.</p>

<h3>5.3 Approval status and pointers</h3>
<ul>
<li><b>Both versions pending Roy approval</b>: the ROADMAP v0.0.8 ✅ flag and the v0.0.8.1 ✅ flag are <u>both not flipped</u>;
<u>no tag</u> (latest local tag = v0.0.7.1, <code>git tag -l</code> re-verify); this report knife also
does not flip on behalf, does not tag, does not merge (approval-gate convention).</li>
<li>Approval-package pointers: <code>docs/evidence/argus-v008-approval-package-v3.pdf</code> (v0.0.8
incl. the R+V cycle, the response to the unapproved v2); <code>docs/evidence/argus-v0081-approval-package.pdf</code>
/ <code>.html</code> (RE-PIN after dual-seat CLOSED).</li>
<li>Version-string disk face (trio exception protocol): {C['trio']} — PRODUCED_BY deliberately kept @0.0.7.1 =
the "stamp follows the scan logic" precedent (this version's scan zero change), not drift.</li>
<li>Two verbatim owner CJK quotes inside openapi = contract canonical quotes (<b>KEEP + DECLARE</b>: future
zh→EN cleanup knives are forbidden to convert them).</li>
<li>sentinel / RE-PIN current disk: v0.0.8 chain terminal value <code>1a370048…</code>; v0.0.8.1
<code>041871c0…</code> (pure additive RE-PIN); APP_BASE <code>1c6d4c99…</code>.</li>
<li>This-disk gate (docs-only re-run, tip {BASE}): pytest <b>963 passed + 4 skipped</b> (main-tree
disk-face equivalent 966 + 1 = TMPDIR-conditional reconciliation convention, CHANGELOG v0.0.8.1 on-disk section; zero loss) /
vitest <b>812 passed</b> / tsc + vite build green.</li>
<li>Baseline curve (grow-only): pytest 734+1 (v0.0.7.1 delivery) → 810+1 (T6) → 855 (V settlement) →
935+1 (v0.0.8.1 T4) → <b>966+1</b> (T5b = current tip); vitest 495 → 544 → 763 →
<b>812</b>.</li>
</ul>

<div class="part"></div>

<h2>Self-check · Traceability table (Roy directive → this report's sections → evidence)</h2>
<table>
<tr><th>#</th><th>Owner directive (date · context)</th><th>This report's landing point</th><th>Evidence (screenshot / test / file)</th></tr>
<tr><td>1</td><td>12/04 "v0.0.8 start + in-progress screen text rework: all English, no excessive bracket explanations or small explanatory text"</td><td>2.2-M3, all of 2.1</td><td>{C['changelog8']} T3/T4; copy.test.ts; test_v008_wire_language.py; {C['copy_en']}</td></tr>
<tr><td>2</td><td>12/04 scope ruling "1B 2A 3A 4A"</td><td>2.1-(2)(5), 2.2-M3(3)</td><td>design §4; events.py:77 usage; CHANGELOG T1 section; test_v008_usage.py</td></tr>
<tr><td>3</td><td>12/04 progressive-disclosure steer</td><td>2.2-M6</td><td>design §5; 236px→1142px measurement (CHANGELOG T5)</td></tr>
<tr><td>4</td><td>12/04 UI/UX redesign directive (canonical)</td><td>2.1-(7), 2.2-M4, S01/S04/S06</td><td>design §6; R1–R5 knife group (CHANGELOG addendum section); r5 matrix 15 cells + collision 0/0/0</td></tr>
<tr><td>5</td><td>12/05 approval package v2 review comments, six categories (§1–§6)</td><td>2.2-M1/M4/M5, all of Part IV</td><td>design §7; V1–V5 knives (CHANGELOG V section); test_v008_v1_*/v4a/v4b</td></tr>
<tr><td>6</td><td>12/05 "How can it be called a Trend if it is not connected"</td><td>2.2-M2, S02</td><td>design §7.5a; trendModel.ts:203; e2e_v5 leg A; V-T knife 631e0fa</td></tr>
<tr><td>7</td><td>12/05 evidence law "what the agent says about itself does not count…" + "list to v0.0.8.1"</td><td>all of Part III, S08/S09/S10</td><td>design v0081 §1–§2; §15 append; derive_sdd_evidence; e2e_v0081 A–G legs 30 rows ×2</td></tr>
<tr><td>8</td><td>12/05 scope ruling "1A 2A 3A 4A" (v0.0.8.1)</td><td>3.1 table + conflict/dedup/attribution section</td><td>design v0081 §4; test_v0081_evidence.py; CHANGELOG :33-37</td></tr>
<tr><td>9</td><td>12/06 three rulings, same knife (F-A1 + F-A2 mask / F-A3 = A / F-A4 unchanged)</td><td>3.2 costume law</td><td>evidence_grammar.py:211; test_v0081_attacks.py 31 pins (this disk live-run 31 passed); ledger :16-17</td></tr>
<tr><td>10</td><td>12/06 T5b closeout (F-B5 comment channel)</td><td>3.2 third item</td><td>b5_* 6 pins; gate 963 + 4 (this disk); ledger :18 = dual-seat CLOSED</td></tr>
<tr><td>11</td><td>12/06 R1 directive "write the complete features and mechanisms of versions 0.0.8 and 0.0.8.1 into the report, with screenshots"</td><td>all of this document</td><td>14 brand-new screenshots at this tip (list + sha below); r1_shots.py rebuild script in repo</td></tr>
</table>

<h4>Screenshot list (brand-new shots at this tip, all through the real app + real /ingest door)</h4>
<table><tr><th>File</th><th>sha256 (first 16)</th><th>Size</th></tr>{SHOT_ROWS}</table>
<p class="meta"><b>Rebuild rules</b>: (1) screenshots = <code>docs/evidence/r1-shots/r1_shots.py</code>
(this tip uvicorn + demo:42 + sdd_home + 3 injections, 14 faces per-leg asserted, RED=0); (2) this HTML and
PDF = <code>build_r1_report.py</code> re-run at the same base = byte-identical (all dynamic values pinned to
{BASE}, images taken from committed PNGs, zero timestamps); (3) simplified-char sweep = opencc s2t round-trip identity (roster "才・台・著・裏" + phrase-level exceptions, following the v3 package convention).</p>


</body></html>"""

    OUT_HTML.write_text(html, encoding="utf-8")

    # sweep: zero simplified characters
    from opencc import OpenCC
    import re
    cc = OpenCC("s2t")
    text_only = re.sub(r"<[^>]+>", "", html)
    # strip base64 payloads from the sweep surface (image data, not prose)
    text_only = re.sub(r"data:image/png;base64,[A-Za-z0-9+/=]+", " ", text_only)
    text_only = re.sub(r"&[a-z]+;", " ", text_only)
    conv = cc.convert(text_only)
    SWEEP_EXEMPT = set("才台著裏核群")
    def legit(i, a, b):
        prev = text_only[i - 1] if i else ""
        if a == "制":            # the "zhi" face (jizhi "mechanism" / zhizuo "make"): legal ONLY in jizhi (mechanism)
            return prev == "機"
        if a == "准":            # v3 roster: "zhun" passes ONLY inside pizhun (approval)
            return prev == "批"
        return False
    diffs = sorted({(a, b) for i, (a, b) in enumerate(zip(text_only, conv))
                    if a != b and ord(a) > 0x2000 and a not in SWEEP_EXEMPT
                    and not legit(i, a, b)})
    if diffs:
        print("SIMPLIFIED-CHAR HITS:", diffs)
        sys.exit(1)
    print("sweep: zero simplified chars OK; unique CJK =",
          len({ch for ch in text_only if "\u3400" <= ch <= "\u9fff"}))

    subprocess.run(["chromium", "--headless", "--disable-gpu", "--no-sandbox",
                    f"--print-to-pdf={OUT_PDF}", "--no-pdf-header-footer",
                    str(OUT_HTML)], check=True, capture_output=True)
    from pypdf import PdfReader
    print("PDF:", OUT_PDF, OUT_PDF.stat().st_size, "bytes,",
          len(PdfReader(str(OUT_PDF)).pages), "pages")


if __name__ == "__main__":
    main()
