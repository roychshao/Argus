"""Privacy-tier transform: full -> skeleton (design §2 R-COL-1, v0.0.5 T4).

Tier rule (design §2, binding): the skeleton tier pushes ONLY the
structural fields (kind / ids / status / duration) plus the FINGERPRINT
WHITELIST channel — tool ``name`` and the methodology markers extracted
from ``tool_call`` args. Message bodies, tool-result prose and child
goals are omitted.

The fingerprint channel MUST survive (review focus 4): the detection
scanner (argus/backend/interpretation.py::_fingerprint_hits) regexes the
RAW twin's full JSON — for the HTTP door the raw twin IS the received
canonical event (ingest.py), so any marker text that stays in the event
stays scannable. This module therefore keeps, per tool_call, exactly the
matched marker strings dropped into ``args_excerpt`` (a payload field the
frozen ToolCallPayload schema already has — contracts/ zero diff; no new
keys anywhere). Which markers survive is DATA-DRIVEN from the registry's
live fingerprint aggregate (``runtimes_registry.fingerprints()``): when a
future methodology adapter registers, its markers survive skeletonization
with no change here — the same extensibility seam test_extensibility_
fake_methodology proves is Core-free.

Honest costs (design §2, restated for the runbook): a skeleton run loses
text searchability and the MESSAGE/RESULT/GOAL marker surfaces (delegate
prompts referencing ``superpowers:<name>`` in a child goal are NOT
detectable from args alone). The tier marker itself rides every event's
``metadata.tier`` (mapper sets it before this transform; metadata is a
free-valued contract field — ruling F2), so the backend and the UI
evidence panel state the source tier honestly — never pretending full.

Pure over one event dict; never raises on unexpected shapes (an unknown
payload value simply passes through if it is structural, is dropped if it
is prose, and the marker scan guards its own type errors — fail-open
discipline, Global Constraints).
"""
import json

from argus.backend import runtimes_registry

#: the tier names (config.py TIERS re-exports; defined here for the seam).
TIERS = ("full", "skeleton")

#: payload keys that carry free TEXT — dropped wholesale by the transform.
#: Everything not listed is structural (ids, roles, statuses, durations,
#: models, ok flags) and survives untouched — a WHITELIST by omission:
#: new payload fields are kept unless they are named prose (fail-safe the
#: other way would silently strip structural additions; this direction
#: only leaks if Hermes grows a text field we forgot to list, which the
#: runbook flags as an audit point for future payload schemas).
TEXT_KEYS = ("title", "text", "text_excerpt", "goal_excerpt", "summary")

#: the one field that is prose BUT carries the fingerprint channel:
ARG_FIELD = "args_excerpt"

#: cap on the extracted marker string (markers are short ids; the cap is
#: a DoS guard for pathological args, honest truncation is fine here —
#: the SURVIVAL of detection never rides past ~64 chars of marker text).
MARKER_CAP = 400


def extract_fingerprint_markers(text):
    """Every methodology-marker substring in `text`, via the live
    registered fingerprint slices (the scanner's own regex sources —
    single fact source, no duplicated marker literals here; the
    duplicate-marker guard test in test_superpowers_adapter.py stays
    green because this module matches through the registry, never a
    literal copy)."""
    if not isinstance(text, str) or not text:
        return []
    found = set()
    try:
        for _adapter, pattern in sorted(runtimes_registry.fingerprints().items()):
            found.update(pattern.findall(text))
    except Exception as exc:
        # v0.0.10.2 honesty fix H3 (Knife-2, owner「a」12/10; DECLARED
        # AMENDMENT to the collector/ red line — this file only, cited in
        # the sentinel pathspecs): the fail-open STAYS non-crashing into
        # the host, but it is no longer SILENT — losing the fingerprint
        # channel must be visible as a degraded scan, not masquerade as a
        # legitimately-unrecognized run.
        import warnings
        warnings.warn(f"skeleton: fingerprint scan failed ({type(exc).__name__}); "
                      "fingerprint channel degraded to empty for this text — "
                      "unrecognized projections may be scan failures, not absence",
                      stacklevel=2)
        return []                       # fail-open: worst case a run
        # loses its fingerprint (visible as unrecognized methodology, never
        # a crash into the host).
    return sorted(found)


def _skeletonize_payload(kind, payload):
    """Whitelist transform of ONE canonical payload dict (pure)."""
    if not isinstance(payload, dict):
        return {}                       # prose-only payloads carry nothing
    out = {}
    for key, value in payload.items():
        if key == ARG_FIELD:
            markers = extract_fingerprint_markers(
                value if isinstance(value, str)
                else json.dumps(value, default=str))
            if markers:
                # space-joined marker list, deterministic order (sorted),
                # inside the EXISTING schema field — no new keys.
                out[ARG_FIELD] = " ".join(markers)[:MARKER_CAP]
            continue                    # no markers -> field omitted (iron law 2)
        if key in TEXT_KEYS:
            continue                    # the prose body is the tier's cost
        out[key] = value
    return out


def skeletonize(event: dict) -> dict:
    """One full-tier canonical event -> its skeleton-tier twin. Everything
    outside `payload` (ids, seq, trace, source, occurred_at, metadata
    including the `tier` marker) is structural and copied as-is."""
    ev = dict(event)
    ev["payload"] = _skeletonize_payload(ev.get("kind"), ev.get("payload") or {})
    # An empty payload after the transform is OMITTED only if the schema
    # allows {} — every canonical payload schema here has at least one
    # structural required field surviving (message.role, tool_call.name,
    # tool_result.ok, run_status.status...), so payload never empties a
    # required set. Belt: drop nothing else, the door validates.
    return ev


def apply_tier(event: dict, tier: str) -> dict:
    """The mapper seam (config.tier): full == identity, skeleton == the
    transform. Unknown tiers pass through unchanged — config validation
    is the gate (CollectorConfig.__post_init__ refuses them)."""
    if tier == "skeleton":
        return skeletonize(event)
    return event
