# IMPORT.md — 匯入之門（argus-profile-forge）

Profile-Spec §5.3／§9-K3：匯入是**離線工具**，與 `python -m
argus.backend.importer` 同族。**不開 HTTP 端點**——端點名要進
PINNED_OPS 凍結表，成本無必要（§5.3 裁決）。

## 怎麼跑

```sh
# 倉庫內（K3 CLI，argus/backend/profile_files.py）：
.venv/bin/python -m argus.backend.profile_files <profile.toml>

# 或（已 alias 環境）：
argus import-profile <profile.toml>
```

- **落點**：`$ARGUS_DATA/profiles/<id>.toml`（id 取自該檔 `meta.id`；
  目錄缺＝空集，§5 先例同語法——CLI 會建目錄）。
- **存檔語法**：存入的 bytes＝來源檔逐字節（無 re-serialization 漂移，
  重匯入 reproduces 同一 profile）。
- **門＝既有 validate()**：load→parse→map→`argus.profiles.validate`
  （唯一源 `FIELD_DOMAINS`）→store。驗證拒絕時**不存檔**，錯誤 reasons
  走 stderr（§13.3：越界在載入期拒，錯誤回顯合法值集）。

## 位置法（ADR-0006 Alternative rejected 條款）

Profile 檔必須住**觀察者側**（Argus 資料目錄），**永不隨事件/會話攜帶**
——本 skill 天然滿足：鑄造端（client agent）寫檔→匯入觀察者端，事件流
與會話承載不帶 profile 本體。

## 兩態（Roy 12/12 裁決）

Profile 生命週期只有兩態：**parseable+presentable，或不成立**。沒有第三
「enters recognition」態、沒有 stability/candidate/promotion 門繞著
`MetaBlock.stability` 建辨識邏輯（K3 同樣裁決：recorded, not wired）。
匯入≠辨識：development 檔載入不進辨識（候選態門，§9-K3）。

## 驗證迴圈

1. 填 `profile-template.toml`（必答四件事見 SKILL.md）；
2. `argus import-profile <file>` → exit 0＝過門；
3. 紅→照 stderr 修（錯誤訊息回顯合法值集——值域同源 FIELD_DOMAINS，
   與 schema/prompt 三者的字串相同源，等值釘腿 (b)(c) 釘住）。