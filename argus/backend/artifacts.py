"""Query-time artifact derivation (the derivation
faces): the worker + run-level artifact faces over the capture side
tables (artifact_obs + artifact_content).

THE DERIVATION LAW: nothing interpretive is stored — no diff, no
change-type, no net-state is persisted; the faces are derived AT QUERY
TIME over the capture observations (the raw planes stay raw; the
collector's facts are the only stored truth).

The laws carried (binding):
- the files ride ordered by first-observation seq, sorted EXPLICITLY here (never by
  row order; the seq is UNIQUE per run, so (seq, path) is a total
  order and within a path (seq, event_id) orders the observations).
- the flag columns (pre_existed/exists/is_text/truncated) read
  back as 0/1 ints from storage — ``ArtifactFile.is_text`` /
  ``.truncated`` are JSON bools, COERCED 0/1 -> bool at this layer.
- net-absent: per path the LAST observation wins. A retraction
  row {pre_existed: false, exists: false} (written-then-deleted, the
  retraction carrier) is NET-ABSENT -> the path NEVER appears
  in the face. The raw events remain the
  fact stream — the face is not.
- EVIDENCE LAW: main-agent attribution = canonical events WITHOUT
  trace.worker_id (a fact the source stated); a worker face filters to
  events WITH trace.worker_id == worker_id. Attribution is NEVER
  inferred from goal prose / spawn order / temporal proximity / a
  shared run id.
- ABSENCE LAW: content/diff ride ONLY when honestly derivable (the
  gate: is_text AND NOT truncated); a binary or truncated capture
  carries no content and no diff; a path whose pre-state was never
  captured diffs from nothing rather than a fabricated empty side;
  net-absent paths never appear. Never a placeholder, never a
  fabricated 0 or null.

The net-state matrix on the NET (last) observation:
  !pre_existed && exists      -> "added"    (diff: empty -> content)
  pre_existed && exists       -> "modified" (diff: first-seen original
                                  -> last final — CUMULATIVE, the
                                  GitHub-PR style)
  pre_existed && !exists      -> "deleted"  (diff: content -> empty;
                                  content = the PRE-DELETION version)
  !pre_existed && !exists     -> NET-ABSENT (hidden)
"""
import difflib
import re

__all__ = ["derive_artifacts", "derive_stage_groups"]

# The unified-diff hunk header. difflib emits "@@ -a,b +c,d @@" but
# OMITS the ",count" when the count is 1 (GNU convention: "@@ -1 +1
# @@"), while ",0" is explicit (a pure-add hunk anchors "@@ -0,0").
_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def derive_artifacts(store, run_id: str, worker_id: str | None) -> dict:
    """GET face for one run's (worker_id None == the MAIN agent) or
    one worker's derived artifact files — {"files": [ArtifactFile,
    ...]} ordered by first-observation seq (explicit sort).

    ``worker_id`` None selects the RUN face: the observations whose
    canonical event carries NO trace.worker_id (the evidence law). A
    non-empty ``worker_id`` selects the WORKER face: the observations
    whose canonical event carries trace.worker_id == worker_id. The
    two faces are disjoint by construction — a worker's files never
    surface on the run face and vice versa.

    An observation whose carrying event is absent from the canonical
    plane attributes to NOTHING (honest skip — never a guess). A run
    with no observations reads the honest empty {"files": []} (the
    absence law — never an error, never a placeholder)."""
    obs_rows = store.artifact_obs_for_run(run_id)
    if not obs_rows:
        return {"files": []}
    # The join that supplies BOTH the ordering key (the event seq)
    # and the attribution fact (trace.worker_id — the evidence
    # law). Point reads per DISTINCT event: bounded by the run's own
    # observation rows, no whole-run sweep.
    events: dict[str, tuple[int, str | None]] = {}
    for row in obs_rows:
        eid = row["event_id"]
        if eid in events:
            continue
        ev = store.get_canonical(eid)
        if ev is None:
            continue  # the carrying event is gone — the row
            # attributes to nothing (honest absence, never a guess)
        events[eid] = (ev["seq"], (ev.get("trace") or {}).get("worker_id"))
    # The attribution filter (the evidence law — the trace fact ONLY).
    kept = []
    for row in obs_rows:
        info = events.get(row["event_id"])
        if info is None:
            continue
        seq, wid = info
        if worker_id is None:
            if wid:
                continue  # a stated worker_id — NOT the main face
        elif wid != worker_id:
            continue
        kept.append((seq, row["event_id"], row))
    # Group by path; order the observations EXPLICITLY by (seq,
    # event_id) — never rely on the (unordered) row order.
    by_path: dict[str, list] = {}
    for seq, eid, row in kept:
        by_path.setdefault(row["path"], []).append((seq, eid, row))
    ordered = []
    for path, obs in by_path.items():
        obs.sort(key=lambda t: (t[0], t[1]))
        ordered.append((obs[0][0], path, obs))
    # The face order: by first-observation seq, tie-broken by
    # path (the seq is UNIQUE per run — same seq == same event; two
    # paths can share it, so the tie-break makes the order total).
    ordered.sort(key=lambda t: (t[0], t[1]))
    files = []
    for _first_seq, path, obs in ordered:
        f = _derive_file(store, path, obs)
        if f is not None:
            files.append(f)
    return {"files": files}


def derive_stage_groups(
    store, run_id: str, stage_names_by_worker: dict[str, list[str]],
) -> list[dict] | None:
    """The run's artifact files GROUPED BY THE WORKER THAT TOUCHED THEM —
    one group per emitting ``trace.worker_id`` (the empty string / None
    group is the MAIN agent), each labelled with the stage names that
    worker STATED (``worker_phase_facts`` — the same resolution the chip
    carrier uses, so a label is never guessed).

    The grouping is the EVIDENCE LAW applied one level up: attribution
    rides the explicit trace fact, never an inference. A group's ``files``
    are that group's OWN face (``derive_artifacts`` per worker), so the
    groups are disjoint + each file keeps its net-state derivation.

    ORDER: the main group first, then the worker groups by their
    first-observation seq (the same total order the flat face uses).

    ABSENCE LAW: ``None`` when NO worker group carries files — the run
    face's own ``files`` already carries the main agent's, so a stages
    carrier only rides when a WORKER touched files (never an empty
    carrier, never a group of one).
    """
    obs_rows = store.artifact_obs_for_run(run_id)
    if not obs_rows:
        return None
    # The attribution join: (seq, worker_id) per distinct event — the
    # same point-read discipline derive_artifacts uses (bounded by the
    # run's own observation rows, no whole-run sweep).
    events: dict[str, tuple[int, str | None]] = {}
    for row in obs_rows:
        eid = row["event_id"]
        if eid in events:
            continue
        ev = store.get_canonical(eid)
        if ev is None:
            continue
        events[eid] = (ev["seq"], (ev.get("trace") or {}).get("worker_id"))
    # Group by worker key ("" == the main agent). Track each group's
    # first seq (the ordering key) + whether it carries any observation.
    first_seq: dict[str, int] = {}
    for row in obs_rows:
        info = events.get(row["event_id"])
        if info is None:
            continue
        seq, wid = info
        key = wid or ""
        if key not in first_seq or seq < first_seq[key]:
            first_seq[key] = seq
    if not any(k for k in first_seq):
        return None  # no worker group at all -> no stages carrier
    groups: list[dict] = []
    # main first, then workers by first-observation seq.
    for key in sorted(first_seq, key=lambda k: (k != "", first_seq[k])):
        wid = key or None
        face = derive_artifacts(store, run_id, wid)
        gfiles = face["files"]
        if not gfiles:
            continue  # net-absent group -> never an empty carrier
        groups.append({
            "worker_id": wid,
            "stage_names": list(stage_names_by_worker.get(key, ())),
            "files": gfiles,
        })
    return groups or None

def _derive_file(store, path: str, obs: list) -> dict | None:
    """One path's net-state file face — or None when NET-ABSENT (the
    retraction row: written-then-deleted stays hidden).

    ``obs`` is the path's attributed observations, ordered by (seq,
    event_id) ascending; the LAST one wins the net state and the
    FIRST one seeds the cumulative diff's old side."""
    first_row = obs[0][2]
    last_row = obs[-1][2]
    pre_existed = bool(last_row["pre_existed"])
    exists = bool(last_row["exists"])
    # The stored 0/1 ints coerce to real bools at THIS layer —
    # the wire carries JSON bools, never 1/0.
    is_text = bool(last_row["is_text"])
    truncated = bool(last_row["truncated"])
    # The net-state matrix on the NET (last) observation.
    if not pre_existed and not exists:
        return None  # net-absent — hidden (the raw events stay raw)
    if pre_existed and exists:
        change_type = "modified"
    elif exists:
        change_type = "added"
    else:
        change_type = "deleted"
    # The cumulative diff sides (honest-unknown rules):
    # - added: old = "" (the design matrix: empty -> content — the
    #   file did not exist; "" is the TRUE pre-state, not a
    #   placeholder).
    # - modified: old = the FIRST-seen original — the first
    #   observation's original side WHEN captured; "" when the first
    #   observation says the file did not exist yet (created during
    #   the run — the cumulative view starts from nothing); UNKNOWN
    #   (None) when the file existed but its pre-state was never
    #   captured (binary / over-cap) — then NO diff (never fabricate
    #   an empty pre-state for a file that existed).
    # - deleted: old = the PRE-DELETION content (the deletion
    #   observation carries the last-known content as its original
    #   side); new = "" (the design matrix: content -> empty).
    sides_first = store.artifact_content_for(first_row["event_id"], path)
    sides_last = store.artifact_content_for(last_row["event_id"], path)
    if change_type == "added":
        old = ""
    elif change_type == "modified":
        if "original" in sides_first:
            old = sides_first["original"]
        elif not bool(first_row["pre_existed"]):
            old = ""
        else:
            old = None  # pre-state never captured — unknown
    else:  # deleted
        old = sides_last.get("original")  # pre-deletion content
    new = "" if change_type == "deleted" else sides_last.get("final")
    # The content/diff gate (the brief's rule): content present iff
    # is_text AND NOT truncated — final for added/modified, the
    # pre-deletion version for deleted; the diff is ABSENT for
    # binary/truncated (honest).
    showable = is_text and not truncated
    content = None
    if showable:
        content = old if change_type == "deleted" else new
    diff = None
    if showable and old is not None and new is not None:
        diff = _hunks(old, new)
    # Stats derived from the diff rows (the brief: "Stats derived");
    # with no diff the shape's int floor is 0 (the flags carry the
    # honesty — the frontend renders the binary/truncated note).
    added = removed = 0
    if diff is not None:
        for h in diff:
            for r in h["rows"]:
                if r["kind"] == "add":
                    added += 1
                elif r["kind"] == "del":
                    removed += 1
    f = {"path": path, "change_type": change_type, "added": added,
         "removed": removed, "is_text": is_text, "truncated": truncated}
    # The absence law: diff/content ride ONLY when present — never a
    # None value, never an empty placeholder.
    if diff is not None:
        f["diff"] = diff
    if content is not None:
        f["content"] = content
    return f


def _hunks(old: str, new: str) -> list[dict]:
    """The unified-diff hunks — difflib at query time (nothing
    diff-shaped is stored). Each row carries the per-side line
    numbers (old_ln null on adds, new_ln null on dels); the ---/+++
    file headers ride nothing. difflib emits a replace block's dels
    before its adds — the parser mirrors the tool's output verbatim."""
    hunks = []
    cur = None
    old_ln = new_ln = 0
    for line in difflib.unified_diff(old.splitlines(), new.splitlines(),
                                     lineterm=""):
        if not line:
            continue
        if line.startswith("@@"):
            m = _HUNK_HEADER_RE.match(line)
            if m is None:
                continue
            cur = {"old_start": int(m.group(1)),
                   "old_lines": int(m.group(2)) if m.group(2) else 1,
                   "new_start": int(m.group(3)),
                   "new_lines": int(m.group(4)) if m.group(4) else 1,
                   "rows": []}
            hunks.append(cur)
            old_ln = cur["old_start"]
            new_ln = cur["new_start"]
            continue
        if cur is None:
            continue  # the ---/+++ headers (before the first hunk)
        marker = line[0]
        if marker == " ":
            kind = "ctx"
        elif marker == "-":
            kind = "del"
        elif marker == "+":
            kind = "add"
        else:
            continue  # never happens (the row prefixes are fixed)
        row = {"kind": kind, "old_ln": None, "new_ln": None,
               "text": line[1:]}
        if kind in ("ctx", "del"):
            row["old_ln"] = old_ln
            old_ln += 1
        if kind in ("ctx", "add"):
            row["new_ln"] = new_ln
            new_ln += 1
        cur["rows"].append(row)
    return hunks
