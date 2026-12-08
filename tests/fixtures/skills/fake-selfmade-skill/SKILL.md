---
name: fake-selfmade-skill
description: A user-authored skill fixture for v0.0.11 A1 — never registered in any profile, never named by any fingerprint, never present in any SKILL_STEPS table.
---

# Fake Self-made Skill

A generic skill the owner wrote by hand. The A1 scan face must detect its
loads with zero registration of any kind.

Steps to run this fixture:

1. Read the note below carefully, then continue.
2. Run `pytest` on the touched module and keep it green.

Note: this body exists to make the file exceed the collector-side
tool_result excerpt caps (args 200 / result 400 characters) so the raw
full-text probe in docs/evidence/v011-a1/ has a real truncation surface
to measure instead of an accidentally-fitting fixture. Padding continues
here for that documented purpose only: the quick brown fox jumps over the
lazy dog while the watcher records every byte the door will not carry.
