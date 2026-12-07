"""Argus v0.0.11 TDD-pivot design-time experiment (evidence, not shipped code).
Registers a full six-block TDD profile through the PUBLIC door and probes
each plane's answer, on the live tree, read-only repo, zero writes."""
import sys
sys.path.insert(0, "/workspace/artifacts/argus")
from argus import profiles
from argus.profiles import (Profile, MetaBlock, IdentityBlock, GrammarBlock,
                            WorkflowBlock, ConformanceBlock, GatingBlock)
from argus.backend import interpretation
from argus import steps

PROF = Profile(
    meta=MetaBlock(version=1, id="tdd", stability="candidate",
                   display_name="Test-Driven Development"),
    identity=IdentityBlock(version=1, fingerprints=(), declared_ok=True),
    grammar=GrammarBlock(
        version=1,
        contract_paths=(),
        lines=({"kind": "tdd-doctrine",
                "pattern": r"(?i)^(never write a (line of )?code without a failing test|failing test first)",
                "cite": "docs/evidence/v011-tdd/BECK-LAWS.txt (Beck golden rule; Kent Beck 2002 TDD:B.E.)"},),
        scripts=(),
        claims=({"kind": "workflow-declaration",
                 "pattern": r"(?i)\b(write a failing test (first|before)|red[- ]green[- ]refactor)\b",
                 "cite": "Beck 2002; Uncle Bob Three Laws (Symflower whitepaper 2023 §laws)"},),
        checks=()),
    workflow=WorkflowBlock(
        version=1,
        phases={"red": "write one failing test (law 2)",
                "green": "just enough code to pass (law 3)",
                "refactor": "remove duplication, tests stay green (Beck step 3)"},
        phase_order=("red", "green", "refactor"),
        skill_steps={},
        evidence_classes=("test-run", "source-edit")),
    conformance=ConformanceBlock(
        version=1,
        pins=({"grammar_row": "lines[0]", "test_id": "tests/test_v011_tdd_probe.py::NEVER_RUN_shipped" if False else "tests/test_extensibility_fake_methodology.py::test_registration_makes_markers_detectable"},),
        counterexamples=(),
        provenance="design-time sketch; cites are external doctrine texts"),
    gating=GatingBlock(version=1, observation_gate="grammar_scoped"))

print("== E1 register (public door, six blocks, identity-empty) ==")
try:
    profiles.register(PROF)
    print("register: OK  PROFILES ids:", sorted(profiles.PROFILES))
except ValueError as e:
    print("register: REJECTED:", e)

print("== E2 identity-plane visibility of the name 'tdd' ==")
print("'tdd' in interpretation.FINGERPRINTS:", "tdd" in interpretation.FINGERPRINTS)
print("FINGERPRINTS roster:", sorted(interpretation.FINGERPRINTS))
print("profiles.get('tdd').identity.declared_ok:", profiles.get("tdd").identity.declared_ok)

print("== E3 evidence-plane gate (steps.evidence_plane_open) ==")
print("gate('tdd')  :", steps.evidence_plane_open("tdd"))
print("gate(None)   :", steps.evidence_plane_open(None), "  <- an unrecognized run passes None (interpretation methodology=None)")

print("== E4 sequences slot availability (P-092) ==")
gb = profiles.get("tdd").grammar
print("GrammarBlock slots:", [f for f in ("contract_paths","lines","scripts","claims","checks","sequences") if hasattr(gb, f)])

print("== E5 shadowing / withdrawal hygiene on the same door ==")
try:
    profiles.register(PROF)   # identical object re-register
    print("re-register same object: no-op OK")
except ValueError as e:
    print("re-register:", e)
p2 = Profile(meta=MetaBlock(version=1, id="tdd"), identity=IdentityBlock(version=1))
try:
    profiles.register(p2)
    print("shadow-register DIFFERENT profile same id: ACCEPTED (BUG)")
except ValueError as e:
    print("shadow-register refused:", str(e)[:60])
