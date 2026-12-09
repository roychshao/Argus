# L2 trace — DeviationSource.contract_sha null channel (file:line hops)

Probe corpus: `tests/test_v011_l2_null_channel.py` family ③; scratch
repro outputs in `wire-evidence-pre-fix.txt` / `wire-evidence-postfix.txt`
(same script, only `argus/deviations.py` differs).

## 1. Origin (derive construction)

- `argus/skill_def.py:210-237` `_load_row` — the conditional-key law
  (established never-fabricate idiom): `contract_sha256` is set ONLY
  when the load's result twin landed and its raw text parsed
  (`:225-230`); an unanswered load row carries NO `contract_sha256`
  key (`:205-206` registers pending calls as rows).
- `argus/windows.py:99-117` `build_windows` — window field mapping
  `contract_sha = row.get("contract_sha256")` (`:111`) → `None` exactly
  when the load never landed. Law text: `windows.py:88-91`「A load whose
  result never landed carries NO contract_sha: its window still ENDS
  the previous window … but it owns no declared domain (honest
  absence…)」.

## 2. Propagation (deviations consumers)

- `argus/deviations.py:485-502` `_source` — ALWAYS sets the key
  (`"contract_sha": win.get("contract_sha")`, `:501`): falsy window →
  `null` on the source.
- Wire mount (`argus/backend/query.py:1271-1299`): gate 1
  `DEVIATIONS_WIRE` shipped True (Z-R STAGE 1, `deviations.py:136`);
  gate 2 `carrier_available` (`deviations.py:162-168`) = ANY window
  with a sha — an EARLIER window lights the gate while a LATER no-sha
  tail exists. `derive_deviation_rows` firing sources (`:388/:398/
  :417/:469`) can only fire where a contract was parsed —
  `contract_of` returns None for no-sha windows (`windows.py:183-185`)
  → those sources' `contract_sha` is structurally always a string.
- **The channel**: `unverified_rows` (`deviations.py:679+`) names
  `tail = max(win_list, key=load_ordinal)` — the run's LAST window
  regardless of whether it owns a contract — and feeds it to `_source`
  (`:695`). The code's own falsiness guards prove the author knew:
  coalesce filters `if s["contract_sha"]` (`:557`) and
  `contract_versions … if tail.get("contract_sha") else []` (`:697`)
  — but `sources[]` kept the null. TableObserver ships
  `contradictions() == []` (`:296-298`), so the RuleObserver seam
  (test-mode only, `test_v011_q_p6_e2e.py:408`) is the only other
  theoretical path and never mounts on the wire.

## 3. Storage

None. Deviations are read-time derived (query.py mount above); raw
events are never rewritten (storage red line, `windows.py:43-46`
module docstring). Fix therefore lives ONLY in the derive path.

## 4. API surface (APPLIED Appendix A @ bafec6703… in
`contracts/argus.openapi.yaml`, knife 9299108)

- `DeviationSource` (`:3003-3010`):
  `required: [window, contract_sha, evidence]`;
  `contract_sha: { type: string, pattern: "^[0-9a-f]{64}$" }` —
  **required and NON-nullable**. `additionalProperties: false`.
- Contrast `SkillContractEntry` (`:2975-2989`): `contract_sha256` is
  an OPTIONAL key (NOT in `required`) — the owner 12/09 amendment made
  conditional-absence legal THERE; DeviationSource has no such
  amendment — key-absence would violate its `required` just as hard as
  `null` violates its `type`.
- `ContractWindow.seq_hi` (`:3019`) shows the codebase's nullable
  idiom when null IS intended (`type: [integer, "null"]`) — absent
  for contract_sha.

## 5. UI (web/src)

- `web/src/api.ts:507-512` — TS mirror declares `contract_sha: string`
  (non-optional), citing the required list; a runtime null lies to the
  type.
- `web/src/components/DeviationBlock.tsx:89-91` — renders the sha chip
  under `typeof s.contract_sha === "string"`: TODAY a null renders as
  silently chip-less (no crash, no evidence link); `contract_versions`
  `[]` yields no version chips. The UI already tolerates the shape —
  the contract does not.

## 6. Verdict

**Implementation defect in the derive path** (not intended-nullable,
not a data-flow bug): every upstream hop is law-conformant (§1); the
defect is the single point `unverified_rows`' tail selector naming a
window that owns NO declared domain into a field that
schema-spec §3 (`plans/2026-12-08-argus-schema-spec.md:77-79`:
`contract_sha` = 「該窗宣告域之契約版」 — the contract OF THE NAMED
window) and the ratified wire node both take as a real contract.
No design doc authorizes a null here; hazard-sweep §3-L2 registered
ONLY contract-text cures (`type [string,"null"]` / required-除名 =
separate owner ruling) and explicitly deferred the whole item. The
derive-side cure makes the code conform to the APPROVED contract
as-written — no OpenAPI touch, no amendment, no new owner decision.
