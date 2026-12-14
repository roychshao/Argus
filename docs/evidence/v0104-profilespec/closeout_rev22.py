#!/usr/bin/env python3
"""REV2.2 doc closeout: re-embed §8 toml, §8 prose, §15 annotations, §16 ledger."""
import pathlib
P = pathlib.Path("/workspace/artifacts/argus/docs/architecture/profile-specification-v1.md")
doc = P.read_text(encoding="utf-8")
toml = pathlib.Path("/workspace/artifacts/argus/docs/evidence/v0104-profilespec/superpowers-example.toml").read_text(encoding="utf-8")

i0 = doc.index("## 8. Complete Example")
i1 = doc.index("## 9. Blade Recommendations")
new8 = ("## 8. Complete Example — superpowers Profile (REV2.2: rule-coverage edition)\n\n"
 "**This example passes `tomllib` parsing + the rule-coverage harness** (`validate_example.py`: 0 positive violations + "
 "all 21 negatives caught — every FIELD_DOMAINS/L law/reference-matrix rule has a must-fail variant; "
 "what is covered is the **rules**, not the example itself). Three files in the evidence directory: generator `gen_example.py`, "
 "harness `validate_example.py`, and this section's verbatim `superpowers-example.toml`. From K2 on, this section's TOML "
 "is re-validated single-source from FIELD_DOMAINS. Key points: fingerprint carries `id` (§3.0 referenceable) + "
 "`proof[]` (S6 line-level evidence); step = task node (`purpose`/`done_when` reference form); "
 "cross-block references all `kind:id` (`node:plan`, `node:implement`), edge endpoints bare names; "
 "`carries` inline-table form isomorphic in three places; retry/rollback sources are all gates (L4); artifacts bind "
 "grammar rows via carries (path/line/check/claim/event all five appear; the script row is present as the live "
 "`grammar.scripts` object). UI reading: DAG main face + rail summary + worker swim lanes, "
 "all projected from this file, zero methodology vocabulary in code.\n\n```toml\n" + toml + "```\n\n")
doc = doc[:i0] + new8 + doc[i1:]

# §15 M5 annotate
doc = doc.replace(
 "**REPLACED BY MACHINE PROOF** | §8=generator-produced real file, `validate_example.py` **134 checks PASS**",
 "**REPLACED BY MACHINE PROOF → REV2.2 further-upgraded to the rule-coverage harness** | §8=generator-produced real file, the `validate_example.py` \"134 checks\" form has been superseded by §16-P6")

doc += '''
---

## 16. REV2.2 revision register (owner brief 12/11 REV2.2, design-only)

| # | Issue | Ruling | Location | Evidence nature |
|---|---|---|---|---|
| P1 | §2 still wrote "schema generated from `_ROW_SLOTS` + slot-type annotations" — fighting the §6.1 FIELD_DOMAINS single-source chain in the same file | **CLEANED** | §2 generation chain changed to "lint/schema/prompt sole input = FIELD_DOMAINS"; equivalence-pin finalized three legs (a)(b)(c) | text-contradiction live check (REV2.1 residual) |
| P2 | presence and value_domain mixed inside the "four-tuple"; types have no formal definition | **RESTRUCTURED** | §13 restructured: type system 9 primitives (str/regex/int/bool/enum/ref/prose/list/table) + presence three modifiers (required/optional/conditional-on) + value-domain checks run only when the key is present; nesting spec block>slot>row>field | design settled (roster all fields reordered accordingly) |
| P3 | reference kinds missing line/script/fingerprint; branch/artifact conditions indistinguishable from general references | **COMPLETED** | §3.0 reference matrix: kind closed set 10 values; `edge` **removed** from the referenceable set; condition algebra unified condition_ref∈{check,quality,node} (branch and artifact conditional share it); completion/enforcement/carriage slot value-domains listed per row | design settled + VERIFIED (events.py KINDS nine values, ArtifactPayload.kind non-enum) |
| P4 | S1 wrote "non-candidate must have reviewed_by" contradicting S6 "proof∨reviewed_by"; S2/S3 residual "shadow plane" | **UNIFIED** | S1 changed to either-or + the error names the missing-evidence row; S2 "shadow plane" term retired (candidate = offline evaluation, development = transitional badge); S3 presents the proof/reviewed_by satisfaction form item by item; roster/example synced (fp +id +proof[]) | text-contradiction live check + VERIFIED (superpowers wire golden line-level evidence on file) |
| P5 | carries three views not isomorphic (13.4 JSON face still the hand-written oneOf form) | **UNIFIED** | all three views identical `{kind, ref}`; JSON face changed to a **mechanical projection example** (type:object/required/pattern — generated from the table, not hand-written) | design settled (§13.4 rewritten) |
| P6 | "134 checks" is only an example self-check — rules have no must-fail coverage | **UPGRADED** | rule-coverage harness: 0 positive violations + 21 negatives (one variant per rule) **21/21 caught**; the coverage matrix is the gates output | VERIFIED (actually run on this blade) |
| P7 | Step carriage location not adjudicated (§1 row3 says skill_steps, roster says nodes — two sources in the same file) | **ADJUDICATED** | **Step officially declared carriage = workflow.nodes[kind=task]** (+purpose ≤300 D, +done_when[] refs); input/output = reverse keys on edges and artifacts, no fields set; skill_steps = v1 legacy slot, mixing forbidden; observation-face StepLayer untouched word-for-word | design ruling + VERIFIED (StepLayer fields live-checked step_id/title/status/evidence/observable) |
| P8 | edge id necessity not adjudicated; whether referenceable-row id is required scattered | **ADJUDICATED** | edge gets **no id** (no reference target; (from,on) unique identifier, L5/L6 already guarantee no intra-group ambiguity); all referenceable slots (fingerprints/grammar five rows/nodes/artifacts/quality/roles? name-is-id) in v2 files **id required**, pointing at an id-less row = red; the v1 code form `slot[index]` (pins) is limited to v1 files | design ruling + VERIFIED (code rows have no id field, pins use the slot[index] form) |

**Correction register (honesty column)**: the REV2.1 roster claimed checks.check is a closed set of six values — the
live code check shows only {build,lint,test} three values and it is not a loader enum (open naming domain).
REV2.2 re-ruling: `check` = a **name** field, format-closed (kebab) + cite required, not impersonating an enum
(the correct solution to issue 6 "must not reference unlisted external vocabularies" is to **truthfully declare
openness**, not to fabricate closure).
tool/event-ref are likewise format-closed.

Architecture six blocks/TOML/E1–E4 unchanged; extension count still 4; code diff 0; no RE-PIN; not entering K0.
'''
P.write_text(doc, encoding="utf-8")
from opencc import OpenCC
t2s = OpenCC('t2s'); s2t = OpenCC('s2t')
bad = sorted({(n, c) for n, line in enumerate(doc.splitlines(), 1) for c in line
              if '\u4e00' <= c <= '\u9fff' and t2s.convert(c) == c and s2t.convert(c) != c})
print("scan:", bad, "| lines:", doc.count("\n"))
