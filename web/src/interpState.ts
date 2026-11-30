// CT2 (blade-7 review w1): the interpretation panel must tell an honest
// "no records yet" apart from "the fetch FAILED". Pure classifier so the
// three-state rule lives in one place and gets a direct vitest case.
//
//   error != null                 -> "error"        (解讀記錄載入失敗 + retry)
//   data null/undefined           -> "absent"       (尚未辨識)
//   current null && history []    -> "absent"       (尚未辨識 — genuine empty)
//   current null && history non[] -> "history-only" (chain readable, no latest)
//   else                          -> "current"

import type { InterpretationResponse } from "./api";

export type InterpState =
  | { kind: "error" }
  | { kind: "absent" }
  | { kind: "history-only" }
  | { kind: "current" };

export function classifyInterp(
  error: string | null | undefined,
  data: InterpretationResponse | null | undefined,
): InterpState {
  if (error != null) return { kind: "error" };
  if (!data) return { kind: "absent" };
  if (data.current === null && data.history.length === 0) return { kind: "absent" };
  if (data.current === null) return { kind: "history-only" };
  return { kind: "current" };
}
