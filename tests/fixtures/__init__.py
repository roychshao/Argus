"""Test-only fixtures namespace (v0.0.4 T1).

Not packaged (pyproject includes ``argus*`` only). Holds throwaway proof
integrations used by tests — currently ``fakeruntime/``, a complete minimal
third-party runtime registration whose only job is to prove the pipeline's
claim: adding a runtime changes zero core file. docs/runtime-integration-
guide.md is written FROM this fixture.
"""
