"""``fakeruntime`` — the throwaway SECOND-runtime proof integration
(v0.0.4 T1, design spec §1 'expansion proof').

Everything a third party must provide, in ~150 lines and zero core edits:
reader (synthetic raw dicts), normalizer, activity map (data file), and a
fingerprint slice. tests/test_extensibility_fake_runtime.py registers this
module through the PUBLIC argus.backend.runtimes_registry API at test time
and asserts the whole pipeline answers for a runtime the core has never
heard of — while storage.py/app.py stay byte-identical to BASE.

Read docs/runtime-integration-guide.md (written from this file backwards)
before imitating it.
"""
from .runtime import (FINGERPRINT, MARKER, RUNTIME_ID, WARNINGS, canonicalize,
                      context_from_raws, make_spec, native_type_of, read,
                      register, row_order, unregister)

__all__ = ["FINGERPRINT", "MARKER", "RUNTIME_ID", "WARNINGS", "canonicalize",
           "context_from_raws", "make_spec", "native_type_of", "read",
           "register", "row_order", "unregister"]
