# v0104-profilespec design knife — gate log (2026-12-11)

- baseline tip `eaca53a`: golden_wire `ok: 44 responses`,
  GOLDEN-SHA256 `1f41b393728fe6c62f36d51d550623fb178e0e67df495fc1ac67124593e48e60`
  (current-state; supersedes skill-note 040c9591… which predates v0.0.10.2/3
  wire faces — drift recorded honestly, this knife changed nothing).
  raw outputs = ./golden-run/
- symmetry: 14 passed. full board: 1257 passed, 1 skipped (nameset 1258 tip).
- opencc-zero-simplified scan over ADDED content: 0 (qun/zhun character-class variant
  noise resolved by wording; literal-qun to literal-zu (U+7D44) family etc. — whole-file scan, new files).
- audits grounding the doc: two read-only subagent sweeps (contracts §1-§22
  + blocker register; frontend hardcoding inventory 11 sites + wire types),
  file:line cites carried into §6-§8 verbatim.
- code diff: NONE (docs/ only; see GATE-DIFF assertion in commit flow).

## REV1 (owner brief 12/11 REV1, design-only)
- baseline unchanged tip `02bdc47`+docs (REV1 pure docs, baseline citations
  same as v0: golden 44 legs 1f41b393…, sym 14, full 1257+1S — the REV1
  knife did not touch code, reusing the same board).
- opencc scan over REV1-added/edited content: 0 (includes shi-tu/ke-da/pi-zhun/gan-yu/zi-jie
  family fixes; qun/gan variant-noise dissolved by rewording).
- revision registry = design doc §12 (5 verdicts: REFRAMED / TIGHTENED×3 /
  CONFIRMED+EXTERNALIZED); extension count 4→4 (no additions); code diff = 0.

## REV2 (owner brief 12/11 REV2, design-only)
- code probes this knife (read-only): profiles/__init__.py:85-114 (_ROW_SLOTS
  covers 3 blocks' row slots; enums ~:74-80; regex table separate) ·
  steps.py:1465-1471 (_evidence_view closed plane = grammar rows, never
  fingerprints) · test_extensibility_fake_runtime.py:178-181 (FINGERPRINTS
  roster; §21.3 bridge unwired) · events.py:44 · superpowers.py:88-109.
- boards reused from tip baseline (docs-only, zero code diff): golden 44 legs
  1f41b393…, sym 14, full 1257+1S.
- opencc zero-simplified scan on REV2 content: 0. Self-review caught and
  fixed: §3 edge example contradicted REV2-L4 (retry source not a gate) ->
  gate-anchored; ghost cite §7-A5 -> A4; dan-diao/lai/jing/zhun family wording.
- extensions 4 -> 4. No code, no RE-PIN, K0 not entered. Awaiting owner.

## REV2.1 gate (12/11 final round, docs-only)
- code diff: **0** (git status only docs/evidence eight files; no RE-PIN, sha untouched)
- full pytest (pre-commit tree==this commit tree): **1257 passed, 1 skipped** (54.7s)
- golden/contract pin legs: 20 passed
- `gen_example.py` → `tomllib` parse **OK**; `validate_example.py`: **PASS 134 checks** (roster+L1–L9+L7'+T1–T3+V layers)
- opencc traditional check: residual only the zhun character U+51C6 (standard legal usage); beta miswrites corrected/registered across the whole text (§5.5, §15-M1)
- real errors caught by actual runs (proving machine verification is not formal): (1) inline key on the header line = illegal TOML; (2) setup optional's requirements slot dual-source → L7' converged

## REV2.2 gate (12/11, design-only)
- code diff: **0** (docs/evidence only; no RE-PIN)
- rule-coverage harness `validate_example.py`: **positive 0 violations + negative 21/21 caught** (SPEC-CONSISTENCY PASS; one must-fail variant per V/L/S rule, replacing the REV2.1 "134 checks" sample self-check)
- tomllib: PASS (gen_example.py regenerated, §8 embedded file verbatim isomorphic)
- design errors caught by actual runs (proving the negative harness is not formal): the carries dotted-form variant was once let through by the REV2.1 harness (rule-id misjudgment) → fixed by this knife; artifact.node bare name vs kind:id inconsistency → unified: cross-block references must carry kind:
- opencc traditional check: residual only the legal usages zhun U+51C6 and xia-you's you U+6E38 (traditional)
- full pytest: this tree has no code changes, following the used tip 1257P+1S (next leg re-run after commit)
- committed-state re-run: first run 3F+27E was jitter from /tmp just filled by chromium rendering; **re-run 1258 passed (all green)**, nameset identical to baseline

## REV2.2.1 gate (12/11, consistency close-out)
- code diff: 0 (docs/evidence only; no RE-PIN)
- harness rewrite: rule ids fully tabulated **26 rules** × (positive construction + must-fail variant) =
  **46 negatives all caught + positives 0 violations** (coverage-matrix.txt = the harness's raw output)
- the harness's own defects caught and fixed (honest registration): RC2 "gate out-edge missing on=" dead condition (negative
  was once counted by L6.out = false coverage), allidx kind/slot key inversion
- tomllib: PASS; §8/§13.4/roster three places same body (pointer bare name / reference kind:id)
- opencc: residual zhun U+51C6 (legal usage) and xia-you's you U+6E38 (traditional), zero simplified elsewhere
- §1–§16 whole-text consistency recheck: 9 mixed-writing spots fixed, presence cross-row claims 3 spots folded into RC,
  shadow plane/beta/requirements re-scan zero residual

## REV2.2.2 gate (12/11)
- code diff: 0; no RE-PIN
- four-layer verification all green: tomllib | **jsonschema real-library self-test PASS** (generated
  preview against the example; caught on the spot workflow.version/grammar.version two presence
  drifts — roster claims required, example and harness both missed; fixed, harness adds four version checks) |
  semantic harness POS 0 violations | coverage matrix 29 rules × 56 negatives, **every rule's target-only negative
  present** (rooted out REV2.2.1's four false-positive negatives and reworked them)
- §2 empty-list law vs the example's pins=[] self-contradiction: closed via the EMPTY-OK table
- opencc: zero simplified residual (zhun U+51C6 / you U+6E38 are legal traditional usages)

## REV2.2.3 gate (12/11)
- code diff: 0; no RE-PIN
- four layers: tomllib | jsonschema positive PASS + **must-reject three probes all REJECTED**
  (pre-fix NOT CAUGHT recorded on file — REV2.2.2's form-layer blocking was originally fake work: dual-nesting bug +
  if-hole were real, both fixed) | semantic harness POS 0 | 28 rules × 57 negatives target-only all caught
- RC2.fail over-law self-withdrawal (L6 explicit fail set ≥0); event: out of the reference space;
  (from,on) uniqueness error claim withdrawn; stated= verbal law deleted
- three cross-check sweeps to zero: event:/stated/bare regex in roster

## REV2.2.4 gate (12/11, three-point fixpoint)
- code diff: 0; no RE-PIN
- Schema layer: positive PASS + must-reject three probes all REJECTED (run on real files);
  §13.4 body excerpts re-extracted from the fixed preview (stale broken-version residue cleared, file-text consistency
  reverified: properties.properties residual 0, if+required three places present)
- semantic harness 28 rules × 57 negatives kept all caught; opencc zero simplified residual