"""argus/check_tokens.py — the single-source check-token vocabulary (v1).

Pure vocabulary module: stdlib only, zero I/O, zero imports from other
argus modules (repo discipline — mirrors argus/artifacts_grammar.py).

Task 1 of the check-evidence-progress plan: this table is the SINGLE
truth source for "which tool-args strings look like a check-runner
invocation". Task 3 (later) matches tool-call args against these
tokens; nothing else may re-declare runner names.

Honesty rules baked into the table:
  * bare general words (``test``, ``run``, ``check``) are NOT tokens —
    they appear in ordinary prose and must never count as evidence;
  * multi-word runner phrases (``go test``, ``npm test``) are matched
    whole, with word boundaries, so e.g. ``cargo test`` never matches
    the go-test family.

``token_hits(args, family)`` returns True iff some token of ``family``
occurs in ``args`` at a word boundary (case-sensitive). An unknown
family yields False — an undeclared family can never hit; negative
decisions stay visible as absence in the table, never guessed.
"""

import re

# check-family key -> args tokens (v1: common runners only, no extras)
CHECK_TOKENS: dict[str, tuple[str, ...]] = {
    "python-test": ("pytest", "unittest"),
    "js-test": ("jest", "mocha", "vitest"),
    "go-test": ("go test",),
    "rust-test": ("cargo test",),
    "node-pkg": ("npm test", "pnpm test", "yarn test"),
    "jvm-test": ("mvn test", "gradle test"),
    "dotnet-test": ("dotnet test",),
    "php-test": ("phpunit",),
    "ruby-test": ("rspec",),
}


def token_hits(args: str, family: str) -> bool:
    """True iff any token of ``family`` occurs in ``args`` at a word boundary."""
    tokens = CHECK_TOKENS.get(family, ())
    return any(re.search(rf"\b{re.escape(token)}\b", args) for token in tokens)
