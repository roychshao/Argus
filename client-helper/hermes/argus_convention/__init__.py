"""argus-convention — Hermes-only client helper plugin (2026-12-19).

``register(ctx)`` is re-exported here at PACKAGE level (the native-plugin
guide: register only in a submodule is a load-time ImportError no import
test of your own catches). Registers ONE cache-safe system prompt section
— a STATIC string by contract design: the host renders the section once
per new session, freezes it on compression, and does not re-read plugin
state on resume, so a dynamic callback could never react to a
mid-session import anyway. Opt-in install into the client's
$HERMES_HOME (plugins/argus-convention/); the collector stays the only
observer.
"""

SECTION_ID = "argus.convention"
MAX_CHARS = 1500  # host cap is 4000/section; keep headroom

CONVENTION_TEXT = """\
Argus convention (this client runs Argus):
1. START: before writing code, forge a TOML profile, then run
   `argus validate-profile <f>` and `argus import-profile <absolute-path>`
   (skill: argus-profile-forge).
2. STAGE: work happens on declared nodes. When you (or a subagent you
   dispatch) start work on a node, run `argus mark-stage <node-id>` — exact
   spelling. Main agent: name each dispatched subagent's node id in its
   dispatch context. If a dispatched subagent's task is itself a sequence of
   ordered steps, forge an inner profile (standard TOML) into the profiles
   dir, validate it, and name its absolute path in that dispatch context —
   the worker imports it at start. Single-action workers: skip. This lights
   the node + lands a worker chip on the DAG.
3. BOUNDARY: at each phase boundary, for every check the finished node's
   done_when rests on, run `argus mark-gate <check-id>` as a real terminal
   tool call — exact spelling, one per check (skill: argus-progress-mark).
4. ENDS: the FIRST and LAST nodes count as much as the middle ones — at
   workflow end, mark the last node's checks. In a fix loop never mark-gate
   per failed iteration: use `argus mark-iteration <check-id>` after each
   failed run; mark-gate only when you witness the boundary.
Details & check-id syntax: the argus-progress-mark / argus-profile-forge skills.
"""


def register(ctx):
    """Hermes plugin entry point — registers the one convention section."""
    ctx.register_system_prompt_section(
        SECTION_ID, CONVENTION_TEXT,
        position="after_memory", max_chars=MAX_CHARS,
    )


__all__ = ["register", "SECTION_ID", "MAX_CHARS", "CONVENTION_TEXT"]
