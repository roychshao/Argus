# v011-L2 evidence — DeviationSource.contract_sha null channel (fix knife)

Base: tip 9299108 (Blade-B applied; openapi bafec670; Gate2
skill_def.py:112 False — both UNTOUCHED by this knife, asserts below).

| file | content |
|---|---|
| `trace.md` | end-to-end file:line trace (origin→derive→storage→API→UI) + cited verdict |
| `wire-evidence-pre-fix.txt` | synthetic corpus on PRE-fix code: key present, value `null`; jsonschema VIOLATION `None is not of type 'string'`; 4/6 regression legs RED (load-bearing proof) |
| `wire-evidence-postfix.txt` | same corpus, same script on fixed code: real sha on the wire, schema check PASSES applied DeviationEntry |
| `regression-legs.txt` | new suite green leg-count summary |
| `post-commit-board.txt` | mandatory post-commit full-board rerun (committed-state protocol) |

## Asserts (this knife)

- `sha256sum contracts/argus.openapi.yaml` ==
  bafec6703daec69b27d3eb1c0494a04c09d4857d99463d92d2f933e7f2c2447a
  (byte-identical to Blade-B tip — ZERO OpenAPI bytes moved)
- `sed -n 112p argus/skill_def.py` == `SKILL_CONTRACTS_WIRE = False`
  (Gate 2 stays dark pending Blade-A owner approval)
- product diff = `argus/deviations.py` only (+23/−1, all inside
  `unverified_rows` read/derive path); storage/DDL/raw plane: zero
- golden: `golden_wire.py` aggregate ==
  040c9591ea148d9d01e537185b3b18ceb664c5a5613a0182fe98b81c3ea9b7df
  (44/44 legs, byte-equal at the pinned tip digest — zero wire drift)
