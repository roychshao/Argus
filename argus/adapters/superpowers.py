"""Superpowers adapter: neutral Run -> superpowers-shaped Run (pure, Task 4).

Detection (plan Task 4): ``methodology="superpowers"`` iff a transcript turn
shows a skill load of a ``superpowers:`` sibling — marker text
``skill_view("superpowers:`` or ``superpowers:<name>`` appearing in tool
args/results.  Since v0.0.1.1 every ``ToolCall`` also carries ``args`` (the
JSON-arguments excerpt, where the verified real format keeps the
``skill_view`` marker), so markers inside call arguments are detectable too.
The marker surfaces in the trace model in these places, all scanned here:

  * ``ToolCall.name`` — the tool name (``skill_view`` alone is NOT a
    marker — no colon, no match);
  * ``ToolCall.args`` — the arguments excerpt, where the verified real
    format keeps the marker (``{"name": "superpowers:<x>"}``);
  * a child's goal (first user message) — delegate prompts reference the skill,
    e.g. ``... use superpowers:requesting-code-review``;
  * a delegate result summary string.

Rewrites: ``kind="other"`` DELEGATE stages (``Stage.name == ""`` as set by
sources; the main-agent stage ``name="main"`` is never touched) become
``kind="review"`` when the child goal/first-user-message contains ``review`` /
``VERDICT`` (word-start match, so "preview" doesn't count), else
``kind="plan_task"``.  ``Stage.name`` = goal's first 60 chars.  A non-matching
run passes through as the SAME object, untouched.

This is the layer hephaestus later joins as a sibling adapter (see
argus/adapters/__init__.py).  No I/O lives in this module.
"""

import dataclasses
import re

# Interface constant (v0.0.2 Task 4, argus.interfaces.MethodologyAdapter);
# the classify/detect logic below is untouched by the seam declaration.
methodology_id = "superpowers"

# `superpowers:<name>` — also covers the `skill_view("superpowers:` form,
# which contains the same substring.  VERIFIED@hermes main git.14c58b5
# (2026-11-30 probe): the marker rides in skill_view/delegate arguments.
# This regex is the adapter's single source of truth — tests pin it and
# guard against duplicate marker literals elsewhere in the codebase.
_MARKER_RE = re.compile(r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*")

# Review discriminators on the child goal.  Word-start so plan-task goals like
# "add a preview widget" are not mislabeled; VERDICT is superpowers' review
# contract keyword.
_REVIEW_RE = re.compile(r"\breview|\bverdict", re.IGNORECASE)

_NAME_LIMIT = 60  # plan: Stage.name = goal's first 60 chars


def _run_strings(run):
    """Every free-text slot of one Run where a marker could survive sources."""
    if run.title:
        yield run.title
    for stage in run.stages:
        worker = stage.worker
        if worker is None:
            continue
        for text in (worker.goal, worker.summary, worker.model):
            if text:
                yield text
        for call in worker.tools:
            if call.name:
                yield call.name
            # v0.0.1.1: with the real format the marker text lives in the
            # call's JSON arguments (skill_view {"name": "superpowers:..."})
            # — ToolCall.args makes it visible without I/O in this layer.
            if getattr(call, "args", None):
                yield call.args


def detect_superpowers(run, children=None):
    """True iff any transcript turn in this run graph shows a superpowers skill load."""
    if any(_MARKER_RE.search(s) for s in _run_strings(run)):
        return True
    for child in (children or {}).values():
        if detect_superpowers(child, None):  # children carry no grandchildren here
            return True
    return False


def _goal_text(stage, child):
    """Child goal / first user message, best-effort; None when unlinked."""
    if stage.worker and stage.worker.goal:
        return stage.worker.goal
    if child is not None and child.title:
        return child.title
    return None


def _reclassify_delegate(stage, children):
    child = None
    if stage.worker and stage.worker.session_id:
        child = children.get(stage.worker.session_id)
    goal = _goal_text(stage, child)
    kind = "review" if goal and _REVIEW_RE.search(goal) else "plan_task"
    return dataclasses.replace(stage, kind=kind, name=goal[:_NAME_LIMIT] if goal else "")


def classify(run, children=None):
    """Return ``run`` labeled/rewritten per superpowers semantics, or the
    identical object when the run doesn't match.  Pure: mutates nothing."""
    children = children or {}
    if not detect_superpowers(run, children):
        return run
    stages = [
        _reclassify_delegate(stage, children)
        if stage.kind == "other" and stage.name == ""
        else stage
        for stage in run.stages
    ]
    return dataclasses.replace(run, methodology="superpowers", stages=stages)


# ------------------------------------------------- workflow descriptor (v0.0.6)
# THE product-content inventory (design §5.1): skill -> phase for the 15
# superpowers skills as they exist today.  Single source of truth in the same
# discipline as _MARKER_RE — tests/test_superpowers_adapter.py pins the full
# table, and no other module may hold a copy (argus/steps.py stays
# methodology-neutral per ADR-0003; it consumes this dict as plain data).
#
# Enumeration order transports the rail grammar: bootstrap rides the fixed
# FIRST row (its marker is harness-injected and usually never lands in a
# tool-call event — §5.2 註), the six workflow phases follow in PHASE_ORDER,
# and meta is the single group that is NOT a workflow phase (§5.1 表).
WORKFLOW = {
    "using-superpowers": "bootstrap",
    "brainstorming": "design",
    "writing-plans": "plan",
    "using-git-worktrees": "setup",
    "executing-plans": "implement",
    "subagent-driven-development": "implement",
    "dispatching-parallel-agents": "implement",
    "test-driven-development": "implement",
    "systematic-debugging": "implement",
    "requesting-code-review": "review",
    "receiving-code-review": "review",
    "finishing-a-development-branch": "finish",
    "verification-before-completion": "finish",
    "writing-skills": "meta",
    "diagnosing-superpowers": "meta",
}

#: The workflow phases proper (design §5.1 minus bootstrap/meta): fixed
#: sequence for the phase rail.  ``bootstrap`` rides its own fixed first row
#: and ``meta`` is surfaced separately — neither is a workflow phase, so
#: neither participates in the rework (order_notes) comparison.
PHASE_ORDER = ("design", "plan", "setup", "implement", "review", "finish")


# ------------------------------------------------- evidence-tier RULES (v0.0.7.1 T1)
#
# Owner brief §2: detection is EVIDENCE CLASSIFICATION, not semantic
# guessing. This table is the registered rule inventory — DATA, never
# control flow: nothing in argus/ (outside this adapter file) reads it;
# the live pipeline's detection inputs remain exactly the two channels it
# describes (the registry's fingerprint aggregate + the declared tables).
# tests/test_v0071_detection.py pins the shape, the tier set, and the
# inertness claim (source scan).
#
# `counterexample_fixture` names the test in tests/test_v0071_detection.py
# that proves the rule does NOT fire on the near-negative input.
#
# Confidence law (R12): every hit reports as high|medium|low + the rule-ID
# list — never a percentage or a probability string. Tier→confidence is
# the fixed mapping below.
CONFIDENCE_BY_TIER = {"strong": "high", "medium": "medium", "weak": "low"}

RULES = [
    {"id": "SP-STRONG-01", "tier": "strong", "confidence": "high",
     "pattern": r"superpowers:[A-Za-z0-9][A-Za-z0-9._-]*",
     "basis": "skill marker in an event's RAW full text — the registered "
              "fingerprint channel (this adapter's _MARKER_RE object)",
     "counterexample_fixture": "test_weak_prose_mention_never_recognized"},
    {"id": "SP-STRONG-02", "tier": "strong", "confidence": "high",
     "predicate": "declared_name_matches_registered_adapter",
     "basis": "a declared methodology name that IS a registered "
              "fingerprint id — declaration corroborated by registration",
     "counterexample_fixture": "test_unregister_reverts_honestly"},
    {"id": "SP-MEDIUM-01", "tier": "medium", "confidence": "medium",
     "predicate": "consistent_fingerprint_sequence",
     "basis": "multiple consistent methodology fingerprints in a "
              "context-plausible WORKFLOW order — auxiliary evidence "
              "ONLY; never decides recognized on its own",
     "counterexample_fixture": "test_medium_or_weak_mix_never_reports_conflict"},
    {"id": "SP-WEAK-01", "tier": "weak", "confidence": "low",
     "predicate": "prose_mention_of_skill_or_flow",
     "basis": "textual mentions of plan/review/test or skill NAMES in "
              "prose, filenames, or workflow similarity — MUST NOT "
              "establish Superpowers alone",
     "counterexample_fixture": "test_weak_prose_mention_never_recognized"},
    {"id": "SP-WEAK-02", "tier": "weak", "confidence": "low",
     "predicate": "generic_tool_usage_pattern",
     "basis": "generic tool use (git, pytest, file edits) shared by "
              "every methodology — no attribution power",
     "counterexample_fixture": "test_generic_tool_use_never_recognized"},
]

#: The ambiguous-state law (brief §2 / design C4): a conflict is >=2
#: DISTINCT registered adapters carrying STRONG-tier evidence at once.
#: Weak/medium mixes never report a conflict — they ride the existing
#: ladder unchanged.
AMBIGUOUS_RULE_IDS = ("SP-STRONG-01", "SP-STRONG-02")


# ------------------------------------------------- SKILL_STEPS descriptor (v0.0.7.1 T1)
#
# PROVENANCE: controller 12/03 經 plugin 原生載體盤點（design C9）；T1 12/03
# 對沙箱可達之 plugin 實檔逐字校對 — all 15 skills read verbatim from
# ~/.hermes/plugins/superpowers/skills/<skill>/SKILL.md through the Hermes
# skill 載體（terminal 不可達該路徑；skill_view 為校對通道，實檔 15/15
# 可達——無 UNVERIFIED 項）。校對結論：顯式編號步驟表＝下表 11 skill；
# using-superpowers / writing-plans / test-driven-development /
# writing-skills 的 SKILL.md 無編號步驟清單（規則文／模板／勾選清單／
# 命名循環圖），如實 stage-direct，不杜撰步驟。
SKILL_STEPS_PROVENANCE = (
    "controller 12/03 經 plugin 原生載體盤點；"
    "T1 12/03 對沙箱可達之 plugin 實檔逐字校對（15/15 SKILL.md 經 "
    "Hermes skill 載體讀取，無編號步驟者如實 stage-direct）")

#: The frozen evidence-class vocabulary a step may cite. Classes are
#: OBSERVABILITY CATEGORIES of the canonical event surface, not per-run
#: claims: a step's class list says what KIND of event could evidence the
#: step, never that it was observed in this run.
EVIDENCE_CLASSES = (
    "skill-marker",   # a superpowers:<name> marker hit (fingerprint channel)
    "declared",       # declared-table corroboration (config evidence)
    "tool-call",      # canonical tool_call event
    "tool-result",    # canonical tool_result event (ok plane)
    "test-run",       # a test command observed running
    "git-commit",     # a commit observed in the fact stream
    "artifact",       # a file write / path occurrence (artifact lane)
    "message",        # a user/assistant message on the transcript
    "delegation",     # a child session spawn (delegate/worker)
    "status",         # run_status / worker_status events
)

#: skill -> its explicit numbered steps, transcribed from the skill's own
#: SKILL.md ordered-step list (title = the file's step name, zh-TW gloss).
#: `observable`: False where the step is by definition internal (nothing
#: on any event surface can evidence it) — evidence MUST then be [].
#: Order = the file's own numbering; steps.py/query never read this table
#: for control flow — Task 3 renders it.
SKILL_STEPS = {
    "brainstorming": [  # "Before you start implementing, you must, in order: 1..4"
        {"step_id": "brainstorming:1",
         "title": "列舉可行方案，由夥伴擇一",
         "evidence": ["message"], "observable": True},
        {"step_id": "brainstorming:2",
         "title": "撰寫設計文件（短版或完整版）",
         "evidence": ["artifact"], "observable": True},
        {"step_id": "brainstorming:3",
         "title": "取得夥伴對該文件的批准",
         "evidence": ["message"], "observable": True},
        {"step_id": "brainstorming:4",
         "title": "invoke superpowers:writing-plans",
         "evidence": ["skill-marker", "tool-call"], "observable": True},
    ],
    "using-git-worktrees": [  # "## Step 0..3" (Step 0 first in file order)
        {"step_id": "using-git-worktrees:1",
         "title": "Step 0 偵測既有隔離工作區",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "using-git-worktrees:2",
         "title": "Step 1 建立隔離工作區（native 工具優先，git fallback）",
         "evidence": ["tool-call", "tool-result", "artifact"],
         "observable": True},
        {"step_id": "using-git-worktrees:3",
         "title": "Step 2 專案相依安裝",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "using-git-worktrees:4",
         "title": "Step 3 驗證乾淨基線（跑測試）",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
    ],
    "executing-plans": [  # "## The Task Loop ### 1..4"
        {"step_id": "executing-plans:1",
         "title": "領取任務（brief + BASE）",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "executing-plans:2",
         "title": "依序執行計畫步驟（TDD、讀每個輸出）",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
        {"step_id": "executing-plans:3",
         "title": "核對完成契約（每個 Expected 皆有實跑證據）",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "executing-plans:4",
         "title": "task-done：跑測試並記入 ledger",
         "evidence": ["tool-call", "tool-result", "artifact",
                      "git-commit"], "observable": True},
    ],
    "subagent-driven-development": [  # "## The Task Loop ### 1..5"
        {"step_id": "subagent-driven-development:1",
         "title": "派遣 implementer subagent（brief 為唯一需求來源）",
         "evidence": ["tool-call", "delegation"], "observable": True},
        {"step_id": "subagent-driven-development:2",
         "title": "處理實作者報告（四態分流）",
         "evidence": ["message", "artifact"], "observable": True},
        {"step_id": "subagent-driven-development:3",
         "title": "產生 review package 並派遣 task reviewer",
         "evidence": ["delegation", "tool-call"], "observable": True},
        {"step_id": "subagent-driven-development:4",
         "title": "fix loop（評論未清時，逐輪 scoped re-review）",
         "evidence": ["delegation", "tool-call", "git-commit"],
         "observable": True},
        {"step_id": "subagent-driven-development:5",
         "title": "ledger 完成行並結案 todo",
         "evidence": ["artifact"], "observable": True},
    ],
    "dispatching-parallel-agents": [  # "## The Pattern ### 1..4"
        {"step_id": "dispatching-parallel-agents:1",
         "title": "識別獨立故障域",
         "evidence": ["tool-call", "test-run"], "observable": True},
        {"step_id": "dispatching-parallel-agents:2",
         "title": "建立聚焦且自足的子任務描述",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "dispatching-parallel-agents:3",
         "title": "同一回應內平行派遣全部 subagent",
         "evidence": ["delegation"], "observable": True},
        {"step_id": "dispatching-parallel-agents:4",
         "title": "檢視各報告、查衝突、跑全套測試整合",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
    ],
    "systematic-debugging": [  # "## The Four Phases ### Phase 1..4"
        {"step_id": "systematic-debugging:1",
         "title": "Phase 1 根因調查（讀錯誤、重現、查近期變更、取證據）",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
        {"step_id": "systematic-debugging:2",
         "title": "Phase 2 模式分析（找可運作範例、比對差異）",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "systematic-debugging:3",
         "title": "Phase 3 單一假設並最小驗證",
         "evidence": ["tool-call", "test-run"], "observable": True},
        {"step_id": "systematic-debugging:4",
         "title": "Phase 4 實作根因修復（先失敗測試，再單一修復）",
         "evidence": ["tool-call", "tool-result", "test-run",
                      "git-commit"], "observable": True},
    ],
    "requesting-code-review": [  # "## How to Request 1..3"
        {"step_id": "requesting-code-review:1",
         "title": "取得 BASE/HEAD git SHA",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "requesting-code-review:2",
         "title": "以 code-reviewer 模板派遣 reviewer subagent",
         "evidence": ["delegation"], "observable": True},
        {"step_id": "requesting-code-review:3",
         "title": "依回饋行動（Critical 立即、Important 先行修復）",
         "evidence": ["git-commit", "message"], "observable": True},
    ],
    "receiving-code-review": [  # "## The Response Pattern 1..6"
        {"step_id": "receiving-code-review:1",
         "title": "READ：完整讀完回饋，先不回應",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:2",
         "title": "UNDERSTAND：以自身語重述需求",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:3",
         "title": "VERIFY：對照 codebase 實態查證",
         "evidence": ["tool-call"], "observable": True},
        {"step_id": "receiving-code-review:4",
         "title": "EVALUATE：對本 codebase 是否技術成立",
         "evidence": [], "observable": False},
        {"step_id": "receiving-code-review:5",
         "title": "RESPOND：技術性確認或理性反駁",
         "evidence": ["message"], "observable": True},
        {"step_id": "receiving-code-review:6",
         "title": "IMPLEMENT：逐項實作、逐項測試",
         "evidence": ["tool-call", "tool-result", "git-commit"],
         "observable": True},
    ],
    "finishing-a-development-branch": [  # "## Step 1..6"
        {"step_id": "finishing-a-development-branch:1",
         "title": "Step 1 驗證全套測試通過",
         "evidence": ["tool-call", "tool-result", "test-run"],
         "observable": True},
        {"step_id": "finishing-a-development-branch:2",
         "title": "Step 2 偵測環境（GIT_DIR/GIT_COMMON/worktree）",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "finishing-a-development-branch:3",
         "title": "Step 3 確定 base branch",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "finishing-a-development-branch:4",
         "title": "Step 4 呈現整合選項選單並等待夥伴決定",
         "evidence": ["message"], "observable": True},
        {"step_id": "finishing-a-development-branch:5",
         "title": "Step 5 執行所選（merge／PR／保留）",
         "evidence": ["tool-call", "git-commit"], "observable": True},
        {"step_id": "finishing-a-development-branch:6",
         "title": "Step 6 清理 worktree",
         "evidence": ["tool-call", "tool-result"], "observable": True},
    ],
    "verification-before-completion": [  # "## The Gate Function 1..5"
        {"step_id": "verification-before-completion:1",
         "title": "IDENTIFY：哪個命令能證明此項宣稱",
         "evidence": [], "observable": False},
        {"step_id": "verification-before-completion:2",
         "title": "RUN：完整重跑驗證命令",
         "evidence": ["tool-call", "tool-result"], "observable": True},
        {"step_id": "verification-before-completion:3",
         "title": "READ：讀全輸出、exit code、失敗計數",
         "evidence": ["tool-result"], "observable": True},
        {"step_id": "verification-before-completion:4",
         "title": "VERIFY：輸出是否支持宣稱",
         "evidence": [], "observable": False},
        {"step_id": "verification-before-completion:5",
         "title": "CLAIM：僅此時作出宣稱並附證據",
         "evidence": ["message"], "observable": True},
    ],
    "diagnosing-superpowers": [  # "## Workflow 1..7（5-7 為條件步驟）"
        {"step_id": "diagnosing-superpowers:1",
         "title": "Problem intake：問到可寫出問題陳述為止",
         "evidence": ["message"], "observable": True},
        {"step_id": "diagnosing-superpowers:2",
         "title": "Locate：解析 session 檔絕對路徑並建 case 檔",
         "evidence": ["tool-call", "artifact"], "observable": True},
        {"step_id": "diagnosing-superpowers:3",
         "title": "Triage：平行派遣 analysts，無 path:line 引用者丟棄",
         "evidence": ["delegation", "tool-call"], "observable": True},
        {"step_id": "diagnosing-superpowers:4",
         "title": "Report：依序填滿報告模板並展示",
         "evidence": ["artifact", "message"], "observable": True},
        {"step_id": "diagnosing-superpowers:5",
         "title": "GitHub issues（條件：報告 §7 指涉或夥伴要求）",
         "evidence": ["tool-call", "message"], "observable": True},
        {"step_id": "diagnosing-superpowers:6",
         "title": "Export bundle（條件：僅夥伴明確要求）",
         "evidence": ["artifact", "delegation"], "observable": True},
        {"step_id": "diagnosing-superpowers:7",
         "title": "Similar sessions（條件：被要求時）",
         "evidence": ["tool-call", "delegation"], "observable": True},
    ],
}

#: The four skills whose real SKILL.md carries NO explicit numbered step
#: list (prose rules / templates / checklists / a named cycle diagram).
#: They render stage-direct, honestly — design C9: 無顯式編號步驟者如實
#: stage-direct，不杜撰.
STAGE_DIRECT_SKILLS = (
    "using-superpowers",      # rule prose + tables, no numbered steps
    "writing-plans",          # section grammar + plan TEMPLATE steps
    "test-driven-development",  # named RED/GREEN/REFACTOR cycle, not numbered
    "writing-skills",         # checklist (checkboxes), not numbered steps
)
