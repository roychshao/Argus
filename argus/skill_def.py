"""Argus v0.0.11 A1 — skill_def READ plane (plan §1-A1; schema-spec §1/§7/§8).

The profile-agnostic skill-load scan face: skill_view tool_call/tool_result
event pairs detected by CLOSED-SET FIELD EQUALITY (``payload.name ==
"skill_view"``), zero regex, zero fingerprints, zero profile queries
(rev2 §4.1 amendment, verbatim: the registered-methodology gate stays
parallel and untouched — this face is born BESIDE it, never removes it;
the legacy rail is frozen per BASE B.1 / Q-P2).

Field semantics live in ONE place only — the schema spec (A0):
``docs/superpowers/plans/2026-12-08-argus-schema-spec.md`` §1 (row shape),
§7 ([skill] declared section), §8 (wire presence law). This module is an
implementer, NOT a second definition point (§9 schema-drift discipline:
never restate the law text here — cite section numbers only).

Law anchors (cite-only, no restatement):
  * presence/absence law (§8): a run with NO skill carrier (no load rows,
    no declared rows) ships NO ``skill_contracts`` key — never null, never
    an empty array (iron law 2).
  * sha-pin (§1 contract_sha256): computed over the RAW-PLANE face reached
    through the existing ``raw://<dataset_id>/<event_id>`` one hop
    (BASE §C.3; §Full-Text mirror law) — never over the canonical
    excerpts. The collector live arm persists the received canonical
    event as its own raw twin (argus/backend/ingest.py — probe
    docs/evidence/v011-a1/: the raw twin's ``text_excerpt`` face carries
    the mapper's 400-char cap), so on that arm the pin is honestly a sha
    of the truncated raw face; the sub-finding is REGISTERED in the A1
    report (live-arm full-text carrier amendment = contract event, out of
    this knife's authority: events.py closed payload fields, R-G wire key
    law and the openapi file-hash sentinel are all untouched here).
  * three-state law (§1 end-rules + BASE §C.4): Declared / Detected /
    Verified each ride their own column, never computed from each other
    in derive code (source-scan pin in tests/test_v011_skilldef.py).
  * steps_status (spec §1, F-2 line): the A1 time state for any loaded or
    declared skill is ``not_observed`` — display state, never a negative
    verdict. (F-A2-R3 note correction, A3: the class-(i)/(ii)/(iii)
    extractor NOW EXISTS as argus/skill_parser.py (A2, per Z-C V4) and is
    wired by the A3 read face (deviations/windows); this module keeps
    its own row shape frozen — the contract-aware steps_status face
    rides the Z-R flip, not this file.)

DARK FLAG (§8, plan §0-2 / LIMIT-4): ``SKILL_CONTRACTS_WIRE`` is
module-level and defaults to False. With it off, ``run_detail`` may CALL
this face (derive layer only, plan §3-A1 "golden 不驚動 How") but the
wire serializer NEVER attaches ``skill_contracts`` — the key is absent
from every response, the golden famA/famC payloads stay byte-identical,
and no RE-PIN happens in this knife (翻旗 = future knife Z-R).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import tomllib
from pathlib import Path

__all__ = ["SKILL_VIEW", "SKILL_CONTRACTS_WIRE", "SKILL_CONTRACTS_KEY",
           "FULL_TEXT_CARRIER_TOOLS", "CARRIER_FIDELITY", "is_full_text_carrier",
           "load_rows", "merge_declared", "result_text_from_raw",
           "load_skill_declared", "skill_declared_with_warning",
           "skill_declared_for_events"]

#: the closed-set criterion value (schema-spec §1 detected_via row; rev2
#: §4.1: field EQUALITY against this single literal — no pattern, no
#: profile lookup).
SKILL_VIEW = "skill_view"

#: Z-CAR B1 (plan 2026-12-09 §3 B1) — the tool-kind FULL-TEXT data-fidelity
#: rule, ONE shared literal so the two writer arms never fork. Both
#: write points (collector/mapper.py _post_tool_call,
#: argus/backend/normalizers/hermes.py role_tool branch) consult
#: ``is_full_text_carrier`` and emit the result text AS-IS (no ``_norm``,
#: no cap slice); every OTHER tool kind keeps the 400-cap path byte-for-
#: byte. The read plane is zero-touch: skill_def / windows / deviations
#: keep reading whatever face the raw hop holds — the full-text face is
#: what the raw:// hop already guarantees (semantic-pipeline §4 full-text
#: law), which is exactly what B1 restores on the live arm.
FULL_TEXT_CARRIER_TOOLS = frozenset({SKILL_VIEW})

#: Z-CAR B1 fidelity/epoch register (plan §7.1 minimal form): raw faces
#: from runs emitted BEFORE the amendment deployment carry the 400-excerpt
#: truncated face (sha over the truncated view); from the deployment epoch
#: on, the skill_view carrier face is by construction the verbatim full
#: text. The two grades are shape-indistinguishable ON THE ROW — the
#: discriminator is deployment metadata (collector version / the existing
#: ``telemetry_schema_version`` mirror), never a new wire key (events.py
#: closed field set stays frozen; no retro-flip law: a window keeps the
#: contract of ITS OWN load sha, windows.py retro-eval guard).
CARRIER_FIDELITY = {
    "epoch": "v0.0.11-zcar",                     # deployment marker
    "grades": {"full-verbatim": frozenset({SKILL_VIEW}),
               "excerpt-400": "all other tool kinds, both eras"},
    "pre_epoch_discriminator": "telemetry_schema_version (metadata mirror)",
}


def is_full_text_carrier(tool_name) -> bool:
    """The writer-side closed-set equality predicate (single fact source —
    same literal as the read-side ``_is_skill_view_call``, skill_def.py:79;
    zero regex, zero profile query, zero fingerprints)."""
    return tool_name in FULL_TEXT_CARRIER_TOOLS

#: the RunDetail optional read key (schema-spec §8; staged openapi shape =
#: spec 附錄 A — NOT applied to contracts/argus.openapi.yaml by this knife
#: (owner option (a) 12/08: file-hash sentinel zero-touch)).
SKILL_CONTRACTS_KEY = "skill_contracts"

#: wire-presence flag, dark by default (schema-spec §8 / plan §0-2).
#: Flipping it = the separate, owner-approved knife Z-R; tests may set it
#: in-process ONLY to prove the shape of the lit face.
SKILL_CONTRACTS_WIRE = False


def _is_skill_view_call(ev: dict) -> bool:
    """Closed-set equality on the canonical tool_call payload name.
    ``ev`` is a plain canonical event dict; nothing else is consulted."""
    return (ev.get("kind") == "tool_call"
            and isinstance(ev.get("payload"), dict)
            and ev["payload"].get("name") == SKILL_VIEW)


def _skill_id_from_args(args_excerpt):
    """The load's skill_id, FIELD SHAPING ONLY (rev2 §4.1: ``ns:slug``
    splits at the FIRST colon as the skill_of law mirror, steps.py:90-94
    discipline; a bare slug stays as-is — the colon cut is never an
    identity claim beyond the column). Returns None when the column
    cannot root a skill id (never fabricated — iron law 2).

    The args face consulted here is the canonical ``args_excerpt`` (the
    pair's name lives in it; skill_view args are short by nature —
    schema-spec §7 effect-law keeps declared entries names, not payloads).
    """
    if isinstance(args_excerpt, str) and args_excerpt:
        try:
            args_excerpt = json.loads(args_excerpt)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
    if isinstance(args_excerpt, dict):
        raw = args_excerpt.get("name")
        if isinstance(raw, str) and raw:
            return raw.split(":", 1)[1] if ":" in raw else raw
    return None


def result_text_from_raw(raw_payload):
    """The tool_result text FACE of one raw twin, arm-symmetric (schema-spec
    §1 contract_sha256 row: the sha rides the raw:// hop, never the
    canonical read path). Both twin shapes are recognised mechanically by
    structure, never by methodology vocabulary:

      * importer / native twin  -> the message row's ``content`` field;
      * collector door twin     -> the received canonical event's
        ``payload.text_excerpt`` (the persisted raw face — see module
        docstring for the registered truncation sub-finding).

    Returns None when no text face exists (orphan canonical — honest
    absence, the row keeps no sha rather than an invented one).
    """
    if not isinstance(raw_payload, dict):
        return None
    inner = raw_payload.get("payload")
    if isinstance(inner, dict):                 # canonical-shaped twin
        text = inner.get("text_excerpt")
    else:                                       # native-shaped twin
        text = raw_payload.get("content")
    if isinstance(text, str) and text:
        return text
    return None


def load_rows(events, raw_text_by_event):
    """Derive the per-load Detected rows of ONE run (schema-spec §1
    「逐載入列」: every skill_view load is its own row, load order = seq
    order). Pure over data: canonical event list (any order) plus the
    caller's ONE raw sweep {event_id: raw-twin JSON text} (zero second raw
    read — the review red-flag law shared with _steps_projection).

    Pairing follows the existing name-FIFO discipline (_pair_tool_calls,
    query.py:619-646): within one worker stream, a tool_result answers the
    OLDEST unanswered tool_call of the SAME payload name; pairing never
    crosses worker streams. Unanswered loads keep no sha (honest absence).
    """
    evs = sorted(events, key=lambda e: e.get("seq", 0))
    streams: dict[str, list] = {}
    root = str(evs[0]["trace"]["run_id"]) if evs else ""
    for ev in evs:
        wid = str((ev.get("trace") or {}).get("worker_id") or root)
        streams.setdefault(wid, []).append(ev)

    rows: list[dict] = []
    for wid in sorted(streams, key=lambda w: streams[w][0].get("seq", 0)):
        pending: dict[str, list[dict]] = {}     # skill_view calls awaiting a result
        for ev in streams[wid]:
            if _is_skill_view_call(ev):
                pending.setdefault(SKILL_VIEW, []).append(ev)
            elif (ev.get("kind") == "tool_result"
                    and isinstance(ev.get("payload"), dict)
                    and ev["payload"].get("name") == SKILL_VIEW):
                queue = pending.get(SKILL_VIEW)
                if not queue:
                    continue                    # result without a call: no fact
                call = queue.pop(0)
                rows.append(_load_row(call, ev, raw_text_by_event))
        for call in pending.get(SKILL_VIEW, []):    # unanswered loads
            rows.append(_load_row(call, None, raw_text_by_event))
    return sorted(rows, key=lambda r: r["_seq"])


def _load_row(call, result, raw_text_by_event) -> dict:
    """One detected-load row, schema-spec §1 field names ONLY (the staged
    附錄 A shape is additionalProperties:false — provenance stays in the
    derive layer, verifiable through the raw hop, never a wire key)."""
    row: dict = {
        "declared_via": "absent",
        "detected_via": "event",
        # A1 time state: no class-(i)/(ii)/(iii) extractor exists yet (A2
        # owns it) — display state, spec §1 steps_status row (F-2 cite).
        "steps_status": "not_observed",
    }
    skill_id = _skill_id_from_args(
        (call.get("payload") or {}).get("args_excerpt"))
    if skill_id is not None:
        row["skill_id"] = skill_id
    if result is not None:
        text = result_text_from_raw_text(
            raw_text_by_event.get(result["event_id"]))
        if text is not None:
            row["contract_sha256"] = hashlib.sha256(
                text.encode("utf-8")).hexdigest()
    row["_seq"] = call.get("seq", 0)            # derive-local ordering key
    row["_provenance"] = {                       # derive-local (never wire)
        "call_event_id": call["event_id"],
        "result_event_id": (result or {}).get("event_id"),
        "raw_ref": ((result or call).get("source") or {}).get("raw_ref"),
    }
    return row


def result_text_from_raw_text(twin_json):
    """Same law as result_text_from_raw but over the sweep's json text.
    Parsing is structural; a twin that is neither shape yields None."""
    if not isinstance(twin_json, str) or not twin_json:
        return None
    try:
        payload = json.loads(twin_json)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return result_text_from_raw(payload)


def merge_declared(rows, declared_ids):
    """Declared ∪ Detected merge into final wire rows (schema-spec §1
    declared_via row + §7 效力界/共存律: declared fixes contract EXISTENCE
    only, never step occurrences; ``declared_via=present ∧ detected_via=
    not_observed`` is a compliant pair — TC-3; and the reverse — a loaded
    skill that IS also declared — flips declared_via on its load rows, it
    never duplicates the row).

    ``declared_ids``: iterable of skill names declared for this run's
    dataset(s) via the [skill] section (dataset granularity ONLY —
    run-level subdivision is TBD-4, blocked-on-carrier, spec §7).
    Returns [] when there is no carrier at all: the CALLER then omits the
    wire key entirely (§8 absence law — this list is never serialized
    empty).
    """
    declared_ids = {s for s in (declared_ids or ()) if isinstance(s, str) and s}
    out: list[dict] = []
    seen: set[str] = set()
    for row in rows:
        row = dict(row)
        sid = row.get("skill_id")
        if sid in declared_ids:
            row["declared_via"] = "present"
        if sid:
            seen.add(sid)
        out.append(row)
    for sid in sorted(declared_ids - seen):
        out.append({
            "skill_id": sid,
            "declared_via": "present",
            "detected_via": "not_observed",
            "steps_status": "not_observed",
            "_seq": 10 ** 18,                   # declared-only rows tail
            "_provenance": {"declared_ref": "config://declared"},
        })
    return sorted(out, key=lambda r: r["_seq"])


def wire_rows(rows) -> list[dict]:
    """Strip derive-local keys into the closed wire shape (spec 附錄 A:
    additionalProperties:false). Kept separate from merge so the flag-off
    derive can still inspect provenance (tests, A3's window engine)."""
    return [{k: v for k, v in row.items() if not k.startswith("_")}
            for row in rows]


# --------------------------------------------------- [skill] declared (§7)

_logger = logging.getLogger("argus.skill_def")


def load_skill_declared(path: Path) -> dict[str, list[str]]:
    """Parse the `[skill]` section of `$ARGUS_DATA/declared.toml` into
    dataset_id -> sorted skill-name list (schema-spec §7 — the form is the
    §5 TOML channel verbatim: 段＋dataset 優先序＋缺檔＝空集合＋
    config://declared 證據條目; values are SKILL names, never methodology
    names). Granularity law: dataset keys ONLY — run-level subdivision is
    TBD-4, blocked-on-carrier, invented by nobody here. Missing file,
    missing section, malformed value = no declarations: optional channel,
    never raises."""
    try:
        with Path(path).open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    out: dict[str, list[str]] = {}
    sec = data.get("skill")
    if isinstance(sec, dict):
        for key, value in sec.items():
            if (isinstance(value, list) and value
                    and all(isinstance(v, str) and v for v in value)):
                out[str(key)] = sorted(set(value))
    return out


def skill_declared_with_warning(path: Path | None = None
                                ) -> dict[str, list[str]]:
    """load_skill_declared with the §Declared honesty law of the twin
    methodology channel (backend/ingest.declared_with_warning — cited,
    not imported: the scan face stays backend-free): a corrupt file earns
    exactly one logging.warning per load, then counts as no declarations;
    unreadable == absent; never raises."""
    if path is None:
        path = Path(os.environ.get("ARGUS_DATA", "./argus-data")) / "declared.toml"
    try:
        if path.is_file():
            with path.open("rb") as fh:
                tomllib.load(fh)
    except tomllib.TOMLDecodeError:
        _logger.warning("declared.toml at %s is corrupt — [skill] counts as "
                        "no declarations (semantic-pipeline §Declared)", path)
    except OSError:
        pass
    return load_skill_declared(path)


def skill_declared_for_events(events: list[dict]) -> list[str]:
    """Skill names declared for the dataset(s) this run's raw_refs name
    (schema-spec §7: the dataset id rides the EXISTING raw://<dataset>/…
    grammar — zero new carrier). Pure over the event list plus one
    declared.toml load; no declared file == no declarations == []."""
    datasets: set[str] = set()
    for ev in events:
        ref = (ev.get("source") or {}).get("raw_ref")
        if isinstance(ref, str) and ref.startswith("raw://"):
            tail = ref[len("raw://"):]
            if "/" in tail:
                datasets.add(tail.rsplit("/", 1)[0])
    if not datasets:
        return []
    table = skill_declared_with_warning()
    return sorted({name for d in datasets for name in table.get(d, ())})
