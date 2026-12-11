# v0104-profilespec design knife — gate log (2026-12-11)

- baseline tip `eaca53a`: golden_wire `ok: 44 responses`,
  GOLDEN-SHA256 `1f41b393728fe6c62f36d51d550623fb178e0e67df495fc1ac67124593e48e60`
  (current-state; supersedes skill-note 040c9591… which predates v0.0.10.2/3
  wire faces — drift recorded honestly, this knife changed nothing).
  raw outputs = ./golden-run/
- symmetry: 14 passed. full board: 1257 passed, 1 skipped (nameset 1258 tip).
- opencc-zero-simplified scan over ADDED content: 0 (群/准 class variant
  noise resolved by wording; 字面群→字面組 etc. — whole-file scan, new files).
- audits grounding the doc: two read-only subagent sweeps (contracts §1-§22
  + blocker register; frontend hardcoding inventory 11 sites + wire types),
  file:line cites carried into §6-§8 verbatim.
- code diff: NONE (docs/ only; see GATE-DIFF assertion in commit flow).

## REV1 (owner brief 12/11 REV1, design-only)
- baseline unchanged tip `02bdc47`+docs（REV1 純 docs，基線引用同 v0：
  golden 44 legs 1f41b393…、sym 14、full 1257+1S——REV1 刀未動碼，複用同盤）。
- opencc scan over REV1-added/edited content: 0（含 视图/可达/批准/干預/字節
  族修正；群/干 variant-noise 以改寫消解）。
- revision registry = design doc §12（5 項 verdicts：REFRAMED / TIGHTENED×3 /
  CONFIRMED+EXTERNALIZED）；擴充計數 4→4（無新增）；代碼 diff＝0。
