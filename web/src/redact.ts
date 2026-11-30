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
    name: "json-password",
    re: /("password"\s*:\s*")([^"]*)(")/gi,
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
    name: "aws-access-key",
    re: /\bAKIA[0-9A-Z]{16}\b(?!["A-Z0-9])/g,
    repl: (m) => maskSecret(m),
  },
  {
    // GitHub classic PAT: ghp_ + exactly 36 alphanumerics.
    name: "github-pat",
    re: /\bghp_[A-Za-z0-9]{36}\b(?!["A-Za-z0-9])/g,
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
