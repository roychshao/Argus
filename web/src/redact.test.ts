// vitest: display-layer redaction (audit S3 / Task 2) — dual-direction corpus:
// every common credential format MUST be masked, and ordinary English /
// Chinese / JSON-config / base64-looking prose MUST pass through untouched
// (誤刪率 discipline, Review Focus 4).

import { describe, it, expect } from "vitest";
import { redactString, redactedExcerpt } from "./redact";

describe("redactString positive corpus (must mask)", () => {
  it("masks Bearer tokens, keeping the scheme word", () => {
    const s = 'Authorization: Bearer abcdef1234567890ghijklmnop';
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(s);
    expect(r.text).toContain("Bearer");
    expect(r.text).toContain("***");
    expect(r.text).toMatch(/Bearer abcd\*\*\*mnop/);
  });

  it("masks AWS access key ids (AKIA + 16)", () => {
    const s = "aws key AKIAIOSFODNN7EXAMPLE used here";
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain("AKIAIOSFODNN7EXAMPLE");
    expect(r.text).toContain("AKIA***MPLE");
  });

  it("masks GitHub PATs (ghp_ + 36)", () => {
    const s = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8";
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(s);
    expect(r.text).toMatch(/^ghp_\*\*\*q7R8$/);
  });

  it("masks a PAT/AWS key embedded in JSON args (quote-terminated)", () => {
    // The old rules' trailing guard included `"`, which switched masking OFF
    // for exactly the JSON-quoted form RunDetail args carry. Fixed in the
    // final-fix blade; pinned here.
    const pat = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8";
    const r = redactString(`{"token": "${pat}", "aws": "AKIAABCDEFGHIJKLMNOP"}`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(pat);
    expect(r.text).not.toContain("AKIAABCDEFGHIJKLMNOP");
    expect(r.text).toContain("ghp_***q7R8");
    expect(r.text).toContain("AKIA***MNOP");
  });

  it("masks Slack tokens (xox[baprs]-...)", () => {
    const s = "token=xoxb-123456789012-abcdefGHIJKL done";
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain("xoxb-123456789012-abcdefGHIJKL");
    expect(r.text).toContain("xoxb***IJKL");
  });

  it("masks PEM private key blocks", () => {
    const s = [
      "-----BEGIN RSA PRIVATE KEY-----",
      "MIIEpAIBAAKCAQEAx7Vf1jgQ2kG9zY3nQ0mL5tR8wE1sX6vB4cD9eF2gH3iJ",
      "kL5mN7oP9qR1sT3uV5wX7yZ9aB2cD4eF6gH8iJ0kL2mN4oP6qR8sT0uV2wX4",
      "-----END RSA PRIVATE KEY-----",
    ].join("\n");
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain("MIIEpAIBAAKCAQEA");
    expect(r.text).toContain("***");
    expect(r.text).not.toContain("END RSA PRIVATE KEY");
  });

  it("masks JSON-ish \"password\" values, keeping the key visible", () => {
    const s = '{"user": "admin", "password": "hunter2-s3cret-pw"}';
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).toContain('"password": "hunt***');
    expect(r.text).not.toContain("hunter2-s3cret-pw");
    expect(r.text).toContain('"user": "admin"');
  });

  it("masks multiple secrets in one string", () => {
    const s = "AKIAIOSFODNN7EXAMPLE and ghp_a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8";
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect((r.text.match(/\*\*\*/g) ?? []).length).toBe(2);
  });
});

describe("redactString negative corpus (must NOT touch)", () => {
  const untouched: Array<[string, string]> = [
    ["plain English", "The bearer of this invoice must present it before 2024-01-05."],
    ["plain English 2", "We store the data in base64 format like SGVsbG8gd29ybGQ= for transport."],
    [
      "Chinese",
      "這是一份普通的中文句子，包含數字 2026、標點符號，以及網址 https://example.com/a?b=c&d=1。",
    ],
    ["JSON config", '{"port": 8230, "host": "127.0.0.1", "theme": "light", "username": "admin"}'],
    ["password prose", "Remember to change your password every 90 days per policy."],
    ["code-ish text", "function login(user, password) { return api.post('/login', { user, password }); }"],
    ["long word after Bearer-like", "the Bearer certificate expires in 30 days"],
    ["base64-looking words", "Lorem ipsum AKron dolor sit amet, consectetur adipiscing elit."],
  ];
  for (const [name, text] of untouched) {
    it(`leaves ${name} unchanged`, () => {
      expect(redactString(text)).toEqual({ text, masked: false });
    });
  }

  it("empty string passes through", () => {
    expect(redactString("")).toEqual({ text: "", masked: false });
  });

  it("does not redact arbitrary URL query values beyond the listed formats", () => {
    const s = "https://example.com/search?q=hello1234567890abcdefgh";
    const r = redactString(s);
    expect(r).toEqual({ text: s, masked: false });
  });
});

describe("redactString shape", () => {
  it("returns {text, masked} and never mutates input semantics of clean text", () => {
    const r = redactString("all good");
    expect(typeof r.text).toBe("string");
    expect(r.masked).toBe(false);
  });
});

// Final review F1: cut-mid-secret at the excerpt boundary. Slice-then-mask
// (the BASE order) leaves a truncated credential remnant that the whole-
// token regexes can never match — redactedExcerpt must mask the FULL string
// BEFORE cutting. This test was confirmed RED at BASE cc3e2ec via a /tmp
// copy replicating the old order-of-ops (leaked: token-body chars 'QZ7').
describe("redactedExcerpt cut-mid-secret boundary (F1)", () => {
  // ghp_ + EXACTLY 36 alphanumerics is what the PAT rule masks; the brief's
  // "+30" shorthand cannot match \bghp_[A-Za-z0-9]{36}\b, so a REAL token
  // (40 chars total) is used. Uppercase+digits alphabet only — no body char
  // can collide with the JSON scaffolding or the padding below.
  const BODY = "QZ7XK4VN9RB2TF5JCH8MD3PGW6YL0S1EAU4K"; // 36 chars
  const INPUT = `{"api_key": "ghp_${BODY}", "notes": "` + "x".repeat(200);
  const CUT = 20; // token body starts at index 17 -> a raw cut here leaks 3 body chars

  it("shows ZERO credential-body chars in a 20-char excerpt", () => {
    const r = redactedExcerpt(INPUT, CUT);
    const bodySet = new Set(BODY);
    const leaked = [...r.text].filter((c) => bodySet.has(c));
    expect(leaked).toEqual([]);
    expect(r.masked).toBe(true);
    expect(r.truncated).toBe(true);
  });

  it("keeps a wider excerpt at most at the mask policy's first4/***/last4", () => {
    // full redaction visible: 'ghp_' + '***' + last 4 body chars — the
    // established policy, never a raw middle.
    const r = redactedExcerpt(INPUT, Infinity);
    expect(r.text).toContain(`ghp_***${BODY.slice(-4)}`);
    expect(r.text).not.toContain(BODY.slice(0, 32));
    expect(r.truncated).toBe(false);
  });

  it("slices clean text exactly like a plain slice would", () => {
    const clean = "hello ".repeat(50);
    const r = redactedExcerpt(clean, 20);
    expect(r.text).toBe(clean.slice(0, 20));
    expect(r.masked).toBe(false);
    expect(r.truncated).toBe(true);
  });

  it("truncated is measured on the ORIGINAL length even when masking shrinks the text", () => {
    // masked text (11 chars for the token) is shorter than the raw token;
    // a string raw-longer but masked-shorter than the cut still says true.
    const s = `{"api_key": "ghp_${BODY}"}`; // 55 raw / 26 masked chars
    expect(redactedExcerpt(s, 30)).toMatchObject({ truncated: true, masked: true });
    expect(redactedExcerpt(s, 100).truncated).toBe(false);
  });
});

// ===========================================================================
// v0.0.3.2 Task 3 — masking regression corpus (JSON boundaries, multi-token,
// cut-mid-token at EVERY rule, negative sweep) + display-path audit.
// Every assertion was PROBED against the shipped RULES before being pinned;
// behavioural asymmetries are stated in the test names, not smoothed over.
// ===========================================================================

import { payloadPreview } from "./evidence";

const GH36 = "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"; // 36 mixed alnum
const GH = "ghp_" + GH36; // masked -> ghp_***q7R8
const AKIA_BODY = "QZ7XK4VN9RB2TF5J"; // 16 × [0-9A-Z]
const AK = "AKIA" + AKIA_BODY; // masked -> AKIA***TF5J
const XOXB_BODY = "QZ7XK4VN9RB2T"; // 13 alnum
const XOXB = "xoxb-" + XOXB_BODY; // masked -> xoxb***B2T
const JWT = "QZ7XK4VN9RB2TF5JC0H"; // 19 token chars, has digits
const PWVAL = "QZ7XK4VN9RB2TF5JCH8MD3"; // 22 chars (json-password value)
const PEM_BLOCK = [
  "-----BEGIN RSA PRIVATE KEY-----",
  "QZ7XK4VN9RB2TF5JCH8MD3PGW6YL0S1EAU4K",
  "-----END RSA PRIVATE KEY-----",
].join("\n");
// uppercase+digits 36-char body for boundary/cut cases — lowercase letters
// of GH36 collide with JSON scaffolding in char-set leak checks.
const BODY36 = "QZ7XK4VN9RB2TF5JCH8MD3PGW6YL0S1EAU4K";
const GHUP = "ghp_" + BODY36; // masked -> ghp_***EAU4K

// Everything maskSecret collapses away (excludes the first4/last4 policy).
const middle = (s: string) => (s.length > 8 ? s.slice(4, s.length - 4) : s);

describe("T3-1 JSON property values (masking survives JSON quoting)", () => {
  it('{"token":"ghp_<36>"} is masked (value ends with a quote)', () => {
    const r = redactString(`{"token":"${GH}"}`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(GH36);
    expect(r.text).toContain("ghp_***q7R8");
  });

  it('{"key": "AKIA+16"} is masked (space after colon tolerated)', () => {
    const r = redactString(`{"key": "${AK}"}`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(AKIA_BODY);
    expect(r.text).toContain("AKIA***TF5J");
  });

  it("token inside an escaped-quoted JSON string value is masked", () => {
    // The v0.0.3.1 final-fix blade removed `"` from the trailing guards
    // because every JSON-embedded token ends with a quote; pin that a
    // `\"`-quoted token mid-value masks too.
    const nested = JSON.stringify({ note: `he said "${GH}" then left` });
    const r = redactString(nested);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(GH36);
  });

  it("password value containing an escaped quote leaks NOTHING after the escape", () => {
    // {"password": "ab\"cd"} — v0.0.3.1's value class [^"]* stopped at the
    // escaped quote and rendered the tail ("cd") raw outside the mask.
    // T3 fix: the value class accepts \" pairs, the whole value collapses.
    const s = '{"password": "ab\\"cd"}';
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).toBe('{"password": "***"}');
    expect(r.text).not.toContain("cd");
  });
});

describe("T3-2 boundary characters after a token", () => {
  const SEPS: Array<[string, string]> = [
    ["comma", ","], ["right-brace", "}"], ["right-bracket", "]"],
    ["right-paren", ")"], ["space", " "], ["newline", "\n"],
    ["semicolon", ";"], ["double-quote", '"'], ["single-quote", "'"],
    ["period", "."], ["end-of-string", ""],
  ];
  for (const [name, c] of SEPS) {
    it(`ghp_+36 then ${name} -> masked`, () => {
      const r = redactString(`${GHUP}${c}`);
      expect(r.masked).toBe(true);
      expect(r.text).not.toContain(BODY36);
    });
    it(`AKIA+16 then ${name} -> masked`, () => {
      const r = redactString(`${AK}${c}`);
      expect(r.masked).toBe(true);
      expect(r.text).not.toContain(AKIA_BODY);
    });
  }

  // Exact-length rule, pinned: MORE alnum than the spec length means the
  // string is NOT a token of that format — masking stays OFF (over-masking
  // longer ids is the 誤刪率 discipline of Review Focus 4).
  it("ghp_ + 37 alnum -> NOT masked (exact length)", () => {
    const s = GH + "A";
    expect(redactString(s)).toEqual({ text: s, masked: false });
  });
  it("ghp_ + 36 then lowercase letter -> NOT masked (lowercase continues the [A-Za-z0-9] run)", () => {
    const s = GH + "a";
    expect(redactString(s)).toEqual({ text: s, masked: false });
  });
  it("AKIA + 17 uppercase -> NOT masked (exact length)", () => {
    const s = AK + "X";
    expect(redactString(s)).toEqual({ text: s, masked: false });
  });
  it("AKIA + 16 then lowercase letter -> masked (ASYMMETRY pinned: the aws lookahead lists only [A-Z0-9] run-continuation chars — lowercase is not treated as run continuation)", () => {
    const r = redactString(AK + "a");
    expect(r.masked).toBe(true);
    expect(r.text).toContain("AKIA***TF5J");
    expect(r.text).not.toContain(AKIA_BODY);
  });
});

describe("T3-3 quoting styles around a token (\\b boundaries — actual behaviour: all mask)", () => {
  it("single-quoted 'ghp_…' prose style -> masked", () => {
    const r = redactString(`pass the '${GH}' token to curl`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(GH36);
  });
  it("parenthesized (AKIA…) -> masked", () => {
    const r = redactString(`( ${AK} )`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(AKIA_BODY);
  });
  it("single-quoted 'xoxb-…' -> masked", () => {
    const r = redactString(`config: '${XOXB}'`);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(XOXB_BODY);
  });
});

describe("T3-4 multiple tokens on one line (order-independent)", () => {
  it("3 formats in one line -> all masked", () => {
    const s = `key=${AK} pat ${GH} slack ${XOXB} end`;
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(AKIA_BODY);
    expect(r.text).not.toContain(GH36);
    expect(r.text).not.toContain(XOXB_BODY);
    expect((r.text.match(/\*\*\*/g) ?? []).length).toBe(3);
  });
  it("same tokens shuffled -> identical masking", () => {
    for (const s of [
      `key=${AK} pat ${GH} slack ${XOXB} end`,
      `slack ${XOXB} key=${AK} end pat ${GH}`,
    ]) {
      const r = redactString(s);
      expect(r.text).not.toContain(AKIA_BODY);
      expect(r.text).not.toContain(GH36);
      expect(r.text).not.toContain(XOXB_BODY);
      expect((r.text.match(/\*\*\*/g) ?? []).length).toBe(3);
    }
  });
  it("bearer + json-password + ghp in one JSON blob -> all masked", () => {
    const s = `{"password": "${PWVAL}", "auth": "Bearer ${JWT}", "pat": "${GH}"}`;
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(middle(PWVAL));
    expect(r.text).not.toContain(middle(JWT));
    expect(r.text).not.toContain(GH36);
  });
});

describe("T3-5 six-format positive sweep (bare AND inside JSON blobs)", () => {
  const FORMATS: Array<[string, string, string, string, string]> = [
    // name, bare sample, JSON-blob sample, masked fragment, forbidden body
    ["pem-private-key", PEM_BLOCK, `{"key": "${PEM_BLOCK}"}`, "----***----", middle(PEM_BLOCK)],
    ["json-password", `{"password": "hunter2-s3cret-pw"}`, `{"cfg": 1, "password": "hunter2-s3cret-pw"}`, '"password": "hunt***', "r2-s3cret"],
    ["bearer-token", `Authorization: Bearer ${JWT}`, `{"auth": "Bearer ${JWT}"}`, `Bearer QZ7X***`, middle(JWT)],
    ["aws-access-key", AK, `{"aws_key": "${AK}"}`, "AKIA***TF5J", AKIA_BODY],
    ["github-pat", GH, `{"api_key": "${GH}"}`, "ghp_***q7R8", middle(GH)],
    ["slack-token", XOXB, `{"bot_token": "${XOXB}"}`, "xoxb***RB2T", XOXB_BODY],
  ];
  for (const [name, bare, json, frag, body] of FORMATS) {
    it(`${name} bare -> masked`, () => {
      const r = redactString(bare);
      expect(r.masked).toBe(true);
      expect(r.text).toContain(frag);
      expect(r.text).not.toContain(body);
    });
    it(`${name} inside a JSON blob -> masked, zero body chars`, () => {
      const r = redactString(json);
      expect(r.masked).toBe(true);
      expect(r.text).toContain(frag);
      expect(r.text).not.toContain(body);
    });
  }
});

describe("T3-5b negative sweep (must NOT mask)", () => {
  const negatives: Array<[string, string]> = [
    ["bare word password", "Rotate the password on the dashboard, not here."],
    ["base64-looking words", "payload SGVsbG8gd29ybGQ== and YWJjZGVmZ2hpamts is just transport"],
    ["ghp_ + 35 (too short)", "ghp_" + GH36.slice(0, 35)],
    ["ghp_ + 38 (too long)", "ghp_" + GH36 + "AB"],
    ["Bearer + dictionary words (no digit)", "the Bearer token certificate expires tomorrow"],
    ["Bearer + 20 chars but no digit (entropy gate)", "Bearer QZQZQZQZQZQZQZQZQZQZ"],
    ["PEM PUBLIC header fragment alone", "-----BEGIN PUBLIC KEY----- nothing sensitive follows"],
    ["xox style prefix, wrong rest", "xoxq-QZ7XK4VN9RB2T and xoxb-QZ7XK4 too short and xoxb-style wording"],
    ["AKIA + 15 (too short)", "AKIA" + AKIA_BODY.slice(0, 15)],
    ["ghp_ bare prefix", "the ghp_ prefix marks classic PATs"],
    ["Chinese config prose", "伺服器密碼請參閱設定檔，port 8230 host 127.0.0.1。"],
    ["single-quoted key password (rule needs \"-quoted keys)", "{'password': 'hunter2secret'}"],
  ];
  for (const [name, s] of negatives) {
    it(`leaves ${name} untouched`, () => {
      expect(redactString(s)).toEqual({ text: s, masked: false });
    });
  }

  it("PEM PRIVATE header fragment ALONE -> masked (documented: the rule tolerates header-only and swallows to end-of-string — conservative by design; pinning it so any relaxation is a deliberate change)", () => {
    const s = 'log mentions "-----BEGIN RSA PRIVATE KEY----- end of log line';
    const r = redactString(s);
    expect(r.masked).toBe(true);
    expect(r.text).toContain("***");
    expect(r.text).not.toContain("PRIVATE KEY");
  });
});

// --- T3-6: cut-mid-token at EVERY rule type, both excerpt surfaces ---------
// Redact-BEFORE-slice collapses each secret to first4 + '***' + last4, so a
// cut landing 7 chars into the masked run shows AT MOST the first-4 policy
// chars — for the four literal-prefix formats (ghp_, AKIA, xoxb, '----')
// that is literally ZERO token-body characters.
type CutCase = {
  name: string;
  head: string; // ends exactly at the masked unit's first char
  secret: string; // what maskSecret receives
  tail: string;
};
const DOT = (n: number) => ".".repeat(Math.max(0, n)); // '.' is non-word (safe for \b) and outside all token alphabets except bearer's scheme text
const cutCases: CutCase[] = [
  { name: "github-pat", head: '{"api_key": "', secret: GHUP, tail: '", "z": true}' },
  { name: "aws-access-key", head: '{"aws_key": "', secret: AK, tail: '"}' },
  { name: "slack-token", head: '{"bot": "', secret: XOXB, tail: '"}' },
  { name: "bearer-token", head: "Authorization: Bearer ", secret: JWT, tail: " done" },
  { name: "json-password", head: '{"password": "', secret: PWVAL, tail: '"}' },
  { name: "pem-private-key", head: "", secret: PEM_BLOCK, tail: "" },
];
for (const cc of cutCases) {
  for (const LIMIT of [160, 2000]) {
    it(`${cc.name}: redactedExcerpt @${LIMIT} cut mid-token -> zero secret-body chars survive`, () => {
      // bearer's '.'-pad would be consumed INTO the token run (dots are in
      // TOKEN_CHARS) and shift the masked run left — prepend it before the
      // scheme word instead; '.'/space is a \b boundary for Bearer.
      const isBearer = cc.name === "bearer-token";
      const input = isBearer
        ? DOT(LIMIT - 7 - cc.head.length - 1) + " " + cc.head + cc.secret + cc.tail
        : DOT(LIMIT - 7 - cc.head.length) + cc.head + cc.secret + cc.tail;
      expect(input.length).toBeGreaterThan(LIMIT);
      const r = redactedExcerpt(input, LIMIT);
      expect(r.truncated).toBe(true);
      expect(r.masked).toBe(true);
      // chars of the secret beyond its first4, minus anything already
      // present in the surrounding scaffolding OR in the literal first-4
      // themselves (the AKIA 'K' / PEM '-' collide with body alphabets).
      const other = input.replace(cc.secret, "") + cc.secret.slice(0, 4);
      const forbidden = new Set([...cc.secret.slice(4)].filter((c) => !other.includes(c)));
      const leaked = [...r.text].filter((ch) => forbidden.has(ch));
      expect(leaked).toEqual([]);
    });
  }
}

describe("T3-6b evidence side: payloadPreview (2000-char preview) crosses every token", () => {
  const TARGET = 1993; // 2000 - 7: masked run's first4+'***' then ends exactly at the cut
  const LONGJWT = "QZ7XK4VN9RB2TF5JC0H".repeat(105).slice(0, 1980); // bearer: the token itself spans the cut
  const cases: Array<{ name: string; payload: (pad: number) => object; secret: string; anchor: string }> = [
    { name: "github-pat", secret: GHUP, anchor: GHUP.slice(0, 12), payload: (p) => ({ data: DOT(p) + GHUP }) },
    { name: "aws-access-key", secret: AK, anchor: AK.slice(0, 12), payload: (p) => ({ data: DOT(p) + AK }) },
    { name: "slack-token", secret: XOXB, anchor: XOXB.slice(0, 10), payload: (p) => ({ data: DOT(p) + XOXB }) },
    { name: "json-password", secret: PWVAL, anchor: PWVAL.slice(0, 10), payload: (p) => ({ password: DOT(p) + PWVAL }) },
    { name: "pem-private-key", secret: PEM_BLOCK, anchor: "-----BEGIN RSA", payload: (p) => ({ data: DOT(p) + PEM_BLOCK }) },
  ];
  for (const c of cases) {
    it(`${c.name}: payloadPreview.maskedText leaks zero middle chars at the 2000 cut; truncated from ORIGINAL length`, () => {
      // Dot-pad is serialized verbatim, so anchor position == pad + const:
      // probe once, shift the pad so the anchor lands exactly at TARGET.
      const probe = JSON.stringify(c.payload(1900), null, 2);
      const pad = 1900 + (TARGET - probe.indexOf(c.anchor));
      const payload = c.payload(pad);
      const full = JSON.stringify(payload, null, 2);
      expect(full.indexOf(c.anchor)).toBe(TARGET);
      expect(full.length).toBeGreaterThan(2000);
      const prev = payloadPreview(payload);
      expect(prev.truncated).toBe(true);
      expect(prev.masked).toBe(true);
      expect(prev.maskedText).not.toContain(middle(c.secret));
      // raw opt-in field stays length-capped (the default UI never renders it)
      expect(prev.text.length).toBeLessThanOrEqual(2000);
    });
  }
  it("bearer-token: a 1980-char Bearer token crossing the 2000 cut shows only first4/***/last4", () => {
    const prev = payloadPreview({ auth: `Bearer ${LONGJWT}` });
    expect(prev.truncated).toBe(true);
    expect(prev.masked).toBe(true);
    expect(prev.maskedText).toContain("Bearer QZ7X***");
    expect(prev.maskedText).not.toContain(LONGJWT.slice(100, 160));
    expect(prev.maskedText).not.toContain(LONGJWT.slice(900, 960));
  });
});

// --- T3-7: display-path audit (static grep as vitest case) ------------------
// No jsdom/@testing-library exists in this workspace (vitest env=node), so
// the audit runs over the SOURCE of every render path that can show
// payload/args/raw. Covered sinks must keep their masking call sites;
// carried gaps live in a ledger — when T4/T5 fixes one, its ledger test
// fails until the entry is removed, so the audit cannot silently drift.
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
  readdirSync(dir: URL): string[];
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");

const COVERED_SINKS: Array<[string, string, RegExp]> = [
  ["RunDetail args -> redactedExcerpt (redact-before-slice, F1)", "views/RunDetail.tsx", /redactedExcerpt\(args/],
  ["RunDetail activity <pre> renders the masked excerpt only", "views/RunDetail.tsx", /\{red\.text\}<\/pre>/],
  ["InterpretationPanel payload: maskedText default, raw only via showRaw", "views/InterpretationPanel.tsx", /\{showRaw \? prev\.text : prev\.maskedText\}/],
  ["InterpretationPanel states the raw/masked mode in the banner", "views/InterpretationPanel.tsx", /Now showing: unmasked raw text/],
  ["CF-T5.1 (F-T4-R3 upgrade: position-bound PAIRS, not occurrence counts): both evidence-value sinks render title AND child through redactString inline", "views/InterpretationPanel.tsx", /title=\{redactString\(ev\.value\)\.text\}>\{redactString\(ev\.value\)\.text\}<\/span>/g],
];
const LEDGER_CARRIED_GAPS: Array<[string, string, RegExp, string]> = [
  // CF-T5.1 CLOSED by v0.0.3.2 T5: both evidence-value sinks in
  // InterpretationPanel now render through redactString(ev.value).text
  // inline, so the two UNMASKED ledger entries were removed HERE — the
  // self-destruct mechanism this list documents (see progress.md T3 line).
  // The masked call sites are now pinned as COVERED_SINKS above instead.
];

describe("T3-7 display-path audit", () => {
  for (const [name, file, re] of COVERED_SINKS) {
    it(`covered: ${name}`, () => {
      const src = readSrc(file);
      if (re.global) {
        // F-T4-R3: a position-bound /g pin must match EVERY sink site —
        // the old occurrence-count regex stayed green on a leak where the
        // visible child interpolation went raw while only the title
        // stayed masked.
        expect((src.match(re) ?? []).length).toBeGreaterThanOrEqual(2);
      } else {
        expect(src).toMatch(re);
      }
    });
  }
  for (const [name, file, re, carry] of LEDGER_CARRIED_GAPS) {
    it(`ledger still lists: ${name} [${carry}]`, () => {
      expect(readSrc(file)).toMatch(re);
    });
  }
  it("every <pre> data block in views renders a masked expression (auto-scan of new sinks)", () => {
    const viewsDir = new URL("./views/", import.meta.url);
    const offenders: string[] = [];
    for (const f of fs.readdirSync(viewsDir).filter((n) => n.endsWith(".tsx"))) {
      const src = readSrc("views/" + f);
      for (const m of src.matchAll(/<pre[^>]*>([\s\S]{0,220}?)<\/pre>/g)) {
        if (!/red\.text|maskedText|showRaw \? prev\.text/.test(m[1])) {
          offenders.push(`${f}: <pre>${m[1].slice(0, 60)}</pre>`);
        }
      }
    }
    expect(offenders).toEqual([]);
  });

  // CF-T5.3 (T3 review F2): the <pre> scan above only covers <pre> sinks and
  // a 220-char window. Extend to <p>/<td> blocks whose interpolations name a
  // data-bearing identifier (payload / args / value / excerpt). <span>/<li>/
  // <div>/<button> children are deliberately NOT scanned (too noisy — scope
  // decision from the T3 review); that blind spot is documented in
  // docs/design-system.md §6. Every flagged expression must either carry an
  // inline masking call or appear in the allow-list BELOW with a reason —
  // the "known list" the brief prescribes.
  it("CF-T5.3: data-bearing <p>/<td> sinks in views mask inline or are allow-listed", () => {
    const viewsDir = new URL("./views/", import.meta.url);
    const SUSPECT = /payload|args|\bvalue|excerpt/i;
    const MASKED_INLINE = /redactString\(|redactedExcerpt\(|maskedText|payloadPreview\(/;
    // CF-6.2 (task-5 review F-2): matching is PER EXPRESSION, against the
    // covered-identifier rule only. The old `|| a.expr.test(block)` let one
    // allow-listed expression in a block vouch for every OTHER suspect
    // expression sharing it — an injected raw sink beside row.goalExcerpt
    // sailed through. Every flagged expression must now mask inline or match
    // an allow-list entry on its own text.
    const ALLOW_LIST: Array<{ file: string; expr: RegExp; why: string }> = [
      { file: "RunDetail.tsx", expr: /row\.goalExcerpt/,
        why: "masked at source: runModel timelineRows runs redactedExcerpt over the full goal (CF-T4.1, pinned in runModel.test.ts)" },
      { file: "RunDetail.tsx", expr: /args\.length|ARGS_EXCERPT_LEN/,
        why: "banner renders integer character counts, never args content" },
    ];
    const offenders: string[] = [];
    for (const f of fs.readdirSync(viewsDir).filter((n) => n.endsWith(".tsx"))) {
      const src = readSrc("views/" + f);
      for (const m of src.matchAll(/<(p|td)(?:\s[^>]*)?>([\s\S]*?)<\/\1>/g)) {
        const block = m[2];
        for (const e of block.matchAll(/\{([^{}]+)\}/g)) {
          // string-literal text is prose (banners), not a data chain -> strip
          // quoted contents before matching identifiers, else honest copy
          // like 「完整 payload」 reads as a sink.
          const code = e[1].replace(/"[^"]*"/g, '""').replace(/'[^']*'/g, "''");
          if (!SUSPECT.test(code) || MASKED_INLINE.test(code)) continue;
          const allowed = ALLOW_LIST.some((a) => a.file === f && a.expr.test(code));
          if (!allowed) offenders.push(`${f}: <${m[1]}>…{${e[1].trim().slice(0, 60)}}…</${m[1]}>`);
        }
      }
    }
    expect(offenders, `unmasked data sink (or allow-list drift) -> ${offenders.join(" | ")}`).toEqual([]);
  });
});

// CF-T5.2 (T3 review): LEFT-BOUNDARY PIN, not a fix. The whole-token rules
// anchor with \b, so a credential glued behind word chars ('keyZghp_…') has
// no boundary before the prefix and renders UNCHANGED. Fixing it would mean
// dropping \b and over-masking prose (violates the 誤刪率 discipline of
// Review Focus 4) — pinned here so any relaxation of the rule is deliberate.
describe("CF-T5.2 glued-prefix pin (known \\b limitation)", () => {
  it("glued-prefix ghp_: 'keyZ' + full PAT -> renders UNCHANGED (no \\b before the token)", () => {
    const s = "keyZ" + GH;
    expect(redactString(s)).toEqual({ text: s, masked: false });
  });
  it("same token with a word boundary before it -> masked (boundary is what disables the rule)", () => {
    const r = redactString("keyZ " + GH);
    expect(r.masked).toBe(true);
    expect(r.text).not.toContain(GH36);
  });
});
