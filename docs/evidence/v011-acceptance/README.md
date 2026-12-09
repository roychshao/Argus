# docs/evidence/v011-acceptance — Stage-4 endgame knife (chain alive under scratch-lit gate 2)

Base: branch `v0.0.10` tip `43b1411`. Mainline assertions unchanged by this
knife: `argus/skill_def.py:112` == **False** (the flip stays un-applied,
awaiting owner approval of `docs/superpowers/plans/2026-12-09-bladeA-execution-package.md`),
`contracts/argus.openapi.yaml` == `bafec670…` (zero bytes moved here),
`argus/deviations.py` == `522b190d…`, golden aggregate == `040c9591…`
(re-run at this knife, 44/44), no tag/version. Every lit-state run lives in
a **scratch worktree** (`.superpowers/wt-s4`, flip diff applied, never
committed); scratch != authorization.

| file | content |
|---|---|
| `REPORT.md` | the v0.0.11 acceptance report (plain language: what ships, every problem solved + how, limitations, risks, anchors) + the executable RELEASE CHECKLIST (§7) |
| `s4_chain_under_flip.py` | the Stage-4 script — live uvicorn on flipped code + demo 42 + sdd_home families via `/ingest` + ONE fresh-synthetic SKILL.md double-loaded ANSWERED through the collector B1 write-path; 32 legs (wire law, schema validity, dark control, UI faces) |
| `s4-synthetic-SKILL.md` | the fresh synthetic contract; its `sha256sum` == the wire `contract_sha256` == the UI chip title == `267f1d60239e488e…ecddf7e5` (the money-shot anchor) |
| `chain-under-flip-run1.txt` / `-run2.txt` | two independent full runs — ALL GREEN 32 legs; contract/deviation faces byte-identical between runs |
| `money_run.wire.json` / `famc_lit.wire.json` | the lit RunDetail faces (money run: 2 real-sha rows + 1 Unverified row, sources non-null; famC: 4 no-sha rows, deviations key absent) |
| `s4-01-skillplane-money-1440.png` | the skill_contracts face on the money run: two per-load rows, DECLARED Absent / DETECTED Load observed / STEPS Not observed, sha chip `267f1d60…f7e5` on each |
| `s4-02-deviation-face-money-1440.png` | the deviations face lit: `Unverified · v 267f1d60…f7e5 · load 2` — real contract version binding on pixels |
| `s4-03-rundetail-money-full-1440.png` / `s4-05-rundetail-famC-full-1440.png` | full RunDetail pages, money run vs famC (honest-absence twin) |
| `s4-04-skillplane-famC-doubleload-1440.png` | famC-style double-load under flip: 4 rows, zero sha chips, "Contract hash not provided" — absence rendered as absence |
| `facts_s4.json` | machine ledger of the 32 legs |
| `e2e-v5-flip-run1.txt` / `e2e-r5-flip-run1.txt` | house playwright walkers at the flipped state: v5 23 legs ALL GREEN; r5 44 legs ALL GREEN |
| `e2e-v0081-flip-run1.txt` | the seam: walker crash at the rail-drawer leg (locator resolves, element not visible) |
| `e2e-v0081-dark-control-also-red.txt` | the attribution: the SAME crash against the UNFLIPPED mainline — pre-existing drift, flip-independent |
| `walker-fix-v0081-open-run.txt` | the gap-fill: gitignored house walker `open_run` gains the fold-disclosure step (provenance comment cites the 12/09 collapse ruling); product code untouched |
| `e2e-v0081-flip-probe.txt` | diagnosis capture: `sp-hero` display:none — the rail ships COLLAPSED now |
| `e2e-v0081-flip-run2-fixed.txt` | the fixed walker at the flipped state: 30 legs ALL GREEN |

Pin ledger continuity: this knife moves ZERO pins; the five-pin/lit-state
aggregate stays `dc2e08dd…` as recorded in `docs/evidence/v011-bladeA/successor-table.txt`.

## The chain, in one line per stage

* load → detection: profile-agnostic closed-set scan (A1 era, legs at tip)
* detection → observation: windows + full-text carrier (Z-CAR B1)
* observation → deviation: Model B per-window adjudication (A3) + null-channel
  step-back (L2 fix `c6e76a8`, dormancy proven both states)
* deviation → wire: Appendix A shapes (Blade-B `9299108` @ `bafec670`)
* wire → UI: **this knife** — under the scratch-lit flag, the faces paint on
  real runs, the sha anchors reconcile independently, honest absence paints
  nothing, and the dark control proves pure insertion on NEW data.

Verdict: **full chain alive** — money shot achieved, no product seam found;
the one break (v0081 walker) was attribution-proven pre-existing UI-law drift
and fixed in the walker itself.
