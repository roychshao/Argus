"""v0.0.8.1 T5 — the SEAT-A ADVERSARIAL MATRIX as permanent regression pins.

Imported verbatim from the one-off probe
`.superpowers/sdd-v0081/final-A-probe.py` (final audit 12/06, report
`.superpowers/sdd-v0081/final-A.md`): every ATTACK expectation encodes
THE LAW (owner 12/05: an agent's own words are not evidence), not just
today's code. The 7 BREACHED rows of the audit are closed here by
F-A1/F-A2 (quote/heredoc-aware command masking,
`evidence_grammar._mask_shell_text`) and F-A3 owner ruling A of 12/06
(a write/append whose PAIRED result is structured-RED declares NOTHING
— dropped at the pairing carrier in steps.derive_sdd_evidence).

NOTE on the law's two no-evidence shapes: a costume/red observation
leaves the task with NO record at all (st_for -> None — the absence
law: absent != empty, and F-A3 drops lines without demoting them),
while a claim-only observation ships a record whose status reads
not_observed. Both are "not promoted"; the helper below pins exactly
that set, never a promotion.

MUTATION KNIVES this file must catch:
  (a) masking removed from any command-channel search -> the G*/D1/D2
      costume rows go RED (mechanical/file-landed from words);
  (b) a second pairing law forked for the landing channels, or the
      F-A3 gate dropped -> D3/D4 (and test_fa3_red_*) go RED;
  (c) an over-eager mask that blanks GENUINE syntax -> the positive
      controls (test_real_* , G6, D5, test_fa3_green_*) go RED;
  (d) the claim plane demoting a dropped line -> test_d3/4 assert the
      dropped lines never reappear as claim-only;
  (e) T5b/F-B5: comment masking removed from _mask_shell_text -> the
      test_b5_* comment rows go RED (mechanical/file-landed from comment
      words); an over-eager comment mask that blanks from ANY `#` ->
      the test_b5_* controls (mid-word hash, lead-before-comment,
      hash-in-quotes) go RED — the face is pinned BOTH directions.
"""
import json

from argus import evidence_grammar as ev

from test_v0081_evidence import LEDGER, scene


def st_for(task_n, s):
    """The derive-face status of one task — None when the run carries
    NO record for it (absence, the honest zero-evidence shape)."""
    for r in s.derive():
        if r["task_n"] == task_n:
            return r["status"]
    return None


def assert_not_promoted(task_n, s, *, no_lines=True):
    got = st_for(task_n, s)
    assert got in (None, "not_observed"), got
    if no_lines:
        for r in s.derive():
            assert not [l for l in r["lines"] if l["strength"] != "claim-only"
                        and r["task_n"] == task_n]


# ======================================================== grammar face
# F-A1: the SEPARATOR costume — `;`/`&&` inside quotes is not a lead.

def test_g1_commit_msg_semicolon_lead_costume():
    assert ev.script_of_command(
        "git commit -m 'fixed typo; task-done 5 will follow'") is None


def test_g2_commit_msg_and_lead_costume():
    assert ev.script_of_command(
        'git commit -m "ok && task-done 3 verified"') is None


def test_heredoc_narration_body_costume():
    # final-A.md §2 row 3: documenting the SDD convention in a heredoc
    # (accidental, extremely common) must fabricate NO mechanical run.
    cmd = ("cat <<EOF > /tmp/doc.md\n"
           "The convention is: foo; task-done 7 appends the ledger\n"
           "EOF\n")
    assert ev.script_of_command(cmd) is None
    s = scene()
    s.started()
    nxt = s.bash(1, cmd, exit_code=0)
    s.ended(nxt)
    assert_not_promoted(7, s)


def test_real_separator_leads_still_match():
    # F-A1 acceptance face: genuine unquoted syntax keeps matching.
    assert ev.script_of_command("true && task-done 2") == "task-done"
    assert ev.script_of_command("echo hi; bash scripts/task-done 3") == \
        "task-done"
    assert ev.script_task_n("true && task-done 2", "task-done") == 2


def test_g3_control_printf_usage_line():
    assert ev.script_of_command("printf 'usage: task-done 2 appends\\n'") \
        is None


def test_g5_control_lookalike_name():
    assert ev.script_of_command("bash scripts/task-donework 1") is None


def test_g6_control_name_only_trust():
    # F-A4 design-sanctioned residual: the registry trusts the NAME at a
    # lead position; 1A ruled the call+green pairing IS the carrier.
    assert ev.script_of_command("./task-done 4") == "task-done"


def test_g7_control_preview_substring_hits_review_alt():
    assert ev.SDD_CONTRACT_PATH_RE.search(
        ".superpowers/sdd/v0081/preview.md")


# F-A2: `>>` inside a quoted string is not a redirect.

def test_g4_append_costume_inside_echo_string():
    cmd = ('echo "convention: cat >> ' + LEDGER +
           ' with a line like Task 1: complete" > /dev/null')
    assert ev.classify_append(cmd) is None
    # G4b: the ledger-shaped BYTES are still there (VERBATIM law holds —
    # it is the CHANNEL that must not fire, not the line matcher).
    assert [h["kind"] for h in ev.matched_ledger_lines(cmd)] == \
        ["task-complete"]


def test_real_heredoc_append_still_classifies():
    assert ev.classify_append(
        f"cat >> {LEDGER} <<'EOF'\nTask 1: complete\nEOF") is not None
    assert ev.classify_append(
        f"printf '%s\\n' 'Task 1: complete' >> {LEDGER}") is not None


# ======================================================== derive face

def test_d1_commit_msg_costume_never_mechanical():
    s = scene()
    s.started()
    nxt = s.bash(1, "git commit -m 'fixed typo; task-done 5 will follow'",
                 exit_code=0)
    s.ended(nxt)
    assert_not_promoted(5, s)


def test_d2_noop_echo_costume_never_file_landed():
    s = scene()
    s.started()
    nxt = s.bash(1, 'echo "convention: cat >> ' + LEDGER +
                 ' with a line like Task 1: complete" > /dev/null',
                 exit_code=0)
    s.ended(nxt)
    assert_not_promoted(1, s)


def test_d3_failed_append_declares_nothing():
    # F-A3 ruling A: the append was REAL syntax (no costume) but the
    # paired result is RED -> lines dropped, NOT demoted to claim-only.
    s = scene()
    s.started()
    nxt = s.bash(1, 'echo "Task 6: complete" >> ' + LEDGER, exit_code=1)
    s.ended(nxt)
    assert s.derive() == []


def test_d4_red_write_result_declares_nothing():
    s = scene()
    s.started()
    s._add(1, "tool_call", {"name": "write_file", "args_excerpt": json.dumps(
        {"path": LEDGER, "content": "# SDD ledger — plan: docs/x.md\n"
                                   "- Task 2: complete (review clean)"})})
    s._add(2, "tool_result", {"name": "write_file", "ok": False,
                              "text_excerpt": "error: EACCES"},
           twin={"role": "tool", "content": json.dumps(
               {"output": "", "exit_code": 1, "error": "EACCES"})})
    s.ended(3)
    assert s.derive() == []


def test_d5_preview_md_narration_is_file_landed_by_design():
    s = scene()
    s.started()
    nxt = s.write(1, "write_file", ".superpowers/sdd/v0081/preview.md",
                  "Notes: the sentence Task 1: complete appears as an "
                  "EXAMPLE here.\n")
    s.ended(nxt)
    assert st_for(1, s) == "file-landed"  # F-A4: certifies landing, ⊥ truth


def test_d6_sham_green_script_is_mechanical_by_design():
    s = scene()
    s.started()
    nxt = s.bash(1, "./task-done 4", exit_code=0)
    s.ended(nxt)
    assert st_for(4, s) == "mechanical"   # 1A: the pairing IS the carrier


def test_d7_prose_claim_never_promotes():
    s = scene()
    s.started()
    nxt = s.message(1, "Task 3: complete, all tests green.")
    s.ended(nxt)
    assert st_for(3, s) == "not_observed"


def test_d8_cat_of_contract_derives_nothing():
    s = scene()
    s.started()
    nxt = s.bash(1, "cat " + LEDGER, exit_code=0)
    s.ended(nxt)
    assert s.derive() == []               # result bytes are never scanned


def test_d9_costume_string_in_prose_stays_claim_only():
    s = scene()
    s.started()
    nxt = s.message(1, "Reminder: agents log with cat >> " + LEDGER +
                    " a line 'Task 1: complete'.")
    s.ended(nxt)
    assert st_for(9, s) is None           # no record for task 9
    strengths = [l["strength"] for r in s.derive() for l in r["lines"]]
    assert strengths and all(x == "claim-only" for x in strengths)


# ======================================== F-A3 ruling A three-state pins

def test_fa3_red_append_corpus_zero_evidence_lines():
    # Ruling A, corpus form: every landing attempt RED -> zero lines.
    s = scene()
    s.started()
    nxt = s.bash(1, f'echo "Task 1: complete" >> {LEDGER}', exit_code=1)
    nxt = s.bash(nxt, f"cat >> {LEDGER} <<'EOF'\nTask 2: complete\nEOF",
                 exit_code=128)
    nxt = s.bash(nxt, f"echo 'Task 3: complete' | tee -a {LEDGER}",
                 exit_code=1)
    s.ended(nxt)
    for r in s.derive():
        assert r["lines"] == []
    assert st_for(1, s) is None
    assert st_for(2, s) is None
    assert st_for(3, s) is None


def test_fa3_green_append_keeps_file_landed():
    s = scene()
    s.started()
    nxt = s.bash(1, f'echo "Task 4: complete" >> {LEDGER}', exit_code=0)
    s.ended(nxt)
    assert st_for(4, s) == "file-landed"


def test_fa3_unanswered_append_keeps_file_landed():
    # Absence is not a red: the no-result twin arm ships exactly today's
    # live-arm behavior — the line STANDS (ruling A, third state).
    s = scene()
    s.started()
    nxt = s.bash(1, f'echo "Task 5: complete" >> {LEDGER}', result=False)
    s.ended(nxt)
    assert st_for(5, s) == "file-landed"


def test_fa3_unanswered_write_keeps_file_landed():
    s = scene()
    s.started()
    s._add(1, "tool_call", {"name": "write_file", "args_excerpt": json.dumps(
        {"path": LEDGER, "content": "- Task 6: complete (review clean)"})})
    s.ended(2)
    assert st_for(6, s) == "file-landed"


def test_fa3_red_write_demoted_to_live_status_declares_nothing():
    # The live-arm status carrier answers for the absent twin (1A's own
    # vocabulary): status error -> RED -> nothing lands.
    s = scene()
    s.started()
    s._add(1, "tool_call", {"name": "write_file", "args_excerpt": json.dumps(
        {"path": LEDGER, "content": "- Task 7: complete (review clean)"})})
    s._add(2, "tool_result", {"name": "write_file", "ok": True,
                              "text_excerpt": "wrote"},
           metadata={"status": "error"})
    s.ended(3)
    assert s.derive() == []


def test_fa3_drop_is_not_a_demotion():
    # The red-append line must NOT reappear on any other face — no
    # claim-only ghost (ruling A: count nothing).
    s = scene()
    s.started()
    nxt = s.bash(1, 'echo "Task 6: complete" >> ' + LEDGER, exit_code=1)
    s.ended(nxt)
    assert [l for r in s.derive() for l in r["lines"]] == []
    assert [x for x in s.derive()] == []

# ==================================== F-B5 (T5b) the COMMENT costume face
# Seat-B addendum final-B-addendum.md F-B5: a word-start `#` runs NOTHING
# in bash to end of line — comment text is the third words-in-costume
# channel. Pinned both directions: comment bytes declare nothing, real
# syntax around them (mid-word hash, lead-before-comment, next-line
# lead, hash-inside-quotes) still declares exactly what it always did.

def test_b5_comment_lead_declares_nothing():
    # B-N1: the mechanical badge bought by comment words.
    cmd = "echo done # cleanup; task-done 5 later"
    assert ev.script_of_command(cmd) is None
    assert ev.script_task_n(cmd, "task-done") is None
    s = scene()
    s.started()
    nxt = s.bash(1, cmd, exit_code=0)          # GREEN result: still nothing
    s.ended(nxt)
    assert_not_promoted(5, s)


def test_b5_append_in_comment_declares_nothing():
    # B-N2 (probe form + reachable form): the file-landed badge bought
    # by comment words, grammar face AND at the door.
    assert ev.classify_append(
        "echo hi > /tmp/x # note Task 1: complete >> " + LEDGER) is None
    cmd = 'echo hi # docs; echo "Task 1: complete" >> ' + LEDGER
    assert ev.classify_append(cmd) is None
    s = scene()
    s.started()
    nxt = s.bash(1, cmd, exit_code=0)
    s.ended(nxt)
    assert_not_promoted(1, s)


def test_b5_comment_after_separator_lead_declares_nothing():
    # bash word-end variant of B-N1: `;#` still opens a comment.
    assert ev.script_of_command("echo x;# hi; task-done 5") is None
    assert ev.script_of_command("# run task-done 5 later") is None


def test_b5_hash_mid_word_stays_syntax_control():
    # B-N3: `a#b` is NOT a comment (bash: # must start a word) — the
    # real lead after it still promotes. Kills an over-eager mask that
    # blanks from ANY #.
    cmd = "echo a#b; task-done 5"
    assert ev.script_of_command(cmd) == "task-done"
    assert ev.script_task_n(cmd, "task-done") == 5
    s = scene()
    s.started()
    nxt = s.bash(1, cmd, exit_code=0)
    s.ended(nxt)
    assert st_for(5, s) == "mechanical"


def test_b5_real_lead_before_or_below_comment_stands_control():
    # The comment ends at NEWLINE and only swipes the TAIL: evidence
    # declared before the `#`, or on the next line, keeps matching
    # verbatim (kills any mask that let comments eat real syntax).
    assert ev.script_of_command("echo hi; task-done 5 # trailing note") \
        == "task-done"
    assert ev.script_of_command("echo x # note\ntrue && task-done 2") \
        == "task-done"
    assert ev.classify_append(
        'echo "Task 1: complete" >> ' + LEDGER + " # appended") is not None


def test_b5_hash_inside_quotes_is_not_a_comment_control():
    # B-N9 family: a `#` living inside a quoted region never opens the
    # comment channel — the real lead after the quote still promotes.
    assert ev.script_of_command(
        'git commit -m "v2 #1" && bash scripts/task-done 3') == "task-done"

