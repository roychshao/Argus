# SDD-family transcript provenance (A6 end-gate, mapping deliverable ①)

Channel: Hermes `skill_view` carrier, invoked 2026-12-08 from this knife's
session. The plugin skills directory (`<agent-home>/plugins/superpowers/
skills/<slug>/SKILL.md`) is NOT reachable from this sandbox's filesystem —
the carrier is the same FACT channel research §5.2 used for
`superpowers:executing-plans`.

Transcription law applied here:
* each `*.SKILL.md` file = the carrier's returned content MINUS the
  carrier's `[Bundle context: ...]` preamble (an envelope, not file bytes),
  starting at the frontmatter `---` delimiter, through the final line;
* every sha256 in the A6 legs (contract_sha256 pins, sources[].contract_sha)
  is computed over THESE TRANSCRIPTS — carrier-pinned, not filesystem-pinned;
* the structural claims the coverage table makes (frontmatter name, which
  headings carry numbered lists, fence placement) are byte-insensitive and
  hold for any whitespace-faithful rendering of the same file; the sha rows
  are honest about their face.

| file | skill_id (frontmatter) | sha256 of transcript |
|------|------------------------|----------------------|
| `brainstorming.SKILL.md` | brainstorming | `40213eb080f50943ce02fe3dcfb8bf37768c5548ecd03e34b8a6d18c3ae51bb3` |
| `executing-plans.SKILL.md` | executing-plans | `deaf176fa179827e80f2ea3101db3ea90fdf562ebef340eba761e4687940f5f5` |
| `subagent-driven-development.SKILL.md` | subagent-driven-development | `1baf70e307bde682c462513c86116333f1f066168c6710f45145bf5f0b00828d` |
| `test-driven-development.SKILL.md` | test-driven-development | `64b03fce4aee5a97a93160cea8111f3ba13a17b7c001db4bd5836d67fd10705d` |
| `verification-before-completion.SKILL.md` | verification-before-completion | `2befe7fc55bcadaa3d97dd9e8efeb633d2561c0ebe74c5a8b17c4d9e7e4520b3` |
| `writing-plans.SKILL.md` | writing-plans | `a6c67c1900064347c2a329990dd3c555657c51c3ec53b259a08aa01a2c26139a` |

No row is UNVERIFIED: all six files were reachable through the carrier.
