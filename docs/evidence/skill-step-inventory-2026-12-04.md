source: skill_view superpowers:* plugin files, extracted 2026-12-04 by controller-dispatched extractor

# Argus v0.0.8 T3 — Verbatim Step-Name Inventory

Adapter table: `argus/adapters/superpowers.py` SKILL_STEPS (frozen 12/03 file-check).
Flags: MATCH = verbatim English ≡ zh gloss substance · REWORDED = substance differs · ADDED = step only in plugin file · DROPPED = step only in adapter table.
Verbatim strings are copied from the current SKILL.md; hard line-wraps rejoined with a single space (no other normalization).

## brainstorming (ordered list under "Before you start implementing, you must, in order:")

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| brainstorming:1 | Lay out the approaches in a message of their own, and have your human partner pick one (see Lay out the approaches). | List the feasible approaches, partner picks one | MATCH |
| brainstorming:2 | Write the design doc, short or full (see Size the Work). | Write the design doc (short version or full version) | MATCH |
| brainstorming:3 | Get their approval of that doc. | Get the partner's approval of that doc | MATCH |
| brainstorming:4 | Invoke the superpowers:writing-plans skill. | invoke superpowers:writing-plans | MATCH |

## using-git-worktrees (`## Step 0..3` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| using-git-worktrees:1 | Step 0: Detect Existing Isolation | Step 0: detect existing isolated workspace | MATCH |
| using-git-worktrees:2 | Step 1: Create Isolated Workspace | Step 1: create isolated workspace (native tool preferred, git fallback) | MATCH |
| using-git-worktrees:3 | Step 2: Project Setup | Step 2: project dependency installation | MATCH |
| using-git-worktrees:4 | Step 3: Verify Clean Baseline | Step 3: verify clean baseline (run tests) | MATCH |

> using-git-worktrees:3 note: heading is "Project Setup"; body is auto-detect and run dependency setup only (npm install / cargo build / pip install / poetry install / go mod download). the gloss "project dependency installation" encodes the body faithfully — MATCH, but the descriptor's English title should be the literal heading "Step 2: Project Setup".

## executing-plans (`## The Task Loop` → `### 1..4` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| executing-plans:1 | 1. Take the task | Take the task (brief + BASE) | MATCH |
| executing-plans:2 | 2. Work the steps | Execute the plan steps in order (TDD, read every output) | MATCH |
| executing-plans:3 | 3. The completion contract | Check the completion contract (every Expected has actually-run evidence) | MATCH |
| executing-plans:4 | 4. Complete the task | task-done: run tests and record into ledger | MATCH |

## subagent-driven-development (`## The Task Loop` → `### 1..5` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| subagent-driven-development:1 | 1. Dispatch the implementer | Dispatch implementer subagent (brief is the single source of requirements) | MATCH |
| subagent-driven-development:2 | 2. Handle the report | Handle the implementer's report (four-state routing) | MATCH |
| subagent-driven-development:3 | 3. Review the task | Generate the review package and dispatch the task reviewer | MATCH |
| subagent-driven-development:4 | 4. The fix loop | fix loop (when comments are unresolved, round-by-round scoped re-review) | MATCH |
| subagent-driven-development:5 | 5. Complete the task | ledger completion line and close out the todo | MATCH |

> sdd notes: gloss:1's parenthetical "brief is the single source of requirements" encodes the body ("the brief stays the single source of requirements"); gloss:2's "four-state routing" encodes the body's four statuses (DONE / DONE_WITH_CONCERNS / NEEDS_CONTEXT / BLOCKED); gloss:3 encodes the body's actions (generate review package → dispatch task reviewer); gloss:4/5 likewise. All five steps present on both sides, 5 plugin headings ↔ 5 adapter rows.

## dispatching-parallel-agents (`## The Pattern` → `### 1..4` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| dispatching-parallel-agents:1 | 1. Identify Independent Domains | Identify independent fault domains | MATCH |
| dispatching-parallel-agents:2 | 2. Create Focused Agent Tasks | Create focused, self-contained subtask descriptions | MATCH |
| dispatching-parallel-agents:3 | 3. Dispatch in Parallel | Dispatch all subagents in parallel within the same response | MATCH |
| dispatching-parallel-agents:4 | 4. Review and Integrate | Review each report, check conflicts, run the full test suite to integrate | MATCH |

## systematic-debugging (`## The Four Phases` → `### Phase 1..4` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| systematic-debugging:1 | Phase 1: Root Cause Investigation | Phase 1: root-cause investigation (read errors, reproduce, check recent changes, gather evidence) | MATCH |
| systematic-debugging:2 | Phase 2: Pattern Analysis | Phase 2: pattern analysis (find working examples, compare differences) | MATCH |
| systematic-debugging:3 | Phase 3: Hypothesis and Testing | Phase 3: form a single hypothesis and verify minimally | MATCH |
| systematic-debugging:4 | Phase 4: Implementation | Phase 4: implement the root-cause fix (failing test first, then a single fix) | MATCH |

> systematic-debugging notes: glosses' parentheses encode the phases' numbered sub-steps (P1: Read Error Messages Carefully / Reproduce Consistently / Check Recent Changes / Gather Evidence; P3: Form Single Hypothesis / Test Minimally; P4: Create Failing Test Case / Implement Single Fix) — same substance. Phase 4's sub-steps 4-5 ("If Fix Doesn't Work", "If 3+ Fixes Failed: Question Architecture") are in-file detail below the enumeration granularity (Phase headings), not a dropped step.

## verification-before-completion (`## The Gate Function` → numbered list 1..5)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| verification-before-completion:1 | 1. IDENTIFY: What command proves this claim? | IDENTIFY: which command proves this claim | MATCH |
| verification-before-completion:2 | 2. RUN: Execute the FULL command (fresh, complete) | RUN: fully re-run the verification command | MATCH |
| verification-before-completion:3 | 3. READ: Full output, check exit code, count failures | READ: full output, exit code, failure count | MATCH |
| verification-before-completion:4 | 4. VERIFY: Does output confirm the claim? | VERIFY: does the output support the claim | MATCH |
| verification-before-completion:5 | 5. ONLY THEN: Make the claim | CLAIM: only then make the claim, with evidence | MATCH |

> verification-before-completion:5 note: the literal label in the file is "ONLY THEN: Make the claim"; the gloss renders the action as CLAIM and folds in the sub-line "State claim WITH evidence". Same substance, no drift. Descriptor conversion should carry the verbatim label "ONLY THEN: Make the claim".

## requesting-code-review (`## How to Request` → bold-numbered items 1..3)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| requesting-code-review:1 | 1. Get git SHAs: | Get the BASE/HEAD git SHA | MATCH |
| requesting-code-review:2 | 2. Dispatch code reviewer subagent: | Dispatch reviewer subagent using the code-reviewer template | MATCH |
| requesting-code-review:3 | 3. Act on feedback: | Act on feedback (Critical immediately, Important fixed first) | MATCH |

> requesting-code-review notes: gloss:2's "code-reviewer template" encodes the body ("filling the template at code-reviewer.md"); gloss:3's parentheses encode the body's bullets (Fix Critical issues immediately / Fix Important issues before proceeding). Steps appear as bold inline headings "**1. ...**", not markdown headings — copied literally including the trailing colon.

## receiving-code-review (`## The Response Pattern` → code-block numbered list 1..6)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| receiving-code-review:1 | READ: Complete feedback without reacting | READ: read the complete feedback, do not respond yet | MATCH |
| receiving-code-review:2 | UNDERSTAND: Restate requirement in own words (or ask) | UNDERSTAND: restate the requirement in own words | MATCH |
| receiving-code-review:3 | VERIFY: Check against codebase reality | VERIFY: verify against codebase reality | MATCH |
| receiving-code-review:4 | EVALUATE: Technically sound for THIS codebase? | EVALUATE: is it technically sound for this codebase | MATCH |
| receiving-code-review:5 | RESPOND: Technical acknowledgment or reasoned pushback | RESPOND: technical acknowledgment or reasoned pushback | MATCH |
| receiving-code-review:6 | IMPLEMENT: One item at a time, test each | IMPLEMENT: implement item by item, test item by item | MATCH |

> receiving-code-review note: all six labels are ALL-CAPS verbs in the file; the glosses keep them verbatim. gloss:2 drops the "(or ask)" alternative — in-file detail, not a substantive difference. The adapter's `observable: false` rows (steps 1, 2, 4) line up with purely-internal reading/thinking steps.

## finishing-a-development-branch (`## Step 1..6` headings)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| finishing-a-development-branch:1 | Step 1: Verify Tests | Step 1: verify the full test suite passes | MATCH |
| finishing-a-development-branch:2 | Step 2: Detect Environment | Step 2: detect environment (GIT_DIR/GIT_COMMON/worktree) | MATCH |
| finishing-a-development-branch:3 | Step 3: Determine Base Branch | Step 3: determine the base branch | MATCH |
| finishing-a-development-branch:4 | Step 4: Present Options | Step 4: present the integration options menu and wait for the partner's decision | MATCH |
| finishing-a-development-branch:5 | Step 5: Execute Choice | Step 5: execute the choice (merge/PR/keep) | MATCH |
| finishing-a-development-branch:6 | Step 6: Cleanup Workspace | Step 6: clean up the worktree | MATCH |

> finishing notes: file order is Step 1 → Step 6 (no Step 0; the Overview line "Verify tests → Detect environment → Present options → Execute choice → Clean up" collapses Steps 1-6 into 5 phrases but the headings are the numbered source). gloss:6's "worktree" narrows the heading "Cleanup Workspace" to the step's actual mechanism (git worktree remove / host-owned in place) — same substance. The "If your human partner asks to discard the work" path sits inside Step 5, not a 7th step.

## diagnosing-superpowers (`## Workflow` → numbered list 1..7, bold labels)

| step_id | verbatim English | zh gloss | flag |
|---|---|---|---|
| diagnosing-superpowers:1 | Problem intake. | Problem intake: ask until a problem statement can be written | MATCH |
| diagnosing-superpowers:2 | Locate. | Locate: resolve the session file absolute path and create the case file | MATCH |
| diagnosing-superpowers:3 | Triage. | Triage: dispatch analysts in parallel; discard those without path:line citations | MATCH |
| diagnosing-superpowers:4 | Report. | Report: fill the report template in order and present it | MATCH |
| diagnosing-superpowers:5 | GitHub issues — when report §7 says possible or likely, or your partner asks. | GitHub issues (condition: report §7 reference or partner request) | MATCH |
| diagnosing-superpowers:6 | Export — only when your partner asks for a bundle; never build one unprompted. | Export bundle (condition: only when the partner explicitly asks) | MATCH |
| diagnosing-superpowers:7 | Similar sessions — when asked. | Similar sessions (condition: when asked) | MATCH |

> diagnosing notes: the file states "Create a todo per step. Steps 5–7 run only on their stated condition." — corroborating the adapter comment (steps 5-7 are conditional steps) and each conditional gloss. Steps 1-4 labels are bold ("1. **Problem intake.**"); 5-7 carry their condition inline in the same sentence, copied here. gloss:6's "Export bundle" vs the file's bold label "Export" — bundle is the step's object, same substance.

## Stage-direct skills (4) — structure verification, no step lists

Per the adapter's STAGE_DIRECT_SKILLS comment; verified against the current files:

| skill | adapter claim | current file structure | verdict |
|---|---|---|---|
| using-superpowers | rule prose + tables, no numbered steps | `<SUBAGENT-STOP>` / `<EXTREMELY-IMPORTANT>` blocks, `## The Rule`, `## Skill Priority`, `## Red Flags` (table), `## Platform Adaptation`, `## User Instructions` — zero numbered lists | CONFIRMED stage-direct |
| writing-plans | section grammar + plan TEMPLATE steps | `## Overview / Scope Check / File Structure / Task Right-Sizing / Step Granularity / Plan Document Header / Task Structure / What a Step Contains / Self-Review / Execution Handoff`. The `Step 1..5` items are checkbox lines **inside the plan template code block** (`- [ ] **Step 1: Write the failing test**` …); Self-Review's bold 1-5 is a self-run checklist ("not a subagent dispatch"), not a workflow list | CONFIRMED stage-direct |
| test-driven-development | named RED/GREEN/REFACTOR cycle, not numbered | `## Red-Green-Refactor`: graphviz cycle digraph + `### RED - Write Failing Test / ### Verify RED - Watch It Fail / ### GREEN - Minimal Code / ### Verify GREEN - Watch It Pass / ### REFACTOR - Clean Up / ### Repeat` — named cycle nodes (back-edges in digraph), no numbering | CONFIRMED stage-direct |
| writing-skills | checklist (checkboxes), not numbered steps | `## Skill Creation Checklist (TDD Adapted)`: checkbox items grouped under RED/GREEN/REFACTOR/Quality/Deployment phase labels; `### Micro-Test Wording...` 1-5 is a testing sub-procedure; `## Discovery Workflow` 1-5 describes how *future agents* find skills, not an execution workflow | CONFIRMED stage-direct |

# Summary

- Total mapped steps (11 numbered/ordered skills): **52** (4+4+4+5+4+4+3+6+6+5+7), adapter rows 52/52, plugin step entries 52/52.
- Flags: **MATCH 52 · REWORDED 0 · ADDED 0 · DROPPED 0.**
- Drift statement: compared against the glosses (which encode the 12/03 file-check reading), the plugin SKILL.md files show **no substantive drift since 12/03** — every step name present on one side is present on the other, and no gloss contradicts the current file text. The only conversion-time care items are label-phrasing details already noted inline: worktrees:3's literal heading is "Project Setup" (gloss names its dependency-install body), v-b-c:5's literal label is "ONLY THEN: Make the claim" (gloss says CLAIM), diagnosing:6's literal label is "Export" (gloss says "Export bundle"), and executing-plans:4's gloss leads with the `task-done` script while the heading is "4. Complete the task".