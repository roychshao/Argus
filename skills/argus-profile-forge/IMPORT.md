# IMPORT.md — The Import Gate (argus-profile-forge)

Profile-Spec §5.3 / §9-K3: the import is an **offline tool**, of the same family as
`python -m argus.backend.importer`. **No HTTP endpoint** — the endpoint name would have
to enter the PINNED_OPS freeze table, an unnecessary cost (§5.3 ruling).

## How to run

```sh
# In the repo (K3 CLI, argus/backend/profile_files.py):
.venv/bin/python -m argus.backend.profile_files <profile.toml>

# Or (in an aliased environment):
argus import-profile <profile.toml>
```

- **Landing spot**: `$ARGUS_DATA/profiles/<id>.toml` (the id comes from that file's
  `meta.id`; a missing directory = empty set, the §5 precedent uses the same syntax —
  the CLI creates the directory).
- **Storage syntax**: the stored bytes = the source file byte-for-byte (no
  re-serialization drift; re-importing reproduces the same profile).
- **The gate = the existing validate()**: load→parse→map→`argus.profiles.validate` (the
  single source `FIELD_DOMAINS`)→store. On a validation rejection it **does not store**;
  the error reasons go to stderr (§13.3: out-of-range is rejected at load time, the
  error echoes the legal value set).

## Location law (ADR-0006 Alternative-rejected clause)

The Profile file must live on the **observer side** (the Argus data directory), and is
**never carried with events/sessions** — this skill satisfies it naturally: the forging
side (client agent) writes the file → imports it on the observer side; the event stream
and session payloads do not carry the profile body.

## Two states (Roy 12/12 ruling)

The Profile lifecycle has only two states: **parseable+presentable, or not valid**. There
is no third "enters recognition" state, no stability/candidate/promotion gate building
recognition logic around `MetaBlock.stability` (K3 ruled the same: recorded, not wired).
Import ≠ recognition: a development file loads but does not enter recognition (the
candidate-state gate, §9-K3).

## Validation loop

1. Fill `profile-template.toml` (the four must-answer things, see SKILL.md);
2. `argus import-profile <file>` → exit 0 = passes the gate;
3. Red → fix per stderr (the error message echoes the legal value set — the value domain
   shares the FIELD_DOMAINS source, the same source as the schema/prompt strings, pinned
   by equivalence-pin legs (b)(c)).