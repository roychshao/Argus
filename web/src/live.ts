// SSE live client (Task 7 / v0.0.3 blade 7).
//
// Connects an EventSource to `<endpoint>/api/v1/stream` (endpoint '' == same
// origin). Frames carry `id:` = canonical event_id and data = StreamEvent
// {event_id, run_id, seq, kind}. Reconnect discipline:
//   * transient error while the browser is still auto-retrying (readyState
//     CONNECTING) is left to EventSource itself — it resends Last-Event-ID
//     and the backend ring replays strictly-after that id (sse.py R-K);
//   * a fatal close (readyState CLOSED) is retried by us with exponential
//     backoff 1s -> 2s -> ... capped at 30s; a fresh EventSource carries no
//     Last-Event-ID header (browsers only send it on *automatic* reconnects),
//     so a fatal-close backlog gap must be recovered another way. The
//     refetch-based views (RunsList) self-heal via onFrame -> invalidate;
//     RunDetail's RAW-EVENTS stream is append-only (v0.0.16 F1) and does NOT
//     self-heal, so App bumps the tick on the onStatus -> "live" transition
//     (needsResync) to refetch + append the missed events after the cursor.
//     Never by fake row insertion.
//   * on any successful open the backoff resets to 1s.

export type LiveStatus = "connecting" | "live" | "offline";

export interface StreamFrame {
  event_id: string;
  run_id: string;
  seq: number;
  kind: string;
}

export interface LiveHandle {
  close(): void;
}

interface ESLike {
  onopen: (() => void) | null;
  onmessage: ((ev: { data: string; lastEventId?: string }) => void) | null;
  onerror: (() => void) | null;
  close(): void;
  readonly readyState: number; // 0 CONNECTING, 1 OPEN, 2 CLOSED
}

export interface LiveOptions {
  onFrame: (frame: StreamFrame) => void;
  onStatus?: (status: LiveStatus) => void;
  // Injectable for unit tests (node has no EventSource).
  eventSourceFactory?: (url: string) => ESLike;
  setTimeoutImpl?: (fn: () => void, ms: number) => unknown;
  clearTimeoutImpl?: (h: unknown) => void;
  backoffStartMs?: number;
  backoffMaxMs?: number;
}

export const BACKOFF_START_MS = 1000;
export const BACKOFF_MAX_MS = 30000;

export const streamUrl = (endpoint: string): string =>
  endpoint.replace(/\/+$/, "") + "/api/v1/stream";

export function connectLive(endpoint: string, opts: LiveOptions): LiveHandle {
  const factory =
    opts.eventSourceFactory ??
    ((url: string) => new EventSource(url) as unknown as ESLike);
  const schedule =
    opts.setTimeoutImpl ?? ((fn, ms) => setTimeout(fn, ms) as unknown);
  const cancel = opts.clearTimeoutImpl ?? ((h) => clearTimeout(h as never));
  const startMs = opts.backoffStartMs ?? BACKOFF_START_MS;
  const maxMs = opts.backoffMaxMs ?? BACKOFF_MAX_MS;

  let closed = false;
  let es: ESLike | null = null;
  let timer: unknown = null;
  let delay = startMs;
  let tookOver = false; // gave up on the browser's auto-reconnect already
  let lastEventId: string | null = null; // informational: what we already saw

  const setStatus = (s: LiveStatus) => opts.onStatus?.(s);

  const open = () => {
    if (closed) return;
    setStatus("connecting");
    es = factory(streamUrl(endpoint));
    es.onopen = () => {
      delay = startMs; // a healthy stream resets the backoff
      tookOver = false;
      setStatus("live");
    };
    es.onmessage = (ev) => {
      const id = ev.lastEventId ?? null;
      if (id) lastEventId = id;
      let frame: StreamFrame;
      try {
        frame = JSON.parse(ev.data) as StreamFrame;
      } catch {
        return; // malformed frame: ignore, the JSON pages are the truth
      }
      if (frame && typeof frame.event_id === "string") opts.onFrame(frame);
    };
    es.onerror = () => {
      if (closed) return;
      if (es && es.readyState === 1) return; // spurious error while OPEN: ignore
      if (es && es.readyState === 0 && !tookOver) {
        // first blip: let the browser's automatic reconnect ride — it resends
        // Last-Event-ID and the backend ring replays strictly-after (R-K)
        tookOver = true;
        setStatus("connecting");
        return;
      }
      // second failure or a hard CLOSED: own the retry with 1s -> 30s backoff
      es?.close();
      es = null;
      setStatus("offline");
      if (timer === null) {
        timer = schedule(() => {
          timer = null;
          tookOver = false;
          open();
        }, delay);
        delay = Math.min(delay * 2, maxMs);
      }
    };
  };

  open();

  return {
    close() {
      closed = true;
      if (timer !== null) {
        cancel(timer);
        timer = null;
      }
      es?.close();
      es = null;
      setStatus("offline");
      void lastEventId;
    },
  };
}
