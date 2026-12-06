# `sdd_home` — synthetic SDD evidence corpus (v0.0.8.1 Task 3)

Synthetic canonical **event streams** (never real host data) built to
exercise EVERY row of `argus/evidence_grammar.py` — positive and
counterexample — through the **real `/ingest` front door**
(`origin=live`; each event is its own raw twin, `raw://live/<uuid>`).
No fixture shortcut: nothing here writes the store directly.

Source of truth: `streams.json` (5 runs). Rebuild + offline-verify:
`python3 build.py` (deterministic — byte-identical output).
Online proof: `.superpowers/sdd-v0081/e2e_v0081.py`.

## The families

| run_id | family | the evidence face it proves |
|---|---|---|
| `v0081-famA` | **full-mechanical** | all 5 scripts answer green; ledger lines on contract paths; a claim that agrees with the carriers |
| `v0081-famB` | **file-landed-only** | carriers WITHOUT promotion: costume commands, a red run, an unanswered call, both append channels, path-attrition, the `.*review.*` path row's positive face (`task-8-review.md` append), every documented negative |
| `v0081-famC` | **claim-only trap + conflict pair** | prose claims Task 3 done while the ledger is silent (status stays `not_observed`); Task 2 claim-vs-ledger disagreement rendered DUAL (ruling 4A); a claim inside a META-step window (the F4 dual-source face) |
| `v0081-famD` | honest empty — non-superpowers | zero marker bytes → the wire gate never opens → `sdd_evidence` ABSENT (the same bytes that carry in A/B declare nothing here) |
| `v0081-famE` | honest empty — recognized, silent | superpowers markers, ZERO observations → key ABSENT; UI answers "No SDD evidence recorded for this run" |

## Grammar-table coverage map

`argus/evidence_grammar.py` row → the event that exercises it.

### `SDD_CONTRACT_FILES` (path union)
| row | where |
|---|---|
| `progress.md` | famA `cat >> …/progress.md` heredoc; famB `printf >> ` + `tee -a`; famC conflict append |
| `task-\d+-(brief\|report)\.md` | famA `write_file task-1-brief.md`; famB `tee -a task-6-report.md` (PATH_TASK_N attrition) |
| `.*review.*` | famB `printf >> …/task-8-review.md` (POSITIVE face — the row's evidence line lands file-landed through the review path, F-T3-R1); famA heredoc `Final review:` lands on `progress.md`; the late-file `task-9-late-review.md` is the **off-channel** case (git lead, declares nothing) |
| `.*diff.*` | famA `write` → `task-1-diff-pkg.md`; famB `patch` → `task-6-diff-notes.md` |
| `.*test.*out.*` | famA `edit` → `task-1-test-output.txt` |
| unlisted path = not recognized | famB `echo >> /tmp/not-contract/progress.md`; famD `/tmp/notes/progress.md` |

### `LEDGER_LINES` (7 kinds + counterexamples)
| kind | positive | counterexample |
|---|---|---|
| `task-complete` | famA/famB lines `Task N: complete …` | famC `Task 4 is incomplete` (word-boundary law: no claim, no line) |
| `fix-round` | famA `Task 2: fix round 1/5`; famC `Task 2: fix round 1/5 (1 addressed, 1 open)` | (pin: `fix round one/5` — table test, not a stream) |
| `ruling` | famA heredoc `Ruling: 1A 2A 3A 4A`; famA diff pkg `Ruling:` | — |
| `parked` | famA `Task 1: complete (review clean, 1 parked).` | famB/famC prose `parked the car` (verb form declares nothing) |
| `final-review` | famA heredoc `Final review: self-review`; famB tee line | famD prose never reaches it (gate closed) |
| `minor-deferred` | famA `Task 3: minor (deferred)`; famB `Task 6: minor (deferred)`; famB `Task 8: minor (deferred)` (the review-path positive face) | — |
| `ledger-identity` | famA `write_file` + heredoc header `# SDD ledger — plan:` | — |

### `SDD_SCRIPTS` (5 names + the F-T1-R1 costume law)
| row | where |
|---|---|
| `task-done` | famA green (Task 2 → mechanical); famB **red** `meta status error` (never promotes); famB **costume**: `git commit -m '…task-done…'`, `grep -rn task-done`, `cat scripts/task-done.sh`, `make task-done` — ALL declare zero |
| `task-brief` | famA green `bash scripts/task-brief 1` |
| `task-start` | famA green `--task 1`; famB **unanswered** (no result event → `green: null`, never a default) |
| `review-package` | famA green `review-package 1` |
| `sdd-workspace` | famA green `bash scripts/sdd-workspace` (run-level record) |

### `WRITE_CHANNELS` (5 rows)
| tool | where |
|---|---|
| `write_file` (path/content) | famA brief |
| `patch` (path/new_string) | famB diff-notes |
| `write` (file_path/content) | famA diff pkg |
| `edit` (new_string) | famA test-output |
| `execute_code` — **documented negative** | famB: python `open(...).write` bytes declare NO write (v0.0.7 anti-guessing law) |
| unlisted tool (`terminal` w/ args, no command face) | famA — UNKNOWN rule, declares nothing |

### `APPEND_CHANNELS` (2 rows + negative)
| row | where |
|---|---|
| `redirect` (`cat >>`, `printf >>`) | famA heredoc; famB printf |
| `tee-append` (`tee -a`) | famB report |
| negative: no-channel lead | famB `python3 -c 'open(…,"a")'` (contract path in code bytes — declares nothing); famA `git log > …` (`>` single redirect is not an append channel) |

### `CLAIMS` (message-plane completion forms)
positive: famC `Task 3 done —` / `Task 2: complete.` / famC `Task 5 done` (meta-window leg).
negative: bare `parked the car`, `incomplete`, and famA prose that names
tasks without a completion form — none of them create a claim row.

## Honesty notes
- All timestamps/content are synthetic; the ledger paths under
  `.superpowers/sdd/v0081-e2e/` exist only inside event payloads — this
  corpus never touches a filesystem (design §3 non-goal 1).
- famD carries real carrier-shaped bytes ON PURPOSE: it proves the
  methodology gate, not the grammar, is what keeps non-superpowers runs
  out of the evidence face.
