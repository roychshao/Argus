"""argus/evidence_grammar.py — registered SDD EVIDENCE GRAMMAR TABLE (pure
data + pure matchers, v0.0.8.1 Task 1; design 2026-12-05-argus-v0081 §2.1,
controller ruling of 12/05 recorded in the v0.0.8 ledger).

Mirrors the argus/artifacts_grammar.py / argus/check_grammars.py discipline:
a PURE module — stdlib only, zero I/O, zero backend imports. It is the
single truth source for "which paths, which ledger lines and which script
commands carry Superpowers evidence", so the derivation
(argus/steps.py derive_sdd_evidence) iterates THESE rows and keeps the
R15 placement law on the evidence plane: tool/methodology vocabulary lives
in THIS module (data), the derivation code carries none.

THE EVIDENCE LAW this table serves (design §1, owner 12/05: an agent's own
words are not evidence; only what a superpowers skill lands in a contract
file is):

  mechanical    — a run carries a command-class tool_call whose STRUCTURED
                  command INVOKES a registered SDD script (SDD_SCRIPTS
                  rows — argv[0]-class position: the script name at a
                  segment lead, optionally led by an interpreter and/or a
                  path; F-T1-R1) and the paired tool_result is GREEN (structured
                  exit_code == 0, else the live-arm status "ok"). A
                  `task-done` appends its ledger line only when tests are
                  green — the strongest signal. Owner ruling 1A: the
                  script call + green result PAIRING is the carrier; the
                  append happens INSIDE the script and never surfaces as a
                  separate write event — no observation plane is invented
                  for what the plane cannot show.
  file-landed   — TWO channels, per the controller ruling (v0081-T1,
                  12/05). The v0.0.7 anti-guessing law governs the
                  ARTIFACT plane (zero diff here); evidence derivation
                  reads only OBSERVED event bytes, invents nothing:
                  (1) write-semantic tool events (WRITE_CHANNELS rows)
                      whose declared path matches SDD_CONTRACT_PATH_RE and
                      whose payload CONTENT carries a LEDGER_LINES hit;
                  (2) APPEND_CHANNELS commands (cat/tee/printf/echo >>
                      contract path — SDD convention appends ledgers via
                      terminal heredoc; this repo's own V-cycle ledger is
                      proof of channel reality) whose VERBATIM command
                      bytes carry a LEDGER_LINES hit.
                  Redirect to a NON-contract path declares NOTHING
                  (pinned counterexample). COSTUME LAW (v0.0.8.1 T5,
                  F-A1/F-A2 12/06): both command channels match on the
                  _mask_shell_text SYNTAX view — a separator or `>>`
                  living inside quotes / a heredoc body / a word-start
                  `#` comment is words, not syntax (comment channel:
                  T5b, F-B5). LANDING LAW (same knife, F-A3 owner ruling A):
                  a write/append whose PAIRED result is structured-RED
                  declares NOTHING (lines dropped, never demoted);
                  green-or-unanswered keeps file-landed. file-landed
                  still certifies auditable LANDING, not content truth
                  (F-A4 design-sanctioned residual).
  claim-only    — the same line grammar found ONLY in assistant prose
                  (message events): self_reported -> status
                  not_observed, NEVER promoted (ADR-0002 iron law). Prose
                  quoting a ledger line in chat is claim-only, never
                  file-landed (pinned counterexample).

CONFLICT LAW (owner ruling 4A): a claim and the ledger disagreeing are
rendered DUAL — both ship, graded; no cause attribution (4A doctrine).

Path provenance (design §2.1: derived from the superpowers SKILL.md
contract text, clause by clause; an UNLISTED path is NOT recognized —
「未列路徑＝不認」):
  .superpowers/sdd/            sandboxed-subagent-orchestration SKILL.md:
                               「workspace：mkdir -p <repo>/.superpowers/sdd」
  progress.md                  SKILL.md: 「ledger = progress.md（每輪完成/
                               裁決都追加一行，它是 compaction 後的唯一權威）」
  task-N-brief.md              SKILL.md: 「task-brief：…寫 task-N-brief.md」
  task-N-report.md             SKILL.md: 「report file 就是它的記憶」/
                               「re-review dispatch 的四個輸入路徑：brief
                               檔、report 檔（含 fix 追加）…」
  *review* / *diff* / *test*out*  SKILL.md review-package bullet:
                               「{ git log --oneline; git diff --stat;
                               git diff -U10 } > pkg.md」— the review /
                               diff / test-output package family.
"""
import hashlib
import re

__all__ = [
    "SDD_PLAN_ROOT", "SDD_CONTRACT_FILES", "SDD_CONTRACT_PATH_RE",
    "LEDGER_LINES", "FIX_ROUND_RE", "SDD_SCRIPTS", "WRITE_CHANNELS",
    "APPEND_CHANNELS",
    "TASK_N_RE", "PATH_TASK_N_RE", "EVIDENCE_STRENGTHS", "TASK_STATUS_LAW",
    "EVIDENCE_METHODOLOGIES", "CLAIMS",
    "digest", "contract_paths", "matched_ledger_lines", "matched_claims",
    "script_of_command", "script_task_n",
]

#: the three-tier strength vocabulary (design §1; the wire enum mirrors it)
EVIDENCE_STRENGTHS = ("mechanical", "file-landed", "claim-only")

#: per-task status law (design §1 + §4 all-A owner rulings): the task's
#: status is the STRONGEST carrier observed for it; a task with ONLY prose
#: claims is not_observed — self_reported NEVER promotes (ADR-0002).
TASK_STATUS_LAW = {"mechanical": "mechanical",
                   "file-landed": "file-landed",
                   "claim-only": "not_observed"}

#: root segment every contract path must contain (provenance above)
SDD_PLAN_ROOT = ".superpowers/sdd/"

#: the seam (design §2.3/§3 non-goal 3): methodologies whose evidence
#: grammar this module carries. The RunDetail wire derives sdd_evidence
#: ONLY for a run whose methodology resolves to one of these ids — a
#: non-superpowers run never pays the scan and the key stays ABSENT
#: (honest empty state; extension = one row here + its pin, v0.0.9+).
#: SINCE v0.0.10 M2 this constant is COMPATIBILITY ONLY: the wire seam
#: reads the profile table instead (contracts §20 — an id has an
#: evidence face exactly while a REGISTERED profile with a grammar
#: block claims it; argus/profiles/superpowers.py carries the
#: superpowers rows). SINCE v0.0.10 M7 (DEBT.md pool 1) the name is
#: DERIVED, not hand-maintained: the static frozenset row is retired
#: and attribute access answers from the LIVE profile table through
#: ``argus.profiles.grammar_profile_ids()`` — the ids of registered
#: profiles that carry a grammar block (註冊即出欄: register one and
#: it appears WITHOUT touching any hand list; unregister and it is
#: gone). Regression pin: tests/test_v010_m7_debt.py. Nothing on a
#: wire read path consults this name (it feeds the grammar_scoped
#: extension lane; superpowers itself stays identity_scoped per
#: §15/§18 — the derivation changes no gating behavior, byte-golden
#: proven in docs/evidence/v010-m7/).
def __getattr__(name):  # PEP 562 — derived-at-access compat face
    if name == "EVIDENCE_METHODOLOGIES":
        from . import profiles as _profiles  # leaf import, no cycle
        return _profiles.grammar_profile_ids()
    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}")

#: filename alternatives of the contract-path grammar, WITH provenance
#: (design §2.1). Their union compiles SDD_CONTRACT_PATH_RE; the rows are
#: pinned verbatim by tests/test_v0081_evidence.py.
SDD_CONTRACT_FILES = (
    {"file": r"progress\.md",
     "cite": "SKILL.md sandboxed-subagent-orchestration: the ledger is "
             "progress.md — one appended line per round, the sole "
             "post-compaction authority"},
    {"file": r"task-\d+-(brief|report)\.md",
     "cite": "SKILL.md: task-brief writes task-N-brief.md; the report "
             "file is the fixer's memory and a re-review input path"},
    {"file": r".*review.*",
     "cite": "SKILL.md review-package bullet: the reviewer package / "
             "review output lands in the plan workspace"},
    {"file": r".*diff.*",
     "cite": "SKILL.md review-package: 'git diff --stat BASE..HEAD; git "
             "diff -U10 BASE..HEAD' — the diff package body"},
    {"file": r".*test.*out.*",
     "cite": "SKILL.md gates discipline: gate command output recorded for "
             "the reviewers — test-output artifacts"},
)

#: the contract-path grammar — design §2.1 verbatim. A path SUBSTRING
#: test: absolute and relative forms both carry the `.superpowers/sdd/`
#: seam; normalization would lie about the bytes the source carried.
SDD_CONTRACT_PATH_RE = re.compile(
    r"\.superpowers/sdd/[^/]+/(?:"
    + "|".join(row["file"] for row in SDD_CONTRACT_FILES) + r")")

#: the 7 ledger-line kinds (design §2.1 「7 型，逐字規則＋反例釘」). Every
#: pattern applies LINE-WISE (re.search per physical line). 「認行形、
#: 不讀心」 — shape only, no verdict-content semantics (design §3). The
#: 7th row (identity header) is anchored: a leading markdown bullet /
#: bold decoration is tolerated BEFORE the '#'.
LEDGER_LINES = (
    {"kind": "task-complete",
     "pattern": re.compile(r"Task\s+\d+:\s*complete\b"),
     "cite": "the ledger completion row (this repo's v0.0.1 ledger: "
             "'- Task 1: complete (commits b7760d1..050f0fd, review "
             "clean).' — SKILL.md ledger bullet)"},
    {"kind": "fix-round",
     "pattern": re.compile(r"\bfix round\s+\d+/5\b"),
     "cite": "SDD bounded-close vocabulary (v0.0.2 ledger: 'Task 2: fix "
             "round 1/5 (1 addressed, 0 open).' — fix round R/5)"},
    {"kind": "ruling",
     "pattern": re.compile(r"Ruling:"),
     "cite": "controller/owner rulings land verbatim in the ledger (the "
             "colon form is the law; this repo's v0.0.8 ledger Ruling "
             "rows)"},
    {"kind": "parked",
     # ledger FORM only: "N parked" / "parked to|until|with ..." — the
     # English verb in prose ("I parked the car") declares nothing
     "pattern": re.compile(r"\d+\s+parked\b|\bparked\s+(?:to|until|with)\b"),
     "cite": "the parked item (v0.0.1 ledger: 'Task 3: complete (review "
             "clean, 1 parked).' / '4 Minor parked to final review' — "
             "deferred findings, owner wording 'note it, answer later')"},
    {"kind": "final-review",
     "pattern": re.compile(r"Final review:\s*self-review\b"),
     "cite": "the whole-branch final review carried by self-review "
             "(SKILL.md final-review / settlement bullet)"},
    {"kind": "minor-deferred",
     "pattern": re.compile(r"minor \(deferred\)"),
     "cite": "MINOR findings deferred in-ledger (v0.0.1 ledger: 'Task 2: "
             "minor (deferred): jsonl parse failures silent.')"},
    {"kind": "ledger-identity",
     "pattern": re.compile(r"^[#>*\s-]*#\s*SDD ledger\s+—\s+plan:"),
     "cite": "the identity header every SDD ledger opens with (this "
             "repo's archived ledgers, line 1: '# SDD ledger — plan: "
             "docs/superpowers/plans/2026-11-30-argus-v001.md' — the "
             "em-dash is verbatim contract text)"},
)

#: v0.0.9 K1 (rework): the fix-round ROUND-NUMBER capture — the SAME
#: line shape as the LEDGER_LINES fix-round row (shape equality pinned
#: 1:1 in tests/test_v009_k1_rework.py); group(1) is the OBSERVED round
#: number R of the bounded-close form 'Task N: fix round R/5', group(2)
#: the denominator. Grammar placement law (R15 extended): the regex is
#: a row of THIS table's plane, never re-declared downstream —
#: argus/rework.py reads the number here and re-parses NOTHING.
FIX_ROUND_RE = re.compile(r"\bfix round\s+(\d+)/(\d+)\b")

#: ---------------------------------------------------------------------
#: v0.0.8.1 T5 costume-closure knife (F-A1 + F-A2, owner ruling 12/06 —
#: seat-A final audit .superpowers/sdd-v0081/final-A.md): the command
#: plane must see the shell STRUCTURE of a command, not its raw bytes.
#: F-T1-R1 closed the SUBSTRING costume (the name merely quoted as an
#: argument); the hole that stayed open was the SEPARATOR costume: a
#: `;`/`&&`/`>>` typed INSIDE a quoted string or a heredoc body is agent
#: words wearing shell syntax (「agent 自己講的不算」), not syntax at all.
#: `_mask_shell_text` returns a same-LENGTH view of the command with
#: every depth-0 single/double-quoted region, every heredoc BODY, and
#: every word-start `#` COMMENT to end-of-line blanked to spaces (quote
#: chars, line structure, and mid-word `#` kept as syntax, so spans stay
#: aligned); script_of_command /
#: script_task_n / classify_append search THAT view. T5b (F-B5, 12/06)
#: added the comment channel: bash runs NOTHING after a word-start `#`,
#: so comment text is the third words-in-costume channel and declares
#: no badge. Genuine segment leads (`a; bash scripts/task-done 2`,
#: `true && task-done 2`) and genuine redirects are unmasked bytes and
#: keep matching verbatim; a path or name that only exists inside
#: quotes/heredoc prose declares NOTHING. Weird quoting degrades toward
#: under-declaration — the safe direction (design §1). R15-safe: this is
#: a pure byte view; the registry rows stay data. F-A3 was closed in the
#: SAME knife by owner ruling A (2026-12-06): a RED paired result makes
#: the write/append channels declare nothing — enforced at the pairing
#: carrier in steps.derive_sdd_evidence, not in this grammar (the grammar
#: stays context-free: it only says which bytes are syntax).
_HEREDOC_MARKER_RE = re.compile(r'''<<-?[ \t]*(["']?)([A-Za-z_]\w*)\1''')


def _mask_shell_text(command):
    """Pure, same-length quote/heredoc mask for the COMMAND PLANE ONLY
    (F-A1/F-A2). Blanks: depth-0 quoted regions (single: verbatim;
    double: honoring backslash escapes) and heredoc bodies up to and
    including their delimiter line, AND comment text: from any depth-0
    `#` at a word start (start of string or preceded by whitespace) to
    end of line (F-B5, T5b — bash executes NOTHING after a word-start
    `#`; a mid-word `#` like `a#b` is literal syntax, not a comment).
    Backslash-escaped chars outside
    quotes are blanked too (`\\;` is not a separator). Known
    simplifications, all UNDER-declaring: an unterminated quote blanks
    to end of string; multiple heredoc markers on one line take the
    first; `2<<file` captures `file` as a spurious heredoc delimiter —
    the effect is extra blanking (comment corrected per F-B6, same safe
    direction); a `<<` later on a comment line registers no marker
    because the comment blank already covers it."""
    chars = list(command)
    n = len(chars)
    markers = []
    i = 0
    while i < n:
        c = chars[i]
        if c == "\\":                       # escaped char: not syntax
            if i + 1 < n and chars[i + 1] != "\n":
                chars[i + 1] = " "
            i += 2
            continue
        if c in "'\"":
            j = i + 1
            while j < n and chars[j] != c:
                if c == '"' and chars[j] == "\\":
                    chars[j] = " "
                    if j + 1 < n and chars[j + 1] != "\n":
                        chars[j + 1] = " "
                    j += 2
                    continue
                chars[j] = " "              # quoted newlines blank too:
                j += 1                      # a region is words, not lines
            i = j + 1
            continue
        if c == "#" and (i == 0 or command[i - 1] in " \t\n;&|"):
            # F-B5 (T5b): a word-start `#` opens a COMMENT — bash runs
            # nothing to end of line, so comment text declares NOTHING
            # on the command plane. Mid-word `#` (`a#b`) stays syntax
            # (B-N3 control). `;`/`&`/`|` are word ends in bash too.
            j = i
            while j < n and chars[j] != "\n":
                chars[j] = " "
                j += 1
            i = j
            continue
        if (c == "<" and i + 1 < n and chars[i + 1] == "<"
                and not (i and chars[i - 1] == "<")):
            m = _HEREDOC_MARKER_RE.match(command, i)
            if m is not None:
                markers.append((m.end(), m.group(2), m.group(0)[2:3] == "-"))
                i = m.end()
            else:
                i += 2                      # <<< herestring etc.: not a body
            continue
        i += 1
    blanked_to = 0
    for start, delim, strip_tabs in markers:
        if start < blanked_to:
            continue                        # marker inside a masked body
        nl = command.find("\n", start)
        if nl == -1:
            continue
        pos = nl + 1
        while pos < n:
            end = command.find("\n", pos)
            last = end == -1
            end = n if last else end
            for k in range(pos, end):
                chars[k] = " "
            if command[pos:end].strip() == delim:
                break
            pos = end + 1
        blanked_to = pos
    return "".join(chars)


#: the 5-script registry (design §2.1: 「5 個 scripts/* 名」, R15 style —
#: the command grammar rows live HERE, not in the derivation). `pattern`
#: matches the STRUCTURED command string at the INVOCATION POSITION
#: (F-T1-R1, reviewer 12/06): command start or a shell segment separator
#: ([;&|]), an OPTIONAL interpreter lead (bash/sh/zsh/python/python3/
#: uv run), an OPTIONAL path prefix, then the exact script name (+
#: optional .sh) at a word boundary. The script name QUOTED inside
#: another command's arguments is agent words in costume (owner ruling
#: 12/05 evidence law) — `git commit -m 'task-done ...'`, `grep -rn
#: task-done .`, `cat scripts/task-done.sh` declare NO mechanical
#: evidence; under-declaration stays the safe direction (`make
#: task-done`, `bash -x scripts/task-done` do not match, accepted). The
#: pattern runs on the _mask_shell_text VIEW (F-A1, 12/06): a separator
#: that lives inside quotes or a heredoc body is not a segment lead. The
#: derivation feeds only _call_command's structured command, 不抽不猜.
_SCRIPT_LEAD = r"(?:^|[;&|]\s*)(?:(?:bash|sh|zsh|python3?|uv run)\s+)?"


def _invokes(name, sh):
    """Compile the F-T1-R1 invocation-position pattern for one registered
    script name (R15: the names themselves stay the rows; this builds
    only the shared position grammar around them)."""
    return re.compile(_SCRIPT_LEAD + r"(?:[\w./-]*/)?" + re.escape(name) +
                      (r"(?:\.sh)?" if sh else "") + r"\b")


SDD_SCRIPTS = (
    {"name": "task-done",
     "pattern": _invokes("task-done", sh=True),
     "task_arg": re.compile(r"task-done(?:\.sh)?\s+(?:--task[= ])?(\d+)"),
     "cite": "SKILL.md scripts bullet: task-done appends the Task N "
             "complete ledger line iff tests are green"},
    {"name": "task-brief",
     "pattern": _invokes("task-brief", sh=True),
     "task_arg": re.compile(r"task-brief(?:\.sh)?\s+(?:--task[= ])?(\d+)"),
     "cite": "SKILL.md scripts bullet: task-brief extracts task-N-brief."
             "md from the plan (binding directives land in a file)"},
    {"name": "task-start",
     "pattern": _invokes("task-start", sh=True),
     "task_arg": re.compile(r"task-start(?:\.sh)?\s+(?:--task[= ])?(\d+)"),
     "cite": "SKILL.md scripts bullet: task-start marks the ledger's "
             "dispatch row for Task N"},
    {"name": "review-package",
     "pattern": _invokes("review-package", sh=False),
     "task_arg": re.compile(r"review-package\s+(?:--task[= ])?(\d+)"),
     "cite": "SKILL.md review-package bullet: the diff package the "
             "reviewer reads (output never enters controller context)"},
    {"name": "sdd-workspace",
     "pattern": _invokes("sdd-workspace", sh=False),
     "task_arg": None,
     "cite": "SKILL.md workspace bullet: sdd-workspace creates "
             "mkdir -p <repo>/.superpowers/sdd (+ gitignore)"},
)

#: write-semantic tools and the arg keys that carry path / content on the
#: structured arguments (channel 1 of the file-landed law). Same table
#: face as artifacts_grammar.ARTIFACT_TOOLS plus the content keys; tools
#: OUTSIDE this table declare NOTHING (UNKNOWN iron rule). A row with an
#: empty path tuple is a DOCUMENTED NEGATIVE (write-adjacent, fileless):
#: execute_code goes through APPEND_CHANNELS as a command, its python
#: bytes never declare a write on their own (v0.0.7 anti-guessing law).
WRITE_CHANNELS = (
    {"tool": "write_file", "path_keys": ("path",),
     "content_keys": ("content",),
     "cite": "design §2.1 channel 1 (write-semantic tool events)"},
    {"tool": "patch", "path_keys": ("path",),
     "content_keys": ("new_string", "content"),
     "cite": "design §2.1 channel 1"},
    {"tool": "write", "path_keys": ("path", "file_path"),
     "content_keys": ("content",),
     "cite": "design §2.1 channel 1"},
    {"tool": "edit", "path_keys": ("path", "file_path"),
     "content_keys": ("new_string", "content"),
     "cite": "design §2.1 channel 1"},
    {"tool": "execute_code", "path_keys": (), "content_keys": (),
     "cite": "documented negative (v0.0.7 law): python bytes are not a "
             "write fact; only its embedded shell command, if any, "
             "reaches APPEND_CHANNELS"},
)

#: append-channel grammar (channel 2, controller ruling v0081-T1): a
#: command whose VERBATIM bytes append to a contract path — a `>>`
#: redirect (or `tee -a`) led by cat/tee/printf/echo in the same command
#: segment. `redirect` captures the target path; the ledger-line hits are
#: taken from the WHOLE command text (heredoc bodies land on their own
#: lines). Redirect to a NON-contract path declares nothing — the path
#: test runs against SDD_CONTRACT_PATH_RE, not this row.
APPEND_CHANNELS = (
    {"name": "redirect",
     "pattern": re.compile(
         r"(?:^|[;&|])\s*(?:cat|tee|printf|echo)\b[^<>|;]*?>>\s*"
         r"\"?'?([^\"'\s;&|]+)"),
     "cite": "controller ruling v0081-T1 (cat/tee/printf/echo >> "
             "path-grammar; the V-cycle ledger itself was appended this "
             "way — proof of channel reality)"},
    {"name": "tee-append",
     "pattern": re.compile(
         r"(?:^|[;&|])\s*tee\s+-a\s+\"?'?([^\"'\s;&|]+)"),
     "cite": "controller ruling v0081-T1 (tee -a is the same append "
             "face as >>, just piped)"},
)

#: task attribution inside a matched line ("Task N" verbatim law)
TASK_N_RE = re.compile(r"Task\s+(\d+)")

#: task attribution from a contract path (task-N-brief.md / -report.md)
PATH_TASK_N_RE = re.compile(r"task-(\d+)-(?:brief|report)\.md")


def digest(text):
    """The stable identity of a matched line: sha256 hex of the VERBATIM
    text (never an excerpt — two identical lines digest equal, which the
    dedup discipline uses; the full line itself always rides the wire)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def contract_paths(text):
    """Every contract-path occurrence in a VERBATIM text (heredoc command
    bytes, an args dict dumped to JSON, ...): the list of WHOLE matched
    paths in position order — [] when the text carries none. F-T1-R2:
    finditer/group(0), NOT findall (the union's (brief|report) capture
    group made findall return fragments like [''] / ['brief'])."""
    return ([m.group(0) for m in SDD_CONTRACT_PATH_RE.finditer(text)]
            if isinstance(text, str) else [])


def classify_append(command, contract_re=SDD_CONTRACT_PATH_RE):
    """One command string -> the APPEND_CHANNELS hit
    {channel, path} whose target matches the contract grammar, else None.
    FIRST hit wins (deterministic, seq-of-findall order); a redirect to a
    NON-contract path declares nothing and is NOT a hit. F-A2 (12/06):
    the patterns run on the _mask_shell_text view — a `>>` that lives
    inside a quoted string or a heredoc PROSE is words in costume, not
    a redirect. The captured path spans unmasked bytes only (the capture
    classes exclude quote chars), so the masked view yields the exact
    real path; a contract path written ONLY quoted (`echo x >> "$F"`)
    stops declaring — under-declaration, the pinned safe direction."""
    if not isinstance(command, str):
        return None
    view = _mask_shell_text(command)
    for row in APPEND_CHANNELS:
        m = row["pattern"].search(view)
        if m is not None and contract_re.search(m.group(1)):
            return {"channel": row["name"], "path": m.group(1)}
    return None


def matched_ledger_lines(text, lines=LEDGER_LINES):
    """Line-wise LEDGER_LINES scan of VERBATIM text: the list of
    {"kind", "text"} dicts in document order, one hit per (line, kind)
    (a line matching two kinds ships twice — kinds are orthogonal).
    Non-string -> [] (absence, never a guess)."""
    out = []
    if not isinstance(text, str):
        return out
    for line in text.splitlines():
        for row in lines:
            if row["pattern"].search(line):
                out.append({"kind": row["kind"], "text": line})
    return out


#: the CLAIM face (design §1 claim-only row + §3 non-goal 6: no chat NLP —
#: claim-only is the NEGATIVE judgment 「有宣稱無承載」). Completion-class
#: forms only: a bare word like "parked" in conversation is NOT a claim
#: (pinned counterexample); 「incomplete」 never matches (word boundary
#: law); no number, no claim.
CLAIMS = (
    {"kind": "task-complete",
     "pattern": re.compile(
         r"\bTask\s+(\d+)\s*[:\-]?\s*(?:is\s+|was\s+)?(?:done|complete"
         r"(?:d)?)\b"),
     "cite": "design §1 claim-only row: the completion CLAIM form agents "
             "make in prose ('Task 3 done', 'Task 2: complete'); graded "
             "against carriers by the derivation, never believed (ADR-0002)"},
)


def matched_claims(text, claims=CLAIMS):
    """Line-wise CLAIMS scan -> [{"kind", "text", "task_n"}] in document
    order; non-string -> []."""
    out = []
    if not isinstance(text, str):
        return out
    for line in text.splitlines():
        for row in claims:
            m = row["pattern"].search(line)
            if m:
                out.append({"kind": row["kind"], "text": line,
                            "task_n": int(m.group(1))})
    return out


def script_of_command(command, scripts=SDD_SCRIPTS):
    """A structured command -> the SDD_SCRIPTS row name it invokes, or
    None. Exact registered names only (R15: the derivation iterates,
    never names). F-A1 (12/06): the invocation-position test runs on
    the _mask_shell_text view — a segment lead that exists only inside
    a quoted string (`git commit -m 'fixed typo; task-done 5 ...'`) or
    a heredoc body is agent words in costume and declares NOTHING."""
    if not isinstance(command, str):
        return None
    view = _mask_shell_text(command)
    for row in scripts:
        if row["pattern"].search(view):
            return row["name"]
    return None


def script_task_n(command, name, scripts=SDD_SCRIPTS):
    """The Task N a script command names (owner ruling: evidence counts
    where it was WRITTEN/EXECUTED); None when the row has no task-arg
    grammar or the command carries no number — never a guessed 0. Runs
    on the same F-A1 masked view: a number visible only inside quoted
    costume bytes never leaks a task_n."""
    for row in scripts:
        if row["name"] != name:
            continue
        if row["task_arg"] is None or not isinstance(command, str):
            return None
        m = row["task_arg"].search(_mask_shell_text(command))
        return int(m.group(1)) if m else None
    return None
