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
        "<b class=\"t\">REV2（五項修正＋值域契約）要點</b>："
        "範例全圖重構過 L1-L9（review/verify 改判 gate，retry/rollback 的源必須是閘門——律不為範例低頭）；"
        "指紋三欄統一（source/cite/reviewed_by），hand-ported 走「事實回填」不走例外；"
        "REV1 的「candidate 寄生 §18 平行面」經代碼實查<b>證偽</b>（該面不讀指紋、渲染指紋命中踩紅線），"
        "承載體改為離線 profile-evaluate 工具＋報告檔簽核——產品面對 candidate 全盲，比 REV1 更嚴；"
        "artifact 識別收攏為 carries 六值（grammar 五族＋artifact 事件，零新語法源）；"
        "同源契約修正：_ROW_SLOTS 只蓋三區塊、enum/型別四散——E2 新立 FIELD_DOMAINS 一張表為唯一源，舊表降為派生視圖；"
        "Entry Value Constraints 成文為 §13（值域四元組／三態 unknown／六層驗證序，全長在 E1/E2 上）。"
        "擴充計數仍＝4，代碼 diff＝0。"
        "</p>\n<p>全文＝")
s = s.replace("<p>全文＝", rev2)
p.write_text(s, encoding="utf-8")
print("html ok")
