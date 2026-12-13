# Argus v0.0.10.1 Delivery Report (patch-insert closing blade — 2026-12-07)

Owner 12/07 ruling: the blade group after v0.0.10 approval (M6–M9 +
P-093/P-094 + ROADMAP v0.0.11 section opening) is closed out as
**patch-insert** = `v0.0.10.1`; precedent = v0.0.8.1 (`24608ab` + `4deaee4`).
This blade commits directly on the `v0.0.10` branch (no feature branch = no
merge, P-094 discipline not triggered), tag `v0.0.10.1` lands on this
blade's tip.

## 1. Version and commit information

- Branch `v0.0.10`, tip (before this blade) `cadfbbd`; lineage = `v0.0.9`
  (`aca2438`, personally approved by Roy on 12/07) → v0.0.10 blade group →
  `v0.0.10` tag (Roy approved) → post-approval M6–M9 + P-093/P-094.
- release trio: `query.RELEASE_VERSION` / `app.py FastAPI version` /
  `test_backend_api` pin = **0.0.10.1**; APP_BASE re-pin
  `e70d78ea…`→`91c8ba48d3a245be6580be7a75f46bfc4ba03c93b8eb445706d7b3082d8da8b9`
  (app.py's only diff = version line + comment).
- `CONTRACT_VERSION` stays at **0.0.3** (RE-PIN exempt: wire plane zero
  movement); `PRODUCED_BY` deliberately stays at **@0.0.7.1** (the "stamp
  follows scan logic" law — interpretation/storage/normalizers/events/
  openapi/collector per-file `git diff` against `aca2438` = **0 lines**,
  full text in the query.py provenance block).

## 2. Blades collected in this version (attribution table)

| Blade | commit | Content | Plane |
|---|---|---|---|
| M6 | `bab9956` | Methodology ladder retirement + in-region ordering refresh | web-only |
| M7 | `8676cc8` | evidence-gated debt knife (DEBT ledger **5 landed + 8 REJECTED**: gate live-derived / skill_steps bridge retreat / Literal→str zero wire touch / TEST_OBSERVED relocation byte-ident / runRow roster) | backend + tests |
| M8 | `418158f`→`002ffb3` (F-M8-1 repair `64762d2`) | global runner table **7→19 rows** (rspec/phpunit/dotnet/maven/gradle/gtest/ctest/prove/mix/unittest/nose2/mocha, 12/12 official cite) + failure-guard word-first colon vocabulary | backend + wire golden unchanged |
| M9 | `086c49a`+`0221206` | Relations fold (aria-expanded in-room disclosure + edge-count summary + empty-state default collapsed) + report's six v009-u1 era planes `u1r_*` re-shot (original images kept truthfully) | web + docs |
| P-093 | `d19135b` | conflict dual-row fixture gap fill (dual task-kind parent conflict, model + view two planes; negative control = h2-M2 mutation dies exactly on these 2 pins) | web tests |
| P-094 | `41bc05d` | merge-trailer discipline into law + `scripts/settle_merge.sh` (inventory of 30 merges missing trailer pinned on the tag lineage = zero rewrite, forward-only) | scripts + tests |
| section opening | `cadfbbd` | ROADMAP v0.0.11 = Q6 redefined (Hermes Kanban methodology, not started) | docs |

## 3. Zero-drift headline

**Zero wire drift against v0.0.10**: golden standard digest
`1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2`
has stayed **unchanged on every recheck after every blade** since M2 (the
whole M6–M9 + P-093/P-094 run; `docs/evidence/v010-m8/GOLDEN.sha256`).
This blade also **actually ran golden_wire as evidence** against the final
tip (`docs/evidence/v010-101/golden-reverify.txt`): of 44 legs, **43 legs
are byte-equal**; the only differing leg = the `instance` (InstanceInfo)
version field **0.0.10→0.0.10.1** = the trio label leg itself (precedent
v0.0.8.1 isomorphic); rebuilding the aggregate by swapping the leg =
`1bfc11af`, exact match — the strongest form of zero wire drift:
data/derivation planes fully equal, only the label moved. openapi sentinel
`bfea40b9…` sealed; contracts zero diff.

## 4. Gates (measured on this blade)

- pytest full board: **1212 passed + 1 skipped** (re-run after the trio,
  zero loss).
- vitest: **1003 passed** (40 files); tsc 0 errors; vite build green
  **422.09 kB** (= same size as after the M9 re-pin).
- e2e trio ×2 (this blade re-ran against the final tip, DoD = green twice):
  e2e_v0081 30 legs / e2e_v5 23 legs / e2e_v008_r5 44 legs — logs
  `.superpowers/sdd-v010/v0101-e2e-*-run{1,2}.txt`.
- golden_wire actually run ×1 against the final tip: 43/44 legs byte-equal,
  only differing leg = the `instance` version label field (leg-swap rebuild
  = 1bfc11af match) — `docs/evidence/v010-101/golden-reverify.txt`.
- opencc: new-line blacklist scan (`task-6-scan_simplified.py` 43-char
  roster) = **SIMP-LIKE HITS: none** (the simplified-looking glyphs inside
  the approval and blade-group terms are pre-existing lineage characters,
  not introduced by this change; per-char s2t evidence reaches the same
  verdict).
- docker CHECKLIST instruction-table legs runnable in the sandbox: **#3**
  (build directory leg = `npm run build` produces dist), **#5**
  (`npm run build` = `tsc --noEmit && vite build`, green on this blade),
  **#6** (baseline Python 3.13.18 = within the claimed range), **#7**
  (`useradd --system --create-home` actually run = uid 999<1000 as stated,
  immediately cleaned up with `userdel`), **#8** (clean venv
  `pip install --no-cache-dir .`→import green +
  `RELEASE_VERSION 0.0.10.1`).
  **NOT RUN (truthful table)**: #1/#2/#9–#16 need a daemon (`docker build` /
  compose / multi-stage COPY / EXPOSE / CMD legs) = Roy host items; the
  `npm ci` re-resolution leg (network plane) and hadolint unchanged (tool
  not on the board).

## 5. Open items

- docker host plane **sealed**: v0.0.10 checklist (0/6) + v0.0.9 (0/6) +
  v0.0.8.1 (0/5) + v0.0.8 (0/8) and earlier open items remain booked
  truthfully; this blade adds the v0.0.10.1 checklist (0/4) in
  `docker/CHECKLIST.md`.
- combined report re-pin (one more pin round after u1r) = next blade;
  v0.0.11 not started.

## 6. Changed files (this blade)

`argus/backend/query.py` + `argus/backend/app.py` +
`tests/test_backend_api.py` + `tests/test_extensibility_fake_runtime.py`
(trio + pins), `CHANGELOG.md` + `docker/CHECKLIST.md` (this section +
checklist), `docs/evidence/argus-v0101-release-notes.md` (this file),
`docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md` (closing
section).
Backend behavior diff = zero (label lines only); collector/web/contracts/
docs remaining files = zero movement.