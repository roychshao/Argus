#!/usr/bin/env python3
"""Regenerate superpowers-example.toml cleanly (REV2.1). Run from evidence dir."""
import pathlib, tomllib

Q3 = "'''"
NL = "\n"
parts = []
def a(line=""): parts.append(line)

a("# superpowers Profile — Profile-Spec v1 TOML, REV2.1 normative example.")
a("# Machine-checked by validate_example.py (tomllib + roster + L1-L9/T1-T3).")
a()
a("[meta]")
a("version = 2")
a('id = "superpowers"')
a('stability = "stable"')
a('display_name = "Superpowers"')
a('description = "Skill-driven development: design -> plan -> setup -> TDD -> review -> verification -> finish."')
a('purpose = "Turn the agent development process into an auditable engineering workflow"')
a('applicability = ["multi-step software development", "deliveries requiring review/gate"]')
a('groups = ["bootstrap", "meta"]')
a('view_hints = [{ lane_by = "worker", layout = "dag", emphasize = ["implement", "review-gate"] }]')
a()
a("[meta.provenance]")
a('generated_by = "hand-ported"')
a('approved_by = ["2026-12-07: owner port ruling \\"build superpowers out, then compare against the original\\""]')
a()
a("[identity]")
a("version = 1")
a("declared_ok = true")
a()
a("[[identity.fingerprints]]")
a('id = "skill-view-hit"')
a("pattern = " + Q3 + r'''(?i)skill_view\("superpowers:|superpowers:[a-z-]+''' + Q3)
a('cite = "argus/adapters/superpowers.py:42@14c58b5"')
a('source = "human-provided"')
a('proof = ["file:docs/evidence/v010-m2/GOLDEN.sha256", "git:1be1da6"]')
a()
a("[grammar]")
a("version = 1")
a("[[grammar.contract_paths]]")
a('id = "plan-doc"')
a('pattern = "docs/superpowers/plans/"')
a('cite = "argus/evidence_grammar.py:102 (SDD_PLAN_ROOT)"')
a()
a("[[grammar.lines]]")
a('id = "ledger-lines"')
a('kind = "task-complete"')
a("pattern = " + Q3 + r"Task\s+\d+:\s*complete\b" + Q3)
a('cite = "argus/evidence_grammar.py:166 (LEDGER_LINES task-complete)"')
a()
a("[[grammar.claims]]")
a('id = "commit"')
a('kind = "task-complete"')
a("pattern = " + Q3 + "(?i)(git commit|[0-9a-f]" + "{7})" + Q3)
a('cite = "argus/evidence_grammar.py:470 (CLAIMS)"')
a()
a("[[grammar.scripts]]")
a('id = "task-done"')
a('name = "task-done"')
a("invoke_pattern = " + Q3 + r"(?:^|[;&|]\s*)(?:(?:bash|sh|zsh|python3?|uv run)\s+)?(?:[\w./-]*/)?task\-done(?:\.sh)?\b" + Q3)
a('cite = "argus/profiles/superpowers.py _SCRIPT_ROWS (verbatim row)"')
a()
a("[[grammar.checks]]")
a('id = "pytest-board"')
a('check = "test"')
a('tool = "terminal"')
a("pattern = " + Q3 + "pytest( |$)" + Q3)
a("requires_zero_failure = true")
a('cite = "argus/check_grammars.py:201 (CHECK_SUMMARY_GRAMMARS test rows)"')
a()
a("[[grammar.checks]]")
a('id = "review-verdict"')
a('check = "review"')
a('tool = "ledger"')
a("pattern = " + Q3 + r"(?i)verdict: *(approved|changes)" + Q3)
a("requires_zero_failure = false")
a('cite = "argus/evidence_grammar.py CLAIMS/R15(2) family"')
a()
a("[workflow]")
a("version = 2")
NODES = [  # (id, requiredness, kind, done_when[], purpose, check_ref[])
    ("design", None, None, [], "produce a form that can be vetoed", []),
    ("plan", None, None, [], "cut into an executable knife", []),
    ("setup", "optional", None, [], "solidify the repeatable environment steps", []),
    ("implement", None, None, ["artifact:ledger"], None, []),
    ("review-gate", None, "gate", [], None, ["check:review-verdict"]),
    ("verify-gate", None, "gate", [], None, ["check:pytest-board"]),
    ("finish", None, None, ["artifact:blade-commit"], None, []),
]
for nid, req, kind, done, purpose, crefs in NODES:
    a("[[workflow.nodes]]")
    a('id = "%s"' % nid)
    if kind: a('kind = "%s"' % kind)
    if req: a('requiredness = "%s"' % req)
    if purpose: a('purpose = "%s"' % purpose)
    if done: a("done_when = [%s]" % ", ".join('"%s"' % x for x in done))
    if crefs: a("check_ref = [%s]" % ", ".join('"%s"' % x for x in crefs))
    a()
EDGES = [
    ("design", "plan", "sequential", None, None),
    ("plan", "setup", "sequential", None, None),
    ("plan", "implement", "sequential", None, None),
    ("setup", "implement", "sequential", None, None),
    ("implement", "review-gate", "sequential", None, None),
    ("review-gate", "verify-gate", "sequential", "pass", None),
    ("review-gate", "implement", "retry", "fail", None),
    ("verify-gate", "finish", "sequential", "pass", None),
    ("verify-gate", "implement", "rollback", "fail", None),
]
for f, t, k, on, cond in EDGES:
    a("[[workflow.edges]]")
    a('from = "%s"' % f)
    a('to = "%s"' % t)
    a('kind = "%s"' % k)
    if on: a('on = "%s"' % on)
    if cond: a('condition_ref = "%s"' % cond)
    a()
ARTS = [
    ("plan-doc", "plan", "conditional", "node:setup", "path", "plan-doc"),
    ("ledger", "implement", "required", None, "line", "ledger-lines"),
    ("board-run", "verify-gate", "required", None, "check", "pytest-board"),
    ("blade-commit", "finish", "required", None, "claim", "commit"),
]
ARTS.append(("run-report", "finish", "optional", None, "event", "report"))
for aid, node, req, cond, ck, ref in ARTS:
    a("[[workflow.artifacts]]")
    a('id = "%s"' % aid)
    a('node = "%s"' % node)
    a('requiredness = "%s"' % req)
    if cond: a('condition_ref = "%s"' % cond)
    a('carries = { kind = "%s", ref = "%s" }' % (ck, ref))
    a()
a("[[workflow.quality]]")
a('id = "gold-law"')
a('statement = "gold must never be a rule self-output"')
a('enforced_by = "check:review-verdict"')
a()
a("[[workflow.quality]]")
a('id = "rerun-law"')
a('statement = "every knife re-runs the committed-state"')
a()
a("[[workflow.roles]]")
a('role = "implementer"')
a('tools = ["terminal", "patch", "write_file"]')
a()
a("[[workflow.roles]]")
a('role = "reviewer"')
a('tools = ["read_file"]')
a()
a("[workflow.completion]")
a('requires = ["artifact:ledger", "artifact:board-run", "artifact:blade-commit"]')
a()
a("[conformance]")
a("version = 1")
a('provenance = "M2 port: rows extracted with zero restated values (semantic-pipeline §20); register replayed byte-identical."')
a()
a("[gating]")
a("version = 1")
a('observation_gate = "identity_scoped"')
a()

text = NL.join(parts)
pathlib.Path("superpowers-example.toml").write_text(text, encoding="utf-8")
d = tomllib.loads(text)
print("tomllib OK:", sorted(d))
print("fp keys:", sorted(d["identity"]["fingerprints"][0]))
print("checks:", [(r["id"], r["pattern"]) for r in d["grammar"]["checks"]])
