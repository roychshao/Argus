# Argus v0.0.4 SDD Ledger — 歸檔(2026-12-02,Task 5 closeout)

本檔是 v0.0.4 開發過程的 SDD ledger 正式歸檔(原始工作檔在 gitignored
`.superpowers/sdd-v004/progress.md`,歸檔時內容逐字保留於本檔)。

- **Plan:** `docs/superpowers/plans/2026-12-02-argus-v004.md`
- **Design spec:** `docs/superpowers/specs/2026-12-02-argus-v004-design.md`
- **Per-blade briefs/reviews:** `.superpowers/sdd-v004/task-N-{brief,pkg,report,review}.md`
- **交付:** 分支 `v0.0.4`,BASE `9775bc7` →(T2 iter_raw 分塊 473cc66)→(T1
  RuntimeRegistry be23b5c..b6f55ee)→(T3 /stats 071a01b + 文件 carry 025c71e、
  R-T3-1 腳註 5ed1e47)→(T4 demo 產生器 7f8f828 + 統計卡 40604cb)→(T5
  f7711b3 release 標記 + fb88f2c 窄屏換行 + docs closeout)→ tag `v0.0.4`。
- **收斂數字:** 339 pytest + 1 環境性 skip(340 collected)/ 270 vitest /
  tsc / vite build 全綠;e2e_v004.py 16/16 PASS(§7 流程 1–12 原樣 +
  stats/label 步驟 13–16);contracts/ 對 v0.0.3.2 = /stats additive only
  (零刪除行),storage SQL DDL 零變動;假 runtime 零核心 diff hash-pin
  在案(STORAGE 常數未動、APP pin 依評論由 T3/T5 合法重釘)。
- **版本分流(T5 裁定,review F4):** `InstanceInfo.version` /
  `FastAPI app.version` = 產品發佈 **0.0.4**;`capabilities.contract_version`
  = 契約身分 **0.0.3**(additive /stats 以 404 feature-probe 發現,
  ADR-0004 §Decision.4 + openapi /stats 節 OWNER 裁定——不 bump 契約鍵)。
- **Docker/GX10 實機驗證:本版 NOT RUN(沙箱無 daemon)** — 後續清單見
  `docker/CHECKLIST.md` §v0.0.4(產出未執行)。
- **截圖環境(AMENDMENT 12/02,Roy-facing):** `.superpowers/sdd-v004/shots/`
  之 `v004-final-*.png` 為 **demo-seeded**(`python -m argus.demo seed` 手動
  seed,橫幅在場,sidebar 顯示 v0.0.4);`v004-stats-empty-1280.png` 為空庫
  誠實對照(真 0 / Not available / 無橫幅)。產品啟動從不自動 seed。

---

## 原始工作 ledger(progress.md 逐字)

# Argus v0.0.4 SDD Ledger
- 12/02 plan/design committed (branch v0.0.4, BASE 9775bc7). Baseline 299/256. Rulings: stats cards unblocked by OWNER w/ synthetic-via-real-door discipline; F1 default = NO auto-seed (manual `python -m argus.demo seed` only) pending Roy challenge.
- Order: T2 -> T1 -> T3 -> T4 -> T5 (dependency graph note in plan).
- 12/02 RULING F1-RESOLVED: no auto-seed; ALL Roy-facing screenshots demo-seeded (+one honest empty-db control shot). Briefs re-extracted (T1/T3/T4/T5).
- Task 2: report DONE (473cc66; 301 pytest; baseline 250k single-breath reader-wait breaches 1.4-2.1s -> chunked max 13.5ms; mutation RED both ways; stress 0 fail). Deviation ACCEPTED w/ data: raw_id keyset not rowid (rowid exposes insertion order vs frozen replay contract; rowid prototype measured worse). Corpus test skips on <500MB tmpfs (honest guard). Reviewer dispatched; T1 waits for verdict (shared full-suite surface).
- Task 2: review = PASS/PASS (order-identity byte-proof, BASE RED x8.7 reproduced, 40-combo mutation caught). Minors CARRIED->T1: (a) islice(4n) stuck-cursor guard in the two chunk tests; (b) empty-string keyset floor -> pin raw_id-format invariant w/ assertion. Task 2 complete. T1 dispatched w/ carries.
- Task 1: report DONE (be23b5c+61081e5+a5bb1d7+b6f55ee; 317 collected/316 pass/1 env-skip, corpus test honest tmpfs guard as at BASE; ZERO existing assertion edits — 301 baseline green unchanged). RuntimeRegistry = single dispatch + single crossing point (import-direction lint AST 6 tests, positive control non-vacuous); fakeruntime fixture walks full pipeline w/ storage.py/app.py BASE-hash pin (mutation RED proven: core-touch, re-hardcoded hermes branch, stuck cursor 0.03s-FAIL, direction violation). Carries (a)(b) DONE incl. follow-up b6f55ee (baseline default-chunk read needed the islice cap too). F3: no debt — app/query/storage had no runtime branches. Guide zh-TW written from fixture. Concerns for review: sqlite3.Error catch stays hermes-shaped (guide §1①), tool_map cache is process-wide-once (unchanged v0.0.3 semantics), reader_hint has no consumer until T3+.
- Task 1: report DONE (4 commits be23b5c..a5bb1d7; 316+1skip; zero-assertion-change refactor; fakeruntime full-pipeline + sha256 zero-core-diff pin; lint w/ positive control; mutations 4/4). CARRIED->T3: must update zero-core hash pin in its own commit (app.py legitimately changes — pin comment documents); reader_hint finally consumes; import_home hermes-shaped catch documented as degradation-in-read() contract (guide §1①). Reviewer dispatched.
- Task 1: review = PASS/PASS (hidden-dispatch mutation caught by degradation test; dynamic-literal import lint bites; hash-pins == BASE blobs verified; deregistration honest). F1 correction HERE (report wording): CLI has NO --runtime flag (hermes-only) — truth carried into T3. Task 1 complete. T3 dispatched w/ MANDATORY: update zero-core hash pin in own commit (app.py legitimate /stats edit), guide fixes F2 (lifecycle/CLI reality/cache staleness) + F3 (static-lint caveat note), reader_hint consumption point decided (or documented why N/A).
- Task 3: report DONE (071a01b+025c71e; 330 collected; mutations 4/4; pins updated honestly; reader_hint N/A documented; no capabilities touch). Deviation to adjudicate: by_status 4th key 'unknown' (honesty-law sum==runs vs spec literal). CARRIED->T4: keep demo: prefix grammar (or re-pin); UI must bucket unknown status key. Reviewer dispatched.
- Task 3: review = spec PASS(+docs carry)/quality PASS. R-T3-1 RECORDED (footnote added to design spec by controller). F2: prefix grammar loose -> CARRIED->T4 as binding (tighten query probe w/ exact ^demo: anchor + pin test w/ my-demo trap corpus; query.py now unlocked for T4). Task 3 complete. T4 dispatched.
- Task 4: review = PASS/PASS. F1 wording note (340 vs 339+skip env). F2: ^demo:\S tightening DECLINED (spec-faithful as-is; documented edge). F3 cosmetic wrap deferred. F4: version label v0.0.3 -> T5 (release-label step: backend version bump constant + guide consistency). Task 4 complete. T5 dispatched.
- Task 5: DONE (f7711b3 release-label F4 close [app.version+InstanceInfo.version=0.0.4 RELEASE vs capabilities.contract_version=0.0.3 CONTRACT — split pinned by test; APP_BASE hash pin re-landed per its comment; T3 openapi negotiation text + ADR-0004 §4 say feature-probe, NOT a contract bump -> contracts/ untouched in T5] + fb88f2c 360px demo-corpus h-overflow fix [theme.css td flex-wrap]; e2e_v004.py 16/16 PASS [flows 1-12 verbatim + 13 label/14 demo-seeded stats truth table/15 empty-db true zeros/16 five-viewport re-shots]; gates 339+1skip/340 collected, 270 vitest, tsc, build; contracts diff v0.0.3.2..HEAD = /stats additions only, zero deletions; docs closeout + ledger archive + tag v0.0.4 local-only [no remote]. F1 wording honored: roll-up says 339+1 skip, NOT "340 passed".)
