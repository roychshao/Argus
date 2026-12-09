# 2026-12-09 — Argus L2 trace knife: DeviationSource.contract_sha null channel

Status: RESOLVED — implementation defect found, classified, fixed in the
read/derive path, regression-proven. No OpenAPI bytes moved, no golden
drift, Gate 2 untouched. Closes the hazard-sweep L2 hand-off item
(`docs/evidence/v011-bladeB/hazard-sweep.md` §3-L2).

## 0. Mandate & scope

Owner 12/09 broadened mandate (research→plan→implement→test→commit) for
the L2 item: 「DeviationSource.contract_sha can ride null when an
Unverified-row tail window's result never landed — windows.py:88 law +
code's own `if s["contract_sha"]` filter admit the channel; ZERO current
corpus triggers it.」 Fix allowed iff a clear implementation defect
without altering approved contracts/architecture. Two candidate cures
were pre-enumerated by the sweep as contract-text changes (nullable
`type` / required-除名) = owner-decision territory; this knife instead
found a derive-side cure that makes the code conform to the approved
contract AS WRITTEN — no contract text change, no owner decision needed.

## 1. Full trace (evidence: docs/evidence/v011-l2/trace.md)

Origin `skill_def._load_row` (conditional-key absence, :225-230) →
`windows.build_windows` maps `contract_sha=None` for never-landed loads
(windows.py:88-91 law, :111) → `deviations._source` ALWAYS emits the key
(:501) → wire-reachable channel = `unverified_rows` tail selector
(`max(load_ordinal)` over ALL windows, :686) feeding `_source` (:695):
gate 2 (`carrier_available` :168) is ANY-window-scoped, so an early
contract window lights the wire while the no-sha tail rides a null
source. Storage: deviations are pure read-time derivation (query.py
:1284-1299) — raw events never rewritten, fix must be (and is) derive
-path. API: APPLIED Appendix A `DeviationSource` (contracts/
argus.openapi.yaml :3003-3010 @ bafec670) = `contract_sha` **required +
non-nullable string** `^[0-9a-f]{64}$` — the ratified contract admits
NEITHER null NOR key-absence here (contrast SkillContractEntry, where
the 12/09 amendment made absence legal; contrast seq_hi, where null is
explicitly typed). UI: api.ts:512 declares it `string` (non-optional);
DeviationBlock.tsx:89 guards `typeof` → renders chip-less (no crash,
silent evidence loss).

## 2. Classification verdict

**Implementation defect (derive path)** — not intended-nullable (no
approved doc blesses a null; §3 defines `contract_sha` as「該窗宣告域之
契約版」 and the windows.py law says such a window HAS no declared
domain; a source naming a domain-less window is self-contradictory),
not a data-flow bug (every upstream hop is law-conformant). The code's
own falsiness guards (:557, :697) mark the author's awareness on the
sibling fields — the sources[] field alone missed its guard.

## 3. Triggerability & wire-today (machine evidence)

Why zero corpus triggers: three joints must coexist (earlier window
with a contract declaring an unexecuted verification ⇒ S2/S3 firing +
LATER load whose result never lands ⇒ tail owns no sha + wire gates
open). q_p6 five-leg corpus: every run's last load landed (all-sha
legs) or no Unverified fires (leg-2 real-sha face); golden corpus legs
end on landed loads.

Synthetic corpus (test family ③, `run-l2`): skill_load(fake-user-skill,
fixture) → read_file → run_status done → UNANSWERED trailing
skill_view call. PRE-FIX wire today: `"contract_sha": null` — key
PRESENT, value null; `jsonschema.validate` against the applied
DeviationEntry: **VIOLATION「None is not of type 'string'」**
(wire-evidence-pre-fix.txt). UI behavior: sha chip silently absent.

## 4. Minimal fix (shipped)

`argus/deviations.py unverified_rows` (+23/−1, docstring + step-back):
when the run's last window carries no contract_sha, the source
container steps back to the LAST window that DOES — the run's most
recent contract window. Honesty: names the window that genuinely owns
the declared domain behind the verification claim (REV4 §2.6 per-load
binding), never fabricates; under an open gate 2 the step-back always
exists (probe = ANY-window sha ⇒ carrier present); fully contract-less
window lists stay wire-DARK (probe False) and keep the pure-function's
defensive face byte-identical (null never leaves the derive layer).
Zero behavior change on every existing corpus (tail already carries a
sha ⇒ fallback dormant) ⇒ golden byte-equal. Rejected alternatives:
omit-key (violates `required`), nullable type / required-除名 (both =
contract-text edits = the sweep's own「另案 owner 裁決」 items — not
needed once the derive side conforms).

## 5. Gates

- Pre-commit board (dirty tree incl. new suite): 1565 passed, 1
  xfailed (= tip 1560 nameset + 6 new legs; the 3 skip legs of prior
  evidence runs executed green in this environment) — ZERO failures.
- Golden: `golden_wire.py` 44/44 legs, aggregate digest
  040c9591ea… — byte-equal to the Blade-B tip digest (zero wire drift;
  the fix is corpus-invisible exactly as designed).
- Sym 14 + span sentinels: green inside the board (incl. the R6
  openapi sentinel — file untouched, hash bafec670 asserted).
- e2e trio: NOT run — web/ zero touch.
- OpenAPI: byte-identical (sha256 assert in evidence README).
- Gate 2: `skill_def.py:112 SKILL_CONTRACTS_WIRE = False` unchanged.
- Mutation leg: regression suite against pre-fix code = 4 RED / 2
  green (the two insensitive legs are precisely the zero-drift pins);
  on fixed code 6/6 green (regression-legs.txt).
- Post-commit: full board re-run mandatory — logged in
  `docs/evidence/v011-l2/post-commit-board.txt` (second commit leg).

## 6. Blade-A consequence

Blade-A may assume the deviations face's contract_sha channel is
CLOSED: every wire-visible DeviationSource carries a real sha string.
Residual seam (non-wire): if A4 ever mounts a contradictions provider
whose firings can land in domain-less windows, the §3 step-back law
must be honored there too — flagged here, no current code path
(TableObserver.contradictions == [], deviations.py:296-298).
