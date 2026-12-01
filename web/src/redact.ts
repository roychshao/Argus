// Display-layer redaction (audit S3, v0.0.3.1 blade 2).
// Pure function: masks COMMON CREDENTIAL FORMATS ONLY before text is shown.
// The caller keeps the original string (raw/copy paths opt back in), so this
// is display masking, not data mutation. Scope discipline: nothing outside
// the listed formats is touched — no URL query redaction, no heuristics on
// arbitrary words (negative corpus in redact.test.ts pins this).

export interface Redaction {
  text: string;
  masked: boolean;
}

// Mask rule: keep first 4 + last 4 chars, '***' in the middle (length-
// preserving-ish). Short secrets where 4+4 would leak most of the value
// collapse to a bare mask.
function maskSecret(secret: string): string {
  if (secret.length <= 8) return "***";
  return `${secret.slice(0, 4)}***${secret.slice(-4)}`;
}

interface Rule {
  name: string;
  re: RegExp;
  repl: (match: string, ...groups: unknown[]) => string;
}

const TOKEN_CHARS = "A-Za-z0-9._~+/=-";

const RULES: readonly Rule[] = [
  {
    // PEM private key blocks (header + body + footer; header-only tolerated).
    name: "pem-private-key",
    re: /-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|$)/g,
    repl: (m) => maskSecret(m),
  },
  {
    // JSON-ish "password": "value" — key stays visible, value masked.
    // v0.0.3.2 T3: the value class accepts \" escape pairs (a bare [^"]*
    // stopped at an escaped quote and rendered the value tail raw — pinned
    // by the escaped-quote RED test in redact.test.ts).
    name: "json-password",
    re: /("password"\s*:\s*")((?:[^"\\]|\\.)*)(")/gi,
    repl: (_m, prefix, value) => `${String(prefix)}${maskSecret(String(value))}"`,
  },
  {
    // Bearer <token>. Entropy gate: >=16 chars of token alphabet AND at
    // least one digit, so prose like "the Bearer certificate expires" or a
    // long dictionary word after "Bearer " is never hit.
    name: "bearer-token",
    re: new RegExp(
      `\\b(Bearer\\s+)(?=[${TOKEN_CHARS}]{16,}([^${TOKEN_CHARS}]|$))(?=[${TOKEN_CHARS}]*\\d)([${TOKEN_CHARS}]+)`,
      "gi",
    ),
    repl: (_m, prefix, _edge, token) => String(prefix) + maskSecret(String(token)),
  },
  {
    // AWS access key id: AKIA + exactly 16 upper/digits, not longer runs.
    // (The trailing guard lists only RUN-CONTINUATION chars: quoting it out
    // of JSON — a `"` after the key — must NOT disable masking; final-fix
    // blade removed `"` here and below, found by the cut-mid-secret test:
    // every token embedded in JSON args ends with a quote.)
    name: "aws-access-key",
    re: /\bAKIA[0-9A-Z]{16}(?![A-Z0-9])/g,
    repl: (m) => maskSecret(m),
  },
  {
    // GitHub classic PAT: ghp_ + exactly 36 alphanumerics.
    // CF-T5.2 KNOWN LIMITATION (pinned, NOT fixed — contract rules): a glued
    // prefix eats the \b and the token renders raw — see the pin test
    // "glued-prefix ghp_" in redact.test.ts.
    name: "github-pat",
    re: /\bghp_[A-Za-z0-9]{36}(?![A-Za-z0-9])/g,
    repl: (m) => maskSecret(m),
  },
  {
    // Slack app/bot/user token: xox[baprs]- + >=10 token chars.
    name: "slack-token",
    re: /\bxox[baprs]-[A-Za-z0-9-]{10,}\b/g,
    repl: (m) => maskSecret(m),
  },
];

export function redactString(s: string): Redaction {
  let text = s;
  for (const rule of RULES) {
    text = text.replace(rule.re, rule.repl);
  }
  return { text, masked: text !== s };
}

// Redact-BEFORE-slice excerpt (final review F1). Masking MUST run on the
// FULL string first, then cut: slice-then-mask lets an excerpt boundary
// land inside a credential, and the truncated remnant (`ghp_` + a few body
// chars) can never match the whole-token regexes — it would render raw.
// Length behaviour: maskSecret collapses secret middles to '***', so the
// masked string is usually SHORTER than the input; a fixed char window can
// therefore cover slightly MORE original prose than the same window on the
// raw string — it can never expose more secret than the mask policy itself
// (first4/*** / last4). `truncated` is measured on the ORIGINAL length so
// excerpt banners stay honest even when masking shrank the text.
export function redactedExcerpt(s: string, limit: number): Redaction & { truncated: boolean } {
  const red = redactString(s);
  const truncated = s.length > limit;
  return { text: truncated ? red.text.slice(0, limit) : red.text, masked: red.masked, truncated };
}
