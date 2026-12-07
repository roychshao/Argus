// TaskHierarchy.test.ts — v0.0.9 H2 rendered-UI pins (instruction §2.4:
// "Test both derived data and rendered UI"; node-only repo discipline —
// vitest env=node, render asserts ride react-dom/server's
// renderToStaticMarkup, exercising the real first-paint useState).
//
// The F-1 law this file exists to hold: the section consumes ONLY the
// fact-gated `tasks` key — no methodology/rail input reaches it. The
// fixtures below are plain detail objects; several deliberately carry
// methodology:"unrecognized" + recognition:"unrecognized" to PROVE the
// face renders on the generic arm (the audit's owner question).
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import TaskHierarchy from "./TaskHierarchy";
import type {
  RunDetail, TaskContainmentEdge, TaskEvidenceOccurrence, TaskNode,
  TaskProjection,
} from "../api";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};

const T = (s: number) => `2026-12-06T00:0${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}+00:00`;

const ev = (seq: number, over: Partial<TaskEvidenceOccurrence> = {}): TaskEvidenceOccurrence => ({
  event_id: `e-${seq}`, run_id: "run-1", seq, occurred_at: T(seq * 10),
  raw_ref: `raw://h/e-${seq}`, ...over,
});

const mk = (task_id: string, over: Partial<TaskNode> = {}): TaskNode => ({
  task_id, source_kind: "worker_spawned", run_id: "run-1",
  status: "done", worker_id: task_id.replace(/^worker:/, ""),
  title: `goal of ${task_id}`, evidence: [ev(1)], ...over,
});

const e = (child: string, parent_ref: string, over: Partial<TaskContainmentEdge> = {}): TaskContainmentEdge => ({
  child_task_id: child, parent_ref,
  parent_target_kind: over.parent_task_id ? "task" : "unresolved",
  basis: "trace.parent_worker_id — session-FK carrier from the normalizer walk (the only deterministic containment source; hierarchy is never inferred from names, order, or proximity)",
  evidence: ev(2, { worker_id: child.replace(/^worker:/, "") }),
  ...over,
});

const detail = (tasks?: TaskProjection, method = "unrecognized"): RunDetail => ({
  run_id: "run-1", title: "R", started: T(0), methodology: method,
  recognition: method === "unrecognized" ? "unrecognized" : "recognized",
  stages: [], tasks,
});

const render = (d: RunDetail) =>
  renderToStaticMarkup(createElement(TaskHierarchy, { detail: d }));

// ------------------------------------------------------------ empty states
describe("empty / partial states — the §2.3 sentences, on EVERY methodology", () => {
  for (const method of ["unrecognized", "superpowers"] as const) {
    it(`absent tasks key renders the stated absence (${method} arm alike — fact gate)`, () => {
      const html = render(detail(undefined, method));
      expect(html).toContain("No task data observed for this run.");
      expect(html).not.toMatch(/task-node|task-tree|task-list-table/);
    });
  }
  it("tasks with NO hierarchy fact: standalone rows + the distinct NOT-recorded line", () => {
    const html = render(detail({ items: [mk("worker:a"), mk("worker:b")], containment_edges: [] }));
    expect(html).toContain("Tasks observed — no hierarchy relationship recorded.");
    expect(html).toContain("goal of worker:a");
    expect(html).toContain("goal of worker:b");
    // the two §2.2 states never share a sentence
    expect(html).not.toContain("No task data observed");
  });
  it("every observed run states the dependency law once — separate from containment", () => {
    const html = render(detail({ items: [mk("worker:p"), mk("worker:c")], containment_edges: [
      e("worker:c", "p", { parent_task_id: "worker:p" })], }));
    expect(html).toContain("Dependencies: Not observed");
    // and containment never borrows the dependency channel
    expect(html).toContain("contained in");
  });
});

// ---------------------------------------------------------------- tree face
describe("tree face — containment only, provenance, no invented edges", () => {
  const parented = detail({
    items: [
      mk("worker:m"), mk("worker:c1", { status: "interrupted" }),
      mk("worker:c2", { status: "unknown" }),
    ],
    containment_edges: [
      e("worker:m", "run-1", { parent_target_kind: "run_root" }),
      e("worker:c1", "m", { parent_task_id: "worker:m" }),
      e("worker:c2", "m", { parent_task_id: "worker:m" }),
    ],
    anomalies: [{ type: "duplicate_task_identifier", task_ids: ["worker:c2"],
      detail: "worker stream carried two worker_spawned events" }],
  });

  it("children nest as LIST ITEMS under the parent — indented nested rows, never a graph", () => {
    const html = render(parented);
    expect((html.match(/data-testid="task-node"/g) ?? []).length).toBe(3);
    // nested <ul aria-label="Child tasks"> carries the two children
    expect(html).toContain('aria-label="Child tasks"');
    // depth reaches the DOM only through the --th-depth custom property
    expect(html).toContain("--th-depth:1");
    // containment connector glyph + word (shape + text, §2.3)
    expect(html).toContain("└");
    expect(html).toContain("contained in");
  });

  it("status faces are dot+WORD: interrupted never reads Completed, unknown reads Not observed", () => {
    const html = render(parented);
    expect(html).toContain("Interrupted");
    expect(html).toContain("Not observed");
    expect(html).toContain("Completed");
    expect(html).toMatch(/task status: interrupted/);
    // 3 rows, exactly one "Completed" in the TREE face. M4 (owner ruling
    // 2026-12-07): the always-rendered companion table repeats every badge
    // once more later in the DOM — the count is scoped to the tree face
    // (everything before the table marker), the law "never folded" holds.
    const treeFace = html.slice(0, html.indexOf("task-list-table"));
    expect((treeFace.match(/>Completed</g) ?? []).length).toBe(1);
  });

  it("anomalies surface with their facts, not as a crash or a repair", () => {
    const html = render(parented);
    expect(html).toContain("duplicate_task_identifier");
    expect(html).toContain("One task identity was stated by more than one event");
    expect(html).toContain("worker stream carried two worker_spawned events");
    expect(html).toContain("worker:c2");
  });

  it("unresolved parent ships the VERBATIM recorded ref with provenance — never hidden", () => {
    const html = render(detail({
      items: [mk("worker:w")],
      containment_edges: [e("worker:w", "ghost-session", { parent_target_kind: "unresolved" })],
    }));
    expect(html).toContain("ghost-session");
    expect(html).toContain("relationship target not observed");
    expect(html).toContain("data-testid=\"task-edges\"");
  });

  it("run-root parent annotates without inventing a root task node", () => {
    const html = render(detail({
      items: [mk("worker:k")],
      containment_edges: [e("worker:k", "run-1", { parent_target_kind: "run_root" })],
    }));
    expect(html).toContain("recorded parent is the run root — a worker lane, never a task");
    expect((html.match(/data-testid="task-node"/g) ?? []).length).toBe(1);
  });

  it("cyclic facts stay listed and flagged — no nesting, no vanished node", () => {
    const html = render(detail({
      items: [mk("worker:a"), mk("worker:b")],
      containment_edges: [
        e("worker:a", "b", { parent_task_id: "worker:b" }),
        e("worker:b", "a", { parent_task_id: "worker:a" })],
      anomalies: [{ type: "cyclic_containment", task_ids: ["worker:a", "worker:b"],
        detail: "parent references form a loop" }],
    }));
    expect((html.match(/data-testid="task-node"/g) ?? []).length).toBe(2);
    expect((html.match(/data-testid="task-cycle-flag"/g) ?? []).length).toBe(2);
    expect(html).toContain("loop");
  });

  it("conflicting parent references: both edges ride, no parent chosen", () => {
    const html = render(detail({
      items: [mk("worker:w")],
      containment_edges: [e("worker:w", "p1"), e("worker:w", "p2")],
    }));
    expect(html).toContain("conflicting parent references recorded");
    expect(html).toContain("p1");
    expect(html).toContain("p2");
  });

  it("dual TASK-kind conflict (P-093): child standalone, BOTH parent legs annotated", () => {
    // h2-review finding 1: every shipped conflict fixture paired
    // UNRESOLVED-kind edges — this is the two-resolved-task-parents face,
    // rendered from the exact wire projection derive_tasks ships for a
    // two-spawn conflict (verbatim parent refs + provenance, anomaly
    // surfaced, NEVER repaired into a first-edge guess).
    const html = render(detail({
      items: [mk("worker:p1", { title: "Plan the split" }),
        mk("worker:p2", { title: "Rescue the branch" }), mk("worker:w")],
      containment_edges: [
        e("worker:w", "p1", { parent_task_id: "worker:p1",
          evidence: ev(1, { event_id: "e-1", worker_id: "w" }) }),
        e("worker:w", "p2", { parent_task_id: "worker:p2",
          evidence: ev(4, { event_id: "e-4", worker_id: "w" }) })],
      anomalies: [{ type: "conflicting_parent_reference", task_ids: ["worker:w"],
        detail: "worker stream carries conflicting trace.parent_worker_id values" }],
    }));
    // three visible rows, ZERO nesting: no parent adopted the conflicted child
    expect((html.match(/data-testid="task-node"/g) ?? []).length).toBe(3);
    expect(html).not.toContain('aria-label="Child tasks"');
    // the data-quality note rides the row — both edges kept, none chosen
    expect(html).toContain('data-testid="task-conflict-flag"');
    expect(html).toContain("both edges are kept, no parent is chosen");
    // BOTH parents surfaced verbatim with their edge rows on the FIRST paint
    expect((html.match(/data-testid="task-edges"/g) ?? []).length).toBe(1);
    expect((html.match(/class="th-edgerow/g) ?? []).length).toBe(2);
    expect(html).toContain("parent task Plan the split");
    expect(html).toContain("parent task Rescue the branch");
    expect(html).toContain("p1");
    expect(html).toContain("p2");
    // and the anomaly copy renders — observation-only wording (§14: EN, no parens)
    expect(html).toContain("conflicting_parent_reference");
    expect(html).toContain("A worker stream recorded more than one parent value");
  });

  it("a worker with no worker_id attribution says so — never a guess", () => {
    const html = render(detail({
      items: [mk("marker:evt-9", { source_kind: "stage_marker", worker_id: undefined,
        title: undefined })],
      containment_edges: [],
    }));
    expect(html).toContain("worker Not observed");
    expect(html).toContain("Task title Not observed");
    expect(html).toContain("marker:evt-9");
  });

  it("no timing evidence renders Timing Not observed — never 0, never blank", () => {
    const html = render(detail({
      items: [mk("worker:t", { evidence: [ev(1, { occurred_at: null })] })],
      containment_edges: [],
    }));
    expect(html).toContain("Timing Not observed");
    expect(html).not.toMatch(/data-testid="task-timing"[^>]*>0</);
  });
});

// ------------------------------------------------------- disclosures/faces
describe("progressive disclosure + compact companion face", () => {
  it("one tree face on first paint: nested rows + the companion table ride the DOM — no toggle", () => {
    // M4 re-pin (owner ruling 2026-12-07 "把tree選項直接拿掉就好了"): the
    // Tree|List toggle affordance is REMOVED. Former pins here asserted
    // the two mode buttons + the tree-active aria-pressed first paint and
    // the table shipping UNRENDERED; truth now: BOTH faces are always
    // rendered (the band in theme.css flips visibility — lanes pattern),
    // and no mode affordance exists at all.
    const html = render(detail({ items: [mk("worker:a")], containment_edges: [] }));
    expect(html).toContain('data-testid="task-tree"');
    expect(html).toContain("task-list-table");
    expect(html).not.toMatch(/task-mode-tree|task-mode-list|aria-pressed/);
    expect(html).toContain("rows list recorded containment only");
  });
  it("M4 REGRESSION — the misleading toggle affordance is gone while nesting rows still render", () => {
    // owner ruling 2026-12-07: "把tree選項直接拿掉就好了" — the Tree|List
    // toggle sold two faces as different views of different content; the
    // facts are identical, so the affordance itself was the lie. This pin
    // holds BOTH halves: no interactive toggle named "Tree"/"List" may
    // ever come back, and the containment nesting (F-1 law) keeps its
    // rendered rows.
    const html = render(detail({
      items: [mk("worker:m"), mk("worker:c")],
      containment_edges: [e("worker:c", "m", { parent_task_id: "worker:m" })],
    }));
    // no button (interactive element) whose text is Tree or List, and no
    // mode-toggle machinery of any kind:
    expect(html).not.toMatch(/<(button|a)\b[^>]*>\s*(Tree|List)\s*<\/(button|a)>/);
    expect(html).not.toMatch(/task-mode-|aria-pressed/);
    // nesting still renders: parent + indented child under "Child tasks",
    // depth on the CSS carrier, connector glyph + word intact.
    expect((html.match(/data-testid="task-node"/g) ?? []).length).toBe(2);
    expect(html).toContain('aria-label="Child tasks"');
    expect(html).toContain("--th-depth:1");
    expect(html).toContain("└");
  });
  it("subtree toggles and row disclosures ship aria-expanded (keyboard state)", () => {
    const html = render(detail({
      items: [mk("worker:m"), mk("worker:c", { status: "running" })],
      containment_edges: [e("worker:c", "m", { parent_task_id: "worker:m" })],
    }));
    expect((html.match(/aria-expanded="false"/g) ?? []).length).toBeGreaterThanOrEqual(2);
    expect(html).toContain("data-testid=\"task-subtree-toggle\"");
    // running pulse face exists (shape channel), word is Running (text)
    expect(html).toContain(">Running<");
    expect(html).toContain("animate-pulse");
  });
  it("the header counts state observed facts, not a graph claim", () => {
    const html = render(detail({
      items: [mk("worker:m"), mk("worker:c")],
      containment_edges: [e("worker:c", "m", { parent_task_id: "worker:m" })],
    }));
    expect(html).toContain("2 tasks");
    expect(html).toContain("1 containment edge recorded");
  });
  it("narrow face: CSS band flips it, zero width branching (M4: tree DOM always rides along)", () => {
    // M4 refresh (owner ruling 2026-12-07): the visible narrow face is the
    // flat companion via the theme.css band; the nested rows keep their
    // CSS indent carrier because the tree face is ALWAYS rendered.
    const html = render(detail({ items: [mk("worker:a")], containment_edges: [] }));
    expect(html).toContain("th-line");
    // no JS measurement primitives in the component source at all:
    const code = fs.readFileSync(new URL("./TaskHierarchy.tsx", import.meta.url), "utf8");
    expect(code).not.toMatch(/innerWidth|matchMedia|useViewportWidth/);
  });
});
