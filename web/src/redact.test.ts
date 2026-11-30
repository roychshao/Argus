// vitest: display-layer redaction (audit S3 / Task 2) — dual-direction corpus:
// every common credential format MUST be masked, and ordinary English /
// Chinese / JSON-config / base64-looking prose MUST pass through untouched
// (誤刪率 discipline, Review Focus 4).

import { describe, it, expect } from "vitest";
import { redactString } from "./redact";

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
