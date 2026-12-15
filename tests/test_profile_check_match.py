"""Task 2 (check-evidence-progress): the ``workflow.checks`` row carries an
optional ``match`` anchor — a reference-only token list that a later
collector (Task 3) can machine-match against tool-call args.

Schema-side law (single source: domains.py FIELD_DOMAINS checks row):
  * ``match`` is OPTIONAL — absence law: a row without it stays legal
    (every pre-existing checks row stays green);
  * items are plain strings (``items="str"``, no pattern — the token
    vocabulary lives in argus/check_tokens.py and is matched downstream,
    never re-enforced at the declaration door);
  * ``max_items=20`` — the cap is the table's, projected nowhere else.

All probes go through the REAL door — ``P.validate()`` takes ONE Profile
(same construction style as the k6/k2 probes); no second construction path.
"""
import pytest

from argus import profiles as P


def _meta(**kw):
    kw.setdefault("stability", "stable")
    return P.MetaBlock(version=2, id="check-match-probe", **kw)


def _profile(**wfkw):
    wfkw.setdefault("version", 2)
    return P.Profile(meta=_meta(), workflow=P.WorkflowBlock(**wfkw))


def test_checks_row_with_match_anchor_passes_the_door():
    """A checks row declaring ``match`` passes validate() — the anchor is a
    legal roster member (the door's closed roster is the table's)."""
    P.validate(_profile(checks=({"id": "x",
                                 "statement": "the pytest suite is green",
                                 "match": ["pytest"]},)))


def test_checks_row_without_match_stays_valid():
    """Absence law: ``match`` optional — a row WITHOUT it remains legal, so
    every existing declaration keeps validating unchanged."""
    P.validate(_profile(checks=({"id": "x",
                                 "statement": "the pytest suite is green"},)))


def test_match_item_must_be_a_string():
    """The item value domain is the table's (items="str"): a non-string
    entry reds at the door."""
    with pytest.raises(ValueError, match="must be a string"):
        P.validate(_profile(checks=({"id": "x", "statement": "s",
                                     "match": [7]},)))


def test_match_over_20_items_is_red():
    """The cap is the table's (max_items=20) — 21 tokens red."""
    with pytest.raises(ValueError, match="at most 20 items"):
        P.validate(_profile(checks=({"id": "x", "statement": "s",
                                     "match": [f"t{i}"
                                               for i in range(21)]},)))
