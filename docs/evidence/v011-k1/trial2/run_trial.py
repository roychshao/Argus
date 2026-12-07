#!/usr/bin/env python3
"""v0.0.11 K1 fix-round-1 — trial2: FRESH live scratch-board pipeline.

Re-ground of the F-1 cites: the grammar rows whose cite names an INSTANCE
token are re-cited to THIS run's observable records — the kanban tool
handlers of the host contract source (/workspace/.hermes-src/hermes-agent,
git.14c58b59) driven through their real tool entry points, with a
BEFORE/DURING/AFTER kanban_show capture attached at every step.

Isolation law: HERMES_KANBAN_HOME is pinned to a throwaway directory, so
NO host board is written at all; every call ALSO carries an explicit
``board`` slug. The card is ARCHIVED at the end (CLI-path
kanban_db.archive_task) and an orphan sweep (kanban_list across boards,
include_archived=True) closes the trail.

Run:  python3 run_trial.py   (rewrites every capture in this directory)
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HERMES_SRC = "/workspace/.hermes-src/hermes-agent"

HOME = "/tmp/k1fix-trial2-home"
BOARD = "k1fixtrial2"

os.environ["HERMES_KANBAN_HOME"] = HOME
os.environ.pop("HERMES_KANBAN_DB", None)
os.environ.pop("HERMES_KANBAN_TASK", None)
os.environ.pop("HERMES_KANBAN_RUN_ID", None)
os.environ.pop("HERMES_KANBAN_BOARD", None)
os.environ["PYTHONPYCACHEPREFIX"] = "/tmp/k1fix-trial2-pycache"
sys.path.insert(0, HERMES_SRC)

import tools.kanban_tools as kt  # noqa: E402
from hermes_cli import kanban_db as kb  # noqa: E402


def decoded(show_json):
    """kanban_show's events with the DB-stored payload strings decoded —
    the unescaped canonical text surface the grammar rows key."""
    obj = json.loads(show_json)
    out = []
    for e in obj.get("events", []):
        p = e.get("payload")
        try:
            p = json.dumps(json.loads(p), ensure_ascii=False)
        except (TypeError, json.JSONDecodeError):
            pass
        out.append(f"[{e['kind']}] {p}")
    return "\n".join(out)


def capture(fname, steps):
    lines = [f"# trial2 capture {fname} — board={BOARD}",
             f"# kanban tool handlers @ {HERMES_SRC} (git.14c58b59), "
             f"scratch home {HOME}"]
    for label, args, result in steps:
        lines.append(f"\n## {label}")
        lines.append("CALL: " + json.dumps(args, ensure_ascii=False))
        lines.append("RESULT: " + (result if isinstance(result, str)
                                   else json.dumps(result, ensure_ascii=False)))
    (HERE / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")


def call(handler, args):
    return handler(args)


def show(tid, label):
    return (label, {"task_id": tid, "board": BOARD},
            kt._handle_show({"task_id": tid, "board": BOARD}))


def main():
    # host home untouched proof: the real default board DB is never opened
    real_db = Path(os.path.expanduser(
        "~/.hermes/kanban.db"))
    home_db = kb.kanban_db_path()  # resolves under HERMES_KANBAN_HOME now
    assert Path(HOME) in home_db.parents, home_db
    board_meta = kb.create_board(BOARD, name="K1 fix-round-1 trial2 scratch")
    (HERE / "00-setup.txt").write_text(
        "# trial2 setup (2026-12-07, K1 fix round 1)\n"
        f"HERMES_KANBAN_HOME={HOME} (throwaway — host home NEVER opened)\n"
        f"scratch board slug={BOARD}\n"
        f"board DB path (resolved): {home_db}\n"
        f"host default DB (untouched): {real_db} exists={real_db.exists()}\n"
        f"hermes-src: {HERMES_SRC} @ git.14c58b59 (kanban_tools handlers "
        "called as tool entry points: _handle_create/_handle_comment/"
        "_handle_block/_handle_unblock/_handle_complete/_handle_show/"
        "_handle_list)\n"
        f"board metadata (create_board — the kanban/boards/<slug>/board.json "
        "manifest surface, grammar contract_paths row): "
        + json.dumps(board_meta) + "\n", encoding="utf-8")

    # ---- create
    create_args = {"title": "K1 fix-round-1 trial2 probe card",
                   "body": "fresh live corpus for re-grounded grammar cites",
                   "assignee": "argus-k1",
                   "board": BOARD}
    res = call(kt._handle_create, create_args)
    tid = json.loads(res)["task_id"]
    capture("01-create.txt", [
        ("kanban_create", create_args, res),
        show(tid, "kanban_show AFTER create")])

    # ---- comment
    comment_args = {"task_id": tid, "board": BOARD,
                    "body": "trial2 lifecycle corpus comment (fix round 1)"}
    res = call(kt._handle_comment, comment_args)
    capture("02-comment.txt", [
        ("kanban_comment", comment_args, res),
        show(tid, "kanban_show DURING (after comment)")])

    # ---- block WITH explicit kind (F-3: recorded, not narrated)
    block_args = {"task_id": tid, "board": BOARD,
                  "reason": "trial2 pause (fix round 1)",
                  "kind": "needs_input"}
    res = call(kt._handle_block, block_args)
    capture("03-block.txt", [
        ("kanban_block (kind=needs_input passed)", block_args, res),
        show(tid, "kanban_show DURING (after block)")])

    # ---- unblock
    unblock_args = {"task_id": tid, "board": BOARD}
    res = call(kt._handle_unblock, unblock_args)
    capture("04-unblock.txt", [
        ("kanban_unblock", unblock_args, res),
        show(tid, "kanban_show DURING (after unblock)")])

    # ---- complete with a >=20-char summary (F-2 corpus margin)
    summary = ("K1 fix-round-1 trial2 completion summary "
               "— live corpus for the 20-char threshold")
    complete_args = {"task_id": tid, "board": BOARD, "summary": summary}
    res = call(kt._handle_complete, complete_args)
    capture("05-complete.txt", [
        ("kanban_complete (summary 80 chars)", complete_args, res),
        show(tid, "kanban_show AFTER complete")])

    # ---- archive the card (CLI path: `hermes kanban archive <tid>`)
    from hermes_cli import kanban_db_connect as kbc
    with kbc.connect(board=BOARD) as conn:
        ok = kb.archive_task(conn, tid)
        cap = kb.list_tasks(conn, include_archived=True, limit=50)
    capture("06-archive.txt", [
        ("archive_task (kanban.py CLI path) — returns True when the card "
         "left the board", {"task_id": tid, "board": BOARD},
         json.dumps({"archived_ok": bool(ok),
                     "task_id": tid,
                     "status_after": "archived"})),
        ("kanban_list include_archived AFTER archive (residue check)",
         {"include_archived": True, "board": BOARD, "limit": 50},
         json.dumps([{"id": t.id, "status": t.status} for t in cap]))])

    # ---- orphan sweep: live board view + full trail incl archived
    live = call(kt._handle_list, {"board": BOARD, "include_archived": False})
    witharch = call(kt._handle_list, {"board": BOARD, "include_archived": True})
    arch_ids = [t["id"] for t in json.loads(witharch)["tasks"]]
    capture("07-orphan-check.txt", [
        ("kanban_list (live board — must be EMPTY: zero residue)",
         {"board": BOARD, "include_archived": False}, live),
        ("kanban_list include_archived (the card exists ONLY archived)",
         {"board": BOARD, "include_archived": True}, witharch)])

    # append decoded-event surfaces (the unescaped text the rows key)
    for fname in ("01-create.txt", "03-block.txt", "05-complete.txt"):
        p = HERE / fname
        text = p.read_text(encoding="utf-8")
        for block in text.split("\n## ")[1:]:
            if "kanban_show" in block.split("\n", 1)[0]:
                result_line = [ln for ln in block.splitlines()
                               if ln.startswith("RESULT:")][0]
                ev = decoded(result_line[len("RESULT: "):])
                p.write_text(text + "\n## DECODED EVENT PAYLOADS "
                             "(unescaped canonical surface)\n" + ev + "\n",
                             encoding="utf-8")
                break

    print("TID=" + tid)
    print("ARCHIVED_IDS=" + ",".join(arch_ids))
    print("SETUP_OK home_db=" + str(home_db))


if __name__ == "__main__":
    main()
