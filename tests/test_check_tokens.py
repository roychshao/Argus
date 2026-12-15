"""Tests for argus/check_tokens.py — single-source check-token vocabulary.

RED pins per the signed Task 1 brief (check-evidence-progress plan):
- token_hits("python -m pytest tests/", "python-test") is True;
- token_hits("echo run the test", "python-test") is False — bare general
  words (test/run/check) must never count as hits.

Plus v1 contract pins: every declared family hits its representative
runner args, word boundaries are enforced ("cargo test" must NOT hit
the go-test family even though it contains the substring "go test"),
and an unknown family never hits.

Pure vocabulary module: stdlib only, zero I/O (repo discipline).
"""
import pytest

from argus.check_tokens import CHECK_TOKENS, token_hits

# The signed v1 family set — the table must not grow extra families silently.
V1_FAMILIES = {
    "python-test",
    "js-test",
    "go-test",
    "rust-test",
    "node-pkg",
    "jvm-test",
    "dotnet-test",
    "php-test",
    "ruby-test",
}

# Representative runner args per family (one case per declared token).
HIT_CASES = [
    ("python-test", "python -m pytest tests/"),
    ("python-test", "python -m unittest discover"),
    ("js-test", "npx jest --ci"),
    ("js-test", "npx mocha"),
    ("js-test", "npx vitest run"),
    ("go-test", "go test ./..."),
    ("rust-test", "cargo test --release"),
    ("node-pkg", "npm test"),
    ("node-pkg", "pnpm test"),
    ("node-pkg", "yarn test"),
    ("jvm-test", "mvn test"),
    ("jvm-test", "gradle test"),
    ("dotnet-test", "dotnet test"),
    ("php-test", "vendor/bin/phpunit"),
    ("ruby-test", "bundle exec rspec"),
]


def test_brief_pin_pytest_hit():
    # Signed pin 1: a pytest invocation must hit the python-test family.
    assert token_hits("python -m pytest tests/", "python-test") is True


def test_brief_pin_general_words_are_not_hits():
    # Signed pin 2: "run"/"test" alone are ordinary prose, never evidence.
    assert token_hits("echo run the test", "python-test") is False


@pytest.mark.parametrize("family,args", HIT_CASES)
def test_every_v1_family_hits_its_runner(family, args):
    assert token_hits(args, family) is True


def test_bare_general_words_hit_no_family():
    for family in CHECK_TOKENS:
        assert token_hits("echo run the test and check it", family) is False


def test_word_boundary_cargo_test_does_not_hit_go_test():
    # "cargo test" CONTAINS the substring "go test" (car[go test]); only
    # word-boundary matching keeps the go-test family honest.
    assert token_hits("cargo test", "go-test") is False


def test_unknown_family_never_hits():
    assert token_hits("go test ./...", "no-such-family") is False


def test_check_tokens_is_single_source_vocabulary():
    # Interface pin: dict[str, tuple[str, ...]], exact v1 family set,
    # non-empty token strings. No extra families.
    assert set(CHECK_TOKENS) == V1_FAMILIES
    for tokens in CHECK_TOKENS.values():
        assert isinstance(tokens, tuple) and tokens
        assert all(isinstance(t, str) and t for t in tokens)
