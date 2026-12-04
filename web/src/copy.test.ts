// copy.test.ts — v0.0.8 T4 language & parenthetical law (design §4 ruling
// 2A, brief Task 4): the whole rendered copy surface is ENGLISH and carries
// ZERO parenthetical explanations. Two scans, no whitelist (a whitelist is
// a rot channel — the brief is explicit): anything that must travel with
// a label rides the title attribute instead, and TITLE VALUES are scanned
// here just the same. Exemptions are structural, not per-string: comments
// and *.test.* files are never scanned (they ship nothing).
//
//  (a) zero CJK in shipped sources: after comment-stripping, every
//      remaining character of a .ts/.tsx file is code, a string literal,
//      or JSX text — CJK in any of the three is UI-visible or wire-bound,
//      so the whole residue is banned (identifiers never carry CJK here).
//  (b) zero parenthetical explanatory suffixes in rendered copy: no
//      fullwidth （…） anywhere in strings/JSX text, and no " (...)"
//      English explanatory suffix inside a string literal.
//
// Demo corpus Chinese is DATA (recognition names, user goals, payloads),
// never copy — it lives in fixtures/the store, not in web/src (ruling 3A).
import { describe, expect, it } from "vitest";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
  readdirSync(dir: URL): string[];
  statSync(path: URL): { isDirectory(): boolean };
};
function listFiles(dirUrl: URL, out: URL[] = []): URL[] {
  for (const name of fs.readdirSync(dirUrl)) {
    const child = new URL(name, dirUrl);
    if (fs.statSync(child).isDirectory()) {
      if (name !== "node_modules") listFiles(new URL(name + "/", dirUrl), out);
    } else if (/\.tsx?$/.test(name)) out.push(child);
  }
  return out;
}

const CJK = /[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffff\u{20000}-\u{2ffff}]/u;
/** Blank out comments and string/template bodies; collect every string
 *  body (template ${...} code is stripped, not collected — it is code).
 *  Apostrophes only OPEN a string where JS says a string literal can
 *  start (after code punctuation), never inside JSX text — the
 *  letter-before test is what keeps "worker's activity rows" from
 *  swallowing the rest of the file as a fake string. */
function splitRendered(text: string): { bare: string; strings: string[] } {
  const strings: string[] = [];
  let out = "";
  const scan = (s: string, from: number, to: number, depth: number): string => {
    let i = from;
    const emit: string[] = [];
    const lastChar = () => {
      const joined = emit.join("");
      for (let k = joined.length - 1; k >= 0; k--) {
        if (!/\s/.test(joined[k])) return joined[k];
      }
      return depth > 0 ? "" : "("; // start of a ${} region: code context
    };
    // expression-position test: where a regex literal may start.
    const exprPos = () => /[A-Za-z0-9_$)\]]/.test(lastChar() || " ");
    while (i < to) {
      if (s.startsWith("//", i)) {
        const nl = s.indexOf("\n", i); i = nl === -1 ? to : nl; continue;
      }
      if (s.startsWith("/*", i)) {
        const end = s.indexOf("*/", i + 2); i = end === -1 ? to : end + 2;
        emit.push(" "); continue;
      }
      const c = s[i];
      if (c === "/" && lastChar() !== "<" && s[i + 1] !== ">" && !exprPos()) {   // regex literal
        let j = i + 1;
        let cls = false;
        let ok = false;
        while (j < to) {
          const d = s[j];
          if (d === "\\") { j += 2; continue; }
          if (d === "\n") break;
          if (d === "[") cls = true;
          else if (d === "]") cls = false;
          else if (d === "/" && !cls) { ok = true; j += 1; break; }
          j += 1;
        }
        if (ok) {                                     // flags
          while (j < to && /[dgimsuvy]/.test(s[j])) j += 1;
          emit.push(" "); i = j; continue;
        }                                             // else: division, keep char
      }
      if (c === '"' || c === "`") {
        let j = i + 1;
        let body = "";
        while (j < to) {
          if (s[j] === "\\") { body += s.slice(j, j + 2); j += 2; continue; }
          if (s[j] === c) break;
          if (c === "`" && s.startsWith("${", j)) {   // template hole = code
            let k = j + 2, bal = 1;
            while (k < to && bal > 0) {
              if (s[k] === "{") bal++;
              else if (s[k] === "}") bal--;
              k++;
            }
            body += " ";                                  // hole is code, not copy
            emit.push(scan(s, j + 2, k - 1, depth + 1));  // code half -> bare
            j = k; continue;
          }
          body += s[j]; j += 1;
        }
        strings.push(body); emit.push(" "); i = j + 1; continue;
      }
      if (c === "'" && !/[A-Za-z0-9_$)\]}'"]/.test(lastChar() || " ")) {
        let j = i + 1; let body = "";
        while (j < to && s[j] !== "'" && s[j] !== "\n") { body += s[j]; j += 1; }
        strings.push(body); emit.push(" "); i = j + 1; continue;
      }
      emit.push(c); i += 1;
    }
    return emit.join("");
  };
  out = scan(text, 0, text.length, 0);
  return { bare: out, strings };
}

/** JSX text segments: anything living between a `>` and a `<` with no
 *  tags/braces in between (expression slots are code — their literal
 *  halves are double-quoted strings, already collected). */
function jsxTextSegments(bare: string): string[] {
  const segs: string[] = [];
  for (const m of bare.matchAll(/>([^<>{}]+)</g)) {
    const t = m[1].replace(/\s+/g, " ").trim();
    // code residue (F-T4-R1 fix, refined): segments leak through the
    // >…< net only via JS syntax that CANNOT occur in rendered JSX text
    // — arrows/comparisons (`=`), boolean operators, control-flow or
    // cast keywords (`if`, `return`, ` as T`), `!flag`, `[i]` subscripts
    // (the `a[0] < b[0]` less-than opens a fake segment too). Pure
    // punctuation like `;` `:` `/` `—` IS legitimate in translated
    // multi-clause paragraphs (e.g. RunDetail's stream note); suppressing
    // segments merely for those was the blind spot that let a " (...)"
    // suffix injected into that paragraph survive scans (b)/(c).
    if (
      !t ||
      /=|&&|\|\||\b(if|return|else|const|let|var|function|typeof|void)\b|\bas\s+\w|![A-Za-z_$]|\[[^\]]*\]/.test(t)
    ) continue;
    segs.push(t);
  }
  return segs;
}

/** Unfiltered >…< segment set (F-T4-R7 fix path): the filtered scan above
 *  is blind to prose that merely CONTAINS filter tokens ("renders as a
 *  timeline (paged view)" dies to the ` as` token), so the bracket regexes
 *  additionally run over every raw segment, suppressing a hit per-match
 *  only when the paren content itself carries code syntax. Shipped
 *  residues all have `=`/`&&`/`!x`/`[i]`/`:` inside their own parens;
 *  rendered prose suffixes like " (paged view)" carry none. */
function rawJsxTextSegments(bare: string): string[] {
  const segs: string[] = [];
  for (const m of bare.matchAll(/>([^<>{}]+)</g)) {
    const t = m[1].replace(/\s+/g, " ").trim();
    if (t) segs.push(t);
  }
  return segs;
}
const CODEISH_PAREN = /[=:?!|&\[\]]|\bas\s+\w|\b(if|return|else|const|let|var|function|typeof|void)\b/;

describe("copy language law (v0.0.8 T4)", () => {
  const sources = listFiles(new URL("./", import.meta.url))
    .filter((u) => !/\.test\.tsx?$/.test(u.pathname));

  it("shipped sources carry zero CJK characters (rendered strings + JSX text)", () => {
    const offenders: string[] = [];
    for (const f of sources) {
      const text = fs.readFileSync(f, "utf8");
      const { bare, strings } = splitRendered(text);
      const haystack = [bare, ...strings].join("\n");
      const m = CJK.exec(haystack);
      if (m) offenders.push(`${f.pathname} @ ${JSON.stringify(m[0])}`);
    }
    expect(offenders).toEqual([]);
  });

  it("rendered strings carry zero fullwidth （…） parentheticals", () => {
    const offenders: string[] = [];
    for (const f of sources) {
      const text = fs.readFileSync(f, "utf8");
      const { bare, strings } = splitRendered(text);
      for (const s of strings) if (/[（）]/.test(s)) offenders.push(`${f.pathname}: ${s.slice(0, 60)}`);
      for (const l of jsxTextSegments(bare)) if (/[（）]/.test(l)) offenders.push(`${f.pathname}: ${l.slice(0, 60)}`);
      for (const l of rawJsxTextSegments(bare)) {
        for (const mm of l.matchAll(/（[^）]*）/g)) {
          if (!CODEISH_PAREN.test(mm[0])) {
            const o = `${f.pathname}: ${l.slice(0, 60)}`;
            if (!offenders.includes(o)) offenders.push(o);
            break;
          }
        }
      }
    }
    expect(offenders).toEqual([]);
  });

  it('rendered strings carry zero " (...)" English explanatory suffixes', () => {
    const offenders: string[] = [];
    for (const f of sources) {
      const text = fs.readFileSync(f, "utf8");
      const { bare, strings } = splitRendered(text);
      for (const s of strings) if (/ \([^)]*\)/.test(s)) offenders.push(`${f.pathname}: ${s.slice(0, 60)}`);
      for (const l of jsxTextSegments(bare)) if (/ \([^)]*\)/.test(l)) offenders.push(`${f.pathname}: ${l.slice(0, 60)}`);
      for (const l of rawJsxTextSegments(bare)) {
        for (const mm of l.matchAll(/ \([^)]*\)/g)) {
          if (!CODEISH_PAREN.test(mm[0])) {
            const o = `${f.pathname}: ${l.slice(0, 60)}`;
            if (!offenders.includes(o)) offenders.push(o);
            break;
          }
        }
      }
    }
    expect(offenders).toEqual([]);
  });

  it("index.html declares lang=\"en\" and carries zero CJK", () => {
    const html = fs.readFileSync(new URL("../index.html", import.meta.url), "utf8");
    expect(html).toMatch(/<html[^>]*\blang="en"/);
    expect(CJK.test(html)).toBe(false);
  });
});
