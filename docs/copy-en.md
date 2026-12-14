# Argus v0.0.8 — copy crosswalk (zh → EN) — T4 frontend copy + T3 backend on-screen strings

Single shared vocabulary with the backend wire strings; the backend half of
the table lives in `CHANGELOG.md` § Glossary (T3 blade) and in
`argus/backend/query.py` / `argus/check_grammars.py` constants — this file
mirrors the FRONTEND copy surface (`web/src/**`, 26 files). T5/T6 and the
e2e scripts reference THIS table (and it for backend strings); do not
paraphrase either when asserting copy.

Language law (copy.test.ts pinned): zero CJK in rendered strings; zero
fullwidth parentheses and no `" (...)"" explanatory suffixes — meaning rides
badge shape, panel position, tier chips, `title` attributes and the
single-line-truncate system, never helper prose.

Status words (aligned with T3 backend): Completed / Failed / Running /
Unknown / unrecognized / not observed. Duration units: s / min / h.

## Table

| Original Chinese (frontend on-screen strings) | English (shipped) | files |
|---|---|---|
| 此 run 以 skeleton 檔次蒐集：只推結構欄與指紋標記，message/result/goal 文字證據未擷取（檔次設定，非缺漏）；args 面指紋仍成立——每事件 metadata.tier 可查證。 | This run was collected at skeleton tier: only structural fields and fingerprint markers are derived — message/result/goal text evidence not captured — a tier setting, … | evidence.ts |
| text-xs text-ink-soft 獨立呈現 Test／Build／Lint／Review 四類檢查的證據閉環——來源載體、 exit code（若有）、時間與 raw evidence hop。 | text-xs text-ink-soft | views/VerificationPanel.tsx |
| 委派 worker：${workers.filter((w) => w !== rootId).map((w) => shortId(w)).join("、")}（點抽屜內節點列看完整 id） | Delegated workers: ${workers.filter((w) => w !== rootId).map((w) => shortId(w)).join(", ")} — full ids on the drawer node rows | views/SuperpowersWorkflow.tsx |
| rule hits + verifications evidence strength + artifacts/steps/relations presence（EC1–EC5，R12） | rule hits + verifications evidence strength + artifacts/steps/relations presence — EC1–EC5, R12 | outcomeModel.ts |
| 這個 store 的資料由 ... 產生：合成一個真實格式的 Hermes home，再經正門匯入管線（與任何歷史匯入同一條 ingest door）入庫——產品啟動從不自動 seed。每一筆事件的 provenance 都能展開到那個產生檔的原始列。 | This store was seeded by python -m argus.demo seed: a realistic Hermes home is synthesized, then imported through the front-door pipeline — the same ingest door as any… | views/StatsCards.tsx |
| 視窗 ${data.window.since.slice(0, 10)} → ${data.window.until.slice(0, 10)} | Window ${data.window.since.slice(0, 10)} → ${data.window.until.slice(0, 10)} | views/StatsCards.tsx |
| 事實流分頁檢視——kind／狀態為 canonical 原值；展開列＝該事件 payload（顯示層遮罩後）。右側為 raw_ref 來源指標。 | The factual stream, paged — kind / status are canonical verbatim values; an expanded row is that event's payload after display-layer masking. Right column: raw_ref sou… | views/RunDetail.tsx |
| 節點＝階段（依開始時間排序；無法解析時間者排尾並標「時間未提供」，不造假時間戳）；展開＝該 worker 的活動列。 | Time not provided | views/RunDetail.tsx |
| ${delegation}（完整 id：${inst.worker_id}）——到事實流檢視該 worker 的事件 | ${delegation} — full id: ${inst.worker_id} — open the factual stream for this worker | views/SuperpowersWorkflow.tsx |
| 無法連線到資料源（${e instanceof Error ? e.message : String(e)}） | Cannot reach datasource: ${e instanceof Error ? e.message : String(e)} | api.ts |
| 以下為截斷節錄（args 前 ${ARGS_EXCERPT_LEN} 字元，共 ${args.length}） | Truncated excerpt — first ${ARGS_EXCERPT_LEN} of ${args.length} args characters | views/RunDetail.tsx |
| stages[].status 經 deriveRunStatus 投影（run 層無 status 欄位） | stages[].status via deriveRunStatus — no status field at run level | outcomeModel.ts |
| 有驗證記錄 ${verTriplet!.n} runs｜缺 ${verTriplet!.missing_n} | ${verTriplet!.n} runs with records \| missing ${verTriplet!.missing_n} | views/StatsCards.tsx |
| 僅 Agent 自述（self_reported）——不升級為 verified；結果承載未觀察到 | Agent self-report only — never promoted to verified; the outcome carrier is not observed | views/VerificationPanel.tsx |
| 記錄全部為 Agent 自述（self_reported）——宣稱永不支撐 outcome 徽章 | All records are agent self-reports — a claim never supports an outcome badge | outcomeModel.ts |
| verifications[].status rollup（deriveOutcome 真值表） | verifications[].status rollup — deriveOutcome truth table | outcomeModel.ts |
| 以同 dataset-id 重跑可得（見 docs/collector-install.md）； | a pre-v0.0.7 import; rerun under the same dataset-id to recover file evidence, see | artifactsModel.ts |
| 於 ${occ.stage}（${span}）由 ${worker} 操作，${result} | At ${occ.stage} · ${span} · operated by ${worker} · ${result} | artifactsModel.ts |
| 未識別方法論 run：本版驗證線索僅對已識別方法論 run 產出（源資料照常陳列於事件流） | Unrecognized-methodology run: this version ships verification hints only for recognized methodology runs — the raw material rides the event stream. | stepsModel.ts |
| 多來源隔離：跨 instance＝真隔離；同 instance 以 dataset 區分。 | Multi-source isolation: across instances = true isolation; inside one instance, datasets separate. | datasourceView.ts |
| 順序：${note.from_phase}→${note.to_phase}（回收觀察） | Sequence: ${note.from_phase}→${note.to_phase} — sequence recovery | stepsModel.ts |
| （超過 ${MAX_EVIDENCE_PAGES} 頁上限，...more pages） | — beyond the ${MAX_EVIDENCE_PAGES}-page cap, more pages exist | views/InterpretationPanel.tsx |
| 此 run 有寫入工具的呼叫、未觀察到檔案事件——可能產生於 v0.0.7 前的匯入， | Write tool calls observed in this run; no file events observed — possibly produced by | artifactsModel.ts |
| 未觀察到任何驗證記錄——缺記錄不等於無驗證行為，亦不等於任何結果；原始事件請見事件流。 | No verification records observed — missing records neither mean no verification activity nor any outcome; raw events live in the event stream. | views/VerificationPanel.tsx |
| status: unobserved（observed-absence，非失敗宣稱） | status: unobserved — observed absence, not a failure claim | views/SuperpowersWorkflow.tsx |
| 此階段共 ${n} 次觀察（第 ${maxOrd} 次）——重複為觀察事實，不判成因 | This phase holds ${n} observations, up to #${maxOrd} — repeats are observed facts, cause not named | views/SuperpowersWorkflow.tsx |
| 由驗證記錄 ${litEdge.a_id} 的 confirmed 證據鏈驗證通過 | Passed via the confirmed evidence chain of verification record ${litEdge.a_id} | artifactsModel.ts |
| 連線逾時（>${Math.round(timeoutMs / 1000)} 秒） | Connection timed out after ${Math.round(timeoutMs / 1000)}s | registry.ts |
| 關聯記錄 ${failedLink.a_id} 結果為有證據失敗——驗證未通過 | Linked record ${failedLink.a_id} reads failed with evidence — verification did not pass | artifactsModel.ts |
| 改判歷史：由舊到新（第 1 版最舊，共 ${chain.length} 版） | Reinterpretation history: oldest to newest, ${chain.length} versions, version 1 is the oldest | views/InterpretationPanel.tsx |
| 宣告呼叫 ${occ.call_name}（tool_call 已觀察） | Declared call ${occ.call_name} — tool_call observed | artifactsModel.ts |
| artifact 事件＝檔案操作被觀察到（存在性由事件承載，非實時核對） | artifact event = the file operation was observed — presence rides the event, not a live re-check | artifactsModel.ts |
| 委派 worker ${shortId(occ.worker_id)} | Delegated worker ${shortId(occ.worker_id)} | artifactsModel.ts |
| 回收觀察 ${n.from_phase}→${n.to_phase} | Sequence recovery ${n.from_phase}→${n.to_phase} | views/SuperpowersWorkflow.tsx |
| 結果有通過證據，但關聯為推斷（inferred）——不作已驗證標記 | Pass evidence exists for the result, but the link is inferred — no verified mark | artifactsModel.ts |
| 結果：${artifactResultText(occ.ok)} | Result: ${artifactResultText(occ.ok)} | artifactsModel.ts |
| 關聯記錄僅 self_reported（宣稱）——不升級為已驗證 | Linked record is self_reported only — a claim — never promoted to verified | artifactsModel.ts |
| 無法歸屬的原因由下列已觀察到的證據列說明——數量不構成完成證據： |  | views/RunDetail.tsx |
| 階段未觀察到；由 ${worker} 操作，${result} | Stage not observed; operated by ${worker} · ${result} | artifactsModel.ts |
| ${Math.max(1, Math.round(s))} 秒 | ${Math.max(1, Math.round(s))}s | views/StatsCards.tsx |
| ${row.phase}/${st.step_id} 證據事件 | ${row.phase}/${st.step_id} evidence event | views/SuperpowersWorkflow.tsx |
| 未觀察到 run 結束事件，未觀察到方法論證據——暫無法判定 | No run-end event observed and no methodology evidence observed — not yet decidable | stepsModel.ts |
| 委派 worker ${shortId(workerId)} | Delegated worker ${shortId(workerId)} | stepsModel.ts |
| 舊記錄（NULL 欄位）——讀取面 derives live | legacy record with NULL column — the read path derives live | outcomeModel.ts |
| 來源載體（wire enum 原值）：${e.source} | source carrier — wire enum verbatim: ${e.source} | views/VerificationPanel.tsx |
| ${m.toFixed(m < 10 ? 1 : 0)} 分 | ${m.toFixed(m < 10 ? 1 : 0)}min | views/StatsCards.tsx |
| 觀察到某個 Skill 或事件，不代表已證明完整遵循該方法論 | Observing a skill or an event does not prove full adherence to the methodology | views/InterpretationPanel.tsx |
| 以下為截斷節錄（完整 payload 請由事件端點分頁取得） | Truncated excerpt — get the full payload via the events endpoint pages | views/InterpretationPanel.tsx, views/RunDetail.tsx |
| 選取左列任一 run（點擊或 Enter）以在此查看詳情。 |  | views/RunsList.tsx |
| 證據 ${step.evidence.length} 筆 | ${step.evidence.length} evidence events | stepsModel.ts |
| 已觀察到 run 結束；未觀察到已登記方法論之決定性證據 | Run end observed; no decisive evidence of a registered methodology observed | stepsModel.ts |
| recognition 欄（五態含 ambiguous） | recognition column — five states incl. ambiguous | outcomeModel.ts |
| 以下為 RunDetail 回傳之完整 args 欄位 | Full args field as returned by RunDetail | views/RunDetail.tsx |
| （methodology 未識別——時間軸僅陳列事實） | — methodology unrecognized; the timeline lists facts only | views/RunDetail.tsx |
| ${current.name}（${s.word}） | ${current.name} · ${s.word} | DatasourceSwitcher.tsx |
| 辨識規則命中（interpretation 證據列） | Recognition rule hits — interpretation evidence rows | outcomeModel.ts |
| recognition 欄 absent（舊伺服器） | recognition field absent — older server | outcomeModel.ts |
| 此檢查對本 run 不適用——理由見記錄 basis | This check does not apply to this run — see the record basis | views/VerificationPanel.tsx |
| 樣本 ${t.n}｜缺 ${t.missing_n} | sample ${t.n} \| missing ${t.missing_n} | views/StatsCards.tsx |
| stage.started 為 null 或無法解析 | stage.started is null or unparseable | views/RunDetail.tsx |
| 目前來源未提供此類資料——此 run 沒有階段記錄。 |  | views/RunDetail.tsx |
| methodology（例：superpowers） | methodology, e.g. superpowers | views/RunsList.tsx |
| ${(m / 60).toFixed(1)} 小時 | ${(m / 60).toFixed(1)}h | views/StatsCards.tsx |
| 觀察到 RED 與 GREEN；中間變更鏈未完整 | RED and GREEN observed; the intermediate change chain is incomplete | views/VerificationPanel.tsx |
| bootstrap：方法論啟動來源，非可判定階段 | bootstrap — the methodology launch source, not a decidable phase | views/SuperpowersWorkflow.tsx |
| 描述子定義：內部步驟，任何事件面都無法為其作證據 | descriptor: an internal step — no event surface can evidence it | views/SuperpowersWorkflow.tsx |
| 存在可追溯的失敗結果證據——失敗證據優先於一切 | Traceable failure evidence exists — failure evidence outranks everything | outcomeModel.ts |
| 來源未提供可衍生的驗證記錄——不作任何結果宣稱 | The source provided no derivable verification records — no outcome claim is made | outcomeModel.ts |
| 已掃描 ${scanned} runs，未窮盡 | Scanned ${scanned} runs — not exhaustive | artifactsModel.ts |
| 呼叫工具名稱未觀察到——本檔案事件未帶宣告承載 | Call tool name not observed — this file event carries no declaration | artifactsModel.ts |
| Not available（尚未成功測試連線） | Not available — connection never tested successfully | datasourceView.ts |
| self_reported：僅宣稱，無結果承載 | self_reported — claim only, no outcome carrier | views/VerificationPanel.tsx |
| 來源檔次：skeleton（文字證據未擷取） | source tier: skeleton — text evidence not captured | evidence.ts |
| 通過證據與未觀察到／部分完成並存——尚非充分 | Pass evidence coexists with not-observed / partial rows — not yet sufficient | outcomeModel.ts |
| Not available（API 未提供） | Not available — the API exposes no last-received field | datasourceView.ts |
| （此 instance 無 dataset） | No datasets in this instance | datasourceView.ts |
| 觀察到 RED→變更→GREEN 完整證據鏈 | Full RED→change→GREEN evidence chain observed | views/VerificationPanel.tsx |
| 尚無 run——資料源目前沒有任何執行紀錄。 |  | views/RunsList.tsx |
| ${dur!.count} runs 計入 | ${dur!.count} runs counted | views/StatsCards.tsx |
| 無任何可追溯的通過證據；缺證據不等同通過 | No traceable pass evidence at all; missing evidence is never a pass | outcomeModel.ts |
| 驗證記錄含 confirmed 證據承載 | Verification records carry confirmed evidence | outcomeModel.ts |
| （${evidenceTotal} 筆） | — ${evidenceTotal} items | views/SuperpowersWorkflow.tsx |
| 所有可判定檢查均有可追溯的成功結果證據 | Every decidable check carries traceable success-outcome evidence | outcomeModel.ts |
| 已掃描 ${scanned} runs | Scanned ${scanned} runs | artifactsModel.ts |
| （此版未帶 supersedes 欄） | This version carries no supersedes field | views/InterpretationPanel.tsx |
| 步驟證據＝事件級觀察（數量≠完成證據） | step evidence = event-level observation — count is never completion evidence | views/SuperpowersWorkflow.tsx |
| 展開 raw hop（逐條證據承載） | Expand raw hops — per-item evidence carriers | views/VerificationPanel.tsx |
| 驗證記錄（Verification） | Verification records | views/VerificationPanel.tsx |
| 產物（artifact）事件已觀察 | Artifact events observed | outcomeModel.ts |
| 若重跑後未變，事件級記錄照常可查。 | docs/collector-install.md; if unchanged after a rerun, event-level records stay queryable. | artifactsModel.ts |
| 複製 run ID ${text} | Copy run ID ${text} | views/shared.tsx |
| runtime（例：hermes） | runtime, e.g. hermes | views/RunsList.tsx |
| 第 ${ordinal} 次觀察 | Observation #${ordinal} | stepsModel.ts |
| 存在 confirmed 關係邊 | Confirmed relation edges exist | outcomeModel.ts |
| 未觀察到指向本檔案操作的驗證證據 | No verification evidence observed pointing at this file operation | artifactsModel.ts |
| unrecognized 未識別 |  | views/StatsCards.tsx |
| 未偵測到常見憑證格式——顯示原文 | No common credential pattern detected — showing raw text | views/InterpretationPanel.tsx, views/RunDetail.tsx |
| 按 Enter 或點擊進入詳情 | press Enter or click to open details | views/RunsList.tsx |
| 未觀察到 exit code | Exit code not observed | views/VerificationPanel.tsx |
| 內容經顯示層遮罩（憑證格式） | Content masked by the display layer — credential patterns | views/InterpretationPanel.tsx, views/RunDetail.tsx |
| methodology 篩選 | methodology filter | views/RunsList.tsx |
| ；關聯實例列於對應階段細節。 | ; related instances are listed in each phase's details. | views/SuperpowersWorkflow.tsx |
| 重複出現為觀察事實，不判成因 | repeated occurrences are observed facts, cause not named | views/SuperpowersWorkflow.tsx |
| ${e.name}（目前） | ${e.name} — current | DatasourceSwitcher.tsx |
| 未觀察到測試／版本控制活動 | No test or version-control activity observed | stepsModel.ts |
| 內部步驟，來源原理上不記錄 | internal step — the source does not record it by design | stepsModel.ts |
| 宣稱完成；未觀察到驗證證據 | Claimed complete; verification evidence not observed | outcomeModel.ts |
| 無任何規則命中——不下結論 | No rule hits — no conclusion drawn | outcomeModel.ts |
| 第 ${index1} 筆 | Occurrence #${index1} | artifactsModel.ts |
| 測試通過；未觀察到 RED | tests passed; RED not observed | views/VerificationPanel.tsx |
| 以下為完整 payload | Full payload below | views/InterpretationPanel.tsx, views/RunDetail.tsx |
| Worker 關聯未確認 | Worker linkage unconfirmed | stepsModel.ts |
| 關聯記錄未觀察到通過結果 | No passing outcome observed on the linked records | artifactsModel.ts |
| （鏈為推斷關聯，未確認） | — the link is inferred, not confirmed | views/VerificationPanel.tsx |
| ｜實例觀察 ${n} 次 | · ${n} instances observed | views/SuperpowersWorkflow.tsx |
| 非工作流 skills | Non-workflow skills | stepsModel.ts |
| 證據衝突，無法單一歸屬 | Conflicting evidence — no single attribution | stepsModel.ts |
| 目前來源未提供此類資料 | Not provided by the current source | views/RunDetail.tsx |
| 選取一列於右欄查看詳情 | select a row to see details in the right pane | views/RunsList.tsx |
| Run 詳情（選取列） | Run details for the selected row | views/RunsList.tsx |
| 由上方回收弧線標示—— | — marked by the recovery arcs above — | views/SuperpowersWorkflow.tsx |
| 契約存在、來源未提供 | Contract exists; source provided none | stepsModel.ts |
| 步驟層觀察到證據事件 | Evidence events observed at the step layer | outcomeModel.ts |
| Outcome 狀態 | Outcome Status | outcomeModel.ts |
| 當前顯示：未遮罩原文 | Now showing: unmasked raw text | views/InterpretationPanel.tsx |
| · 含顯示層憑證遮罩 | · display-layer credential masking applied | views/RunDetail.tsx |
| 事實流（執行時間軸） |  | views/RunDetail.tsx |
| runtime 篩選 | runtime filter | views/RunsList.tsx |
| (未命名 run) | Untitled run | runRow.ts |
| 失敗（有失敗證據） | Failed with evidence | outcomeModel.ts |
| 目前顯示遮罩後文字 | Now showing masked text | views/InterpretationPanel.tsx |
| status 篩選 | status filter | views/RunsList.tsx |
| 本機 Argus | Local Argus | registry.ts |
| 未觀察到驗證記錄 | No verification records observed | outcomeModel.ts |
| 主 worker | Root worker | artifactsModel.ts |
| 重工（順序回收） | Rework — sequence recovery | views/StatsCards.tsx |
| （可能已被清理） | — it may have been pruned | views/InterpretationPanel.tsx |
| 當前顯示：遮罩後 | Now showing: masked text | views/InterpretationPanel.tsx |
| 方法論分析與證據 | Methodology analysis and evidence | views/InterpretationPanel.tsx |
| 目前顯示原始文字 | Now showing raw text | views/InterpretationPanel.tsx |
| 收起完整內容 ▲ | Collapse full content ▲ | views/RunDetail.tsx |
| 展開完整內容 ▼ | Expand full content ▼ | views/RunDetail.tsx |
| （未命名階段） | Untitled stage | runModel.ts |
| 來源通常不記錄 | Usually not recorded by the source | stepsModel.ts |
| 顯示未遮罩原文 |  | views/InterpretationPanel.tsx |
| 載入下一頁 ▼ | Load next page ▼ | views/RunDetail.tsx |
| 方法論工作流程 | Methodology workflow | views/SuperpowersWorkflow.tsx |
| 收起導覽 ▲ | Collapse ▲ | App.tsx |
| 結果未觀察到 | Outcome not observed | stepsModel.ts |
| 來源狀態未知 | Source state unknown | stepsModel.ts |
| Run 狀態 | Run Status | outcomeModel.ts |
| 未觀察到結果 | Outcome not observed | views/VerificationPanel.tsx |
| 未觀察到證據 | No evidence observed | views/VerificationPanel.tsx |
| 工具未觀察到 | Tool not observed | views/VerificationPanel.tsx |
| 步驟平均耗時 | Avg step duration | views/StatsCards.tsx |
| 四元狀態徽章 | Four-badge overview status | views/OverviewBadges.tsx |
| 查看事件 ▼ | View events ▼ | views/InterpretationPanel.tsx |
| Run 總覽 | Run overview | views/RunDetail.tsx |
| 關閉階段細節 | Close phase details | views/SuperpowersWorkflow.tsx |
| 時間未提供 | Time not provided | stepsModel.ts, views/RunDetail.tsx |
| 狀態未確認 | Status unconfirmed | stepsModel.ts |
| 無事件承載 | No event carrier | stepsModel.ts |
| 成功有證據 | Success with evidence | outcomeModel.ts |
| 未充分驗證 | Not sufficiently verified | outcomeModel.ts |
| 來源未提供 | Not provided by source | outcomeModel.ts, views/RunDetail.tsx, views/VerificationPanel.tsx |
| 方法論辨識 | Methodology Recognition | outcomeModel.ts |
| 證據完整度 | Evidence Completeness | outcomeModel.ts |
| 檔案已觀察 | File observed | artifactsModel.ts |
| 結果已驗證 | Result verified | artifactsModel.ts |
| （同來源） | Same origin | datasourceView.ts |
| 有證據通過 | Passed with evidence | views/VerificationPanel.tsx |
| 有證據失敗 | Failed with evidence | views/VerificationPanel.tsx |
| 驗證記錄列 | Verification record rows | views/VerificationPanel.tsx |
| 方法論分布 | Methodology Distribution | views/StatsCards.tsx |
| 方法論分析 | Methodology analysis | views/InterpretationPanel.tsx |
| 執行時間軸 | Run timeline | views/RunDetail.tsx |
| 導覽 ☰ | Menu ☰ | App.tsx |
| 無資料源 | No datasource | DatasourceSwitcher.tsx |
| 請求失敗 | Request failed | api.ts |
| 未觀察到 | Not observed | artifactsModel.ts, stepsModel.ts, views/StatsCards.tsx, views/VerificationPanel.tsx |
| 回傳成功 | Returned success | stepsModel.ts |
| 回傳失敗 | Returned failure | stepsModel.ts |
| 部分驗證 | Partially verified | outcomeModel.ts |
| 部分通過 | Partially passed | views/VerificationPanel.tsx |
| 執行總數 | Total Runs | views/StatsCards.tsx |
| 平均時長 | Average Duration | views/StatsCards.tsx |
| 驗證證據 | Verification Evidence | views/StatsCards.tsx |
| 基礎指標 | Base Metrics | views/StatsCards.tsx |
| 工具呼叫 | Tool calls | views/StatsCards.tsx |
| 複製失敗 | Copy failed | views/shared.tsx |
| 收起 ▲ | Collapse ▲ | views/InterpretationPanel.tsx |
| 重試載入 |  | views/InterpretationPanel.tsx |
| 載入中… | Loading… | views/RunDetail.tsx |
| 辨識狀態 | Recognition status | views/RunDetail.tsx |
| 階段軌道 | Phase rail | views/SuperpowersWorkflow.tsx |
| 狀態圖例 | Status legend | views/SuperpowersWorkflow.tsx |
| 階段細節 | Phase details | views/SuperpowersWorkflow.tsx |
| 直播中 | Live | App.tsx |
| 連線中 | Connecting | App.tsx |
| 主導覽 | Main navigation | App.tsx |
| 未測試 | Not tested | DatasourceSwitcher.tsx, datasourceView.ts |
| 未關聯 | Unassociated | stepsModel.ts |
| 進行中 | Running | outcomeModel.ts, stepsModel.ts, views/StatsCards.tsx, views/SuperpowersWorkflow.tsx, views/shared.tsx |
| 未判定 | Not determined | outcomeModel.ts |
| 呼叫過 | Called | artifactsModel.ts |
| 不適用 | Not applicable | views/StatsCards.tsx, views/VerificationPanel.tsx |
| 已確認 | Confirmed | views/VerificationPanel.tsx |
| 可回溯 | Traceable | views/VerificationPanel.tsx |
| 統計卡 | Stats cards | views/StatsCards.tsx |
| 未識別 | unrecognized | views/shared.tsx |
| 已複製 | Copied | views/shared.tsx |
| 事件流 | Event stream | views/RunDetail.tsx |
| 資料源 | Datasource | views/RunsList.tsx |
| 載入中 | Loading | views/RunsList.tsx |
| 步驟列 | Step rows | views/SuperpowersWorkflow.tsx |
| 本機 | Local | App.tsx |
| 離線 | Offline | App.tsx, DatasourceSwitcher.tsx, datasourceView.ts |
| 上線 | Online | DatasourceSwitcher.tsx, datasourceView.ts |
| 完成 | Completed | outcomeModel.ts, stepsModel.ts, views/StatsCards.tsx, views/SuperpowersWorkflow.tsx, views/shared.tsx |
| 失敗 | Failed | artifactsModel.ts, outcomeModel.ts, stepsModel.ts, views/RunDetail.tsx, views/StatsCards.tsx, views/SuperpowersWorkflow.tsx, views/shared.tsx |
| 未知 | Unknown | outcomeModel.ts, views/StatsCards.tsx, views/shared.tsx |
| 成功 | Success | artifactsModel.ts, views/RunDetail.tsx |
| 推斷 | Inferred | views/VerificationPanel.tsx |
| 宣稱 | Claim | views/VerificationPanel.tsx |
| 通過 | Passed | views/StatsCards.tsx |
| 部分 | Partial | views/StatsCards.tsx |
| 成本 | Cost | views/StatsCards.tsx |
| 狀態 | Status | views/StatsCards.tsx |
| 重試 |  | views/shared.tsx |
| 複製 | Copy | views/shared.tsx |
| 更多 |  | views/RunsList.tsx |

_245 rendered-string pairs: 231 generated from the T4 blade edits
(`t4_translate.py`) + the 14 T5 additions below — recount command lives
in the Settlement note of `.superpowers/sdd-v008/final-review.md` (M-B2)._

## v0.0.8 T5 additions (analytics surfaces — EN-native, no zh source)

| EN copy (shipped) | where | law |
|---|---|---|
| Token & Cost | views/StatsCards.tsx | absent face = "Source provided no token or cost data." byte-equal to `query.py:TOKEN_COST_ABSENT_REASON` (vitest-pinned) |
| `${n} runs with usage \| missing ${m}` | views/StatsCards.tsx | tokens n/missing denominators |
| Tool performance — ${n} tools | views/StatsCards.tsx | by_tool table header |
| Unanswered | views/StatsCards.tsx | pending third state — never folded into Failed |
| Worker performance — ${n} streams | views/StatsCards.tsx | worker streams, main excluded |
| Trends — ${n} days / hours | views/TrendChart.tsx | granularity word VERBATIM from the API field |
| Filled dot — observed value, zero sits on the baseline | views/TrendChart.tsx | null-vs-zero bucket law made visible (hollow gap-ring retired by the V-T owner ruling — see below) |
| ${label} — no events observed in range | views/TrendChart.tsx | all-null series = stated absence, not a silent legend drop |
| No events yet — nothing to plot. | views/TrendChart.tsx | empty trends face |
| Failure facets / Exit codes — result-event counts / Stage kinds — stage_marker counts / Failed verification records | views/FailureFacets.tsx | counts and distributions only, zero cause vocabulary (4A) |
| Bottleneck — slowest by p50 / Slowest step: / Slowest tool: / Not available — no measurable … | views/FailureFacets.tsx | null == nothing measurable, never a fake slowest |
| Rework hotspots — sequence-recovery counts / Sequence recovery ${from}→${to} · ${n} observations | views/FailureFacets.tsx | a COUNT, cause never named |
| Evidence — ${n} items ▼ / ▲ | views/InterpretationPanel.tsx | design §5 progressive disclosure: collapsed by default, count in the header (T4 hierarchy conflict landing) |


## v0.0.8 V-cycle additions (absence/cohort faces — EN-native, no zh source)

Owner ruling §7.5a (trend-connect) and the V1/V4b absence law shipped new
ledger faces. These strings have no zh source; the table below is the
canonical copy (e2e and the approval package quote it verbatim, neither
side paraphrases).

| EN copy (shipped) | where | law |
|---|---|---|
| `${n} runs counted` · `invalid ${k}` | views/StatsCards.tsx (duration card hint, invalid pill) | §7.1 three ledgers apart: measured n, missing_n, and the optional server key `duration.invalid_n` (present iff > 0) — broken-endpoint runs say their count, never a silent vanish |
| `${n} runs in buckets \| unbucketed ${m}` · bare `unbucketed ${m}` | views/TrendChart.tsx (runsLedgerText) | identity `sum(runs_n) + unbucketed_runs == totals.runs`; a key the server never asserted adds NO segment (absence == not asserted) |
| `${n} failed in buckets \| unbucketed failed ${m}` · bare `unbucketed failed ${m}` | views/TrendChart.tsx (runsLedgerText) | symmetric failed-cohort identity (VT-N-2): `sum(failed_n) + unbucketed_failed_n == totals.by_status.failed` |
| `Dashed bridge — nothing observed in between, visual continuity only` | views/TrendChart.tsx legend | §7.5a: bridge = visual continuity, never a data claim; hover states `${from} → ${to} — ${label}: interpolated bridge, nothing observed between` |
| `Your search looks like a time. Rows display their clock, but the event clock is not a search field — the searchable text is kind, name, status, seq and raw_ref.` | views/RunDetail.tsx zone 6 (v2-clock-hint) | V2 fix round: clock-shaped zero-hit says why, never a silent empty table |
| `Event load failed: ${error}` + `Retry` | views/RunDetail.tsx zone 6 ErrorPanel | V4b state audit: a failed page walk is an error panel with a retry affordance, never a bare sentence |
| `Retry` / `Retry load` / `Retry scan` | views/shared.tsx ErrorPanel, views/InterpretationPanel.tsx, views/ArtifactLane.tsx | every fetch face keeps its retry (loading → stated-error → empty, never a spinner forever) |
