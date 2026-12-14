import html, pathlib
root = pathlib.Path("/workspace/artifacts/argus")
md = (root / "docs/architecture/profile-specification-v1.md").read_text(encoding="utf-8")
css = ('body{font:13px/1.6 "Noto Sans CJK TC","PingFang TC",sans-serif;'
       'background:#fbf7f0;color:#282522;padding:28px}'
       'pre{white-space:pre-wrap;font-family:inherit;word-break:break-word}')
(root / "docs/evidence/v0104-profilespec/design-full.html").write_text(
    f'<meta charset="utf-8"><style>{css}</style><pre>{html.escape(md)}</pre>',
    encoding="utf-8")
p = root / "docs/evidence/v0104-profilespec/exec-onepager.html"
s = p.read_text(encoding="utf-8")
rev2 = ("<p style=\"border-top:2px solid #a65e36;padding-top:10px\">"
        "<b class=\"t\">REV2 (five corrections + value-domain contract) key points</b>: "
        "the example's full graph was rebuilt over L1-L9 (review/verify re-judged as gate; retry/rollback sources must be gates — the law does not bow to the example); "
        "fingerprint three fields unified (source/cite/reviewed_by); hand-ported goes the \"fact backfill\" route, not an exception; "
        "REV1's \"candidate parasitizes the §18 parallel face\" was <b>falsified</b> by code actual inspection (that face does not read fingerprints; rendering fingerprint hits steps on the red line), "
        "carriage changed to the offline profile-evaluate tool + report-file sign-off — the product face is fully blind to candidate, stricter than REV1; "
        "artifact identification consolidated into the carries six values (grammar five families + artifact event, zero new syntax source); "
        "same-source contract correction: _ROW_SLOTS covers only three blocks, enum/types scattered — E2 establishes FIELD_DOMAINS as a single table as the sole source, the old table demoted to a derived view; "
        "Entry Value Constraints written up as §13 (value-domain four-tuple / three-state unknown / six-layer validation order, all length on E1/E2). "
        "Extension count still = 4, code diff = 0."
        "</p>\n<p>Full text =")
s = s.replace("<p>Full text =", rev2)
p.write_text(s, encoding="utf-8")
print("html ok")
