# IMPORT.md — The Import Gate (argus-profile-forge)

Importing a Profile is an **offline tool** — there is no HTTP endpoint. Run it in
the repo, or as the `argus` command after `pip install -e .`:

```sh
# In the repo:
.venv/bin/python -m argus.backend.profile_files <profile.toml>
# Windows interpreter: .venv\Scripts\python.exe -m argus.backend.profile_files <profile.toml>

# Or (the argus command exists after install):
argus import-profile <profile.toml>
```

If `argus` is not on your `PATH` (a fresh install, common on Windows — `where
argus` / `which argus` comes up empty), the `python -m` form above needs no PATH
entry; or call the full `.venv\Scripts\argus.exe` path. The collector matches
the command either way, and quotes around the binary or the profile path are
fine.

- **Landing spot**: `$ARGUS_DATA/profiles/<id>.toml`, where `<id>` is that file's
  `meta.id`. `ARGUS_DATA` unset falls back to `~/.argus` — the CLI, the backend,
  and `argus.probe` all agree on one home. The tool creates the directory if it
  is missing (an empty directory is a valid empty set).
- **Storage**: the stored bytes are the source file byte-for-byte — no
  re-serialization, so re-importing the same file reproduces the same Profile.
- **The gate**: import runs the same validation as everything else —
  load → parse → map → validate → store. If validation rejects the Profile it is
  **not stored**; the reasons go to stderr and echo the legal value set for the
  offending field.

## Where the Profile lives

The Profile is stored on the **observer side** (the Argus data directory). It is
never carried inside events or session payloads — the forging side (you) writes the
file and imports it on the observer side; the event stream does not carry the
Profile body.

## Validation loop

1. Fill `profile-template.toml` (the five must-answer things — see SKILL.md).
2. `argus validate-profile <file>` — exit 0 means it passed the gate. This is a
   DRY RUN: it runs the same load + validate door but stores NOTHING and mints
   NO run, so iterating against the gate never pollutes the runs list (every
   `import-profile` is a fresh run — the run-declaration law).
3. If it is rejected, fix per the stderr message (it echoes the legal value
   set), then run `argus validate-profile` again until it passes.
4. Only once it validates, `argus import-profile <file>` to STORE it and declare
   the run (the import is the run's door — see "Run declaration law" in SKILL.md).

## What the import declares

`argus import-profile <file>` DECLARES A RUN for the session. The collector
declares the run when it SEES the command (grammar match), independent of
whether the file opens at that instant: a missing / unreadable / invalid path
still declares the run, and its events flow. The profile bind then DEFERS and
self-heals — a later tool call re-reads the path, and once it succeeds the run
binds and lights up (no re-import needed). The gateway log names the deferred
path once per session, and `python3 -m argus.probe` reports the deferred state
from the store (minted-but-unbound count + the deferred path).
