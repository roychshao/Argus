import { useEffect, useState } from "react";
import { listRuns, type RunSummary } from "../api";
import { useDatasourceEntries, useDatasourceTab } from "../endpointSync";

export default function WorkflowDemo() {
  const datasources = useDatasourceEntries();
  const [active] = useDatasourceTab();
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [selectedRun, setSelectedRun] = useState<RunSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ds = datasources[active];

  useEffect(() => {
    if (!ds) return;
    
    const fetchRuns = async () => {
      setLoading(true);
      setError(null);
      try {
        const page = await listRuns(ds, { limit: 10 });
        setRuns(page.items);
        if (page.items.length > 0 && !selectedRun) {
          setSelectedRun(page.items[0]);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    };

    void fetchRuns();
  }, [ds]);

  if (!ds) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold mb-4">Workflow Demo</h1>
        <div className="card p-6 text-center text-ink-soft">
          No datasource configured — add one on the Datasources page.
        </div>
      </div>
    );
  }

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Workflow Demo</h1>
      <p className="text-ink-soft mb-6">
        Visualize the workflow stages and execution flow for each run.
      </p>

      {error && (
        <div className="card p-4 mb-4 text-error">
          Error: {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Run list */}
        <div className="card p-4">
          <h2 className="font-semibold mb-3">Select a Run</h2>
          {loading ? (
            <div className="text-ink-soft">Loading runs...</div>
          ) : runs.length === 0 ? (
            <div className="text-ink-soft">No runs available</div>
          ) : (
            <div className="flex flex-col gap-2">
              {runs.map((run) => (
                <button
                  key={run.run_id}
                  onClick={() => setSelectedRun(run)}
                  className={`text-left p-3 rounded border transition-colors ${
                    selectedRun?.run_id === run.run_id
                      ? "bg-accent-soft border-accent"
                      : "border-border hover:bg-surface-muted"
                  }`}
                >
                  <div className="font-semibold text-sm">{run.title || "Untitled"}</div>
                  <div className="text-xs text-ink-soft mt-1 font-mono">{run.run_id}</div>
                  {run.project && (
                    <div className="mt-2">
                      <span className="chip text-xs" style={{ backgroundColor: "var(--color-accent-soft)" }}>
                        {run.project}
                      </span>
                    </div>
                  )}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Workflow visualization */}
        <div className="card p-4 lg:col-span-2">
          <h2 className="font-semibold mb-3">Workflow Stages</h2>
          {!selectedRun ? (
            <div className="text-ink-soft">Select a run to view its workflow</div>
          ) : (
            <div className="space-y-4">
              <div>
                <div className="text-sm font-semibold mb-2">{selectedRun.title || "Untitled"}</div>
                <div className="text-xs text-ink-soft font-mono">{selectedRun.run_id}</div>
              </div>

              {/* Workflow diagram - SVG-based flowchart */}
              <div className="mt-4">
                <svg width="100%" height="120" viewBox="0 0 800 120" className="workflow-diagram">
                  {/* Stage 1: Plan */}
                  <g>
                    <rect x="50" y="30" width="180" height="60" rx="8" 
                          fill="var(--color-accent-soft)" 
                          stroke="var(--color-accent)" 
                          strokeWidth="2"/>
                    <text x="140" y="55" textAnchor="middle" 
                          fill="var(--color-ink)" 
                          fontSize="16" 
                          fontWeight="600">Plan</text>
                    <text x="140" y="75" textAnchor="middle" 
                          fill="var(--color-ink-soft)" 
                          fontSize="12">Analysis & Design</text>
                  </g>
                  
                  {/* Arrow 1→2 */}
                  <line x1="230" y1="60" x2="310" y2="60" 
                        stroke="var(--color-border)" 
                        strokeWidth="2" 
                        markerEnd="url(#arrowhead)"/>
                  
                  {/* Stage 2: Execute */}
                  <g>
                    <rect x="310" y="30" width="180" height="60" rx="8" 
                          fill="var(--color-accent-soft)" 
                          stroke="var(--color-accent)" 
                          strokeWidth="2"/>
                    <text x="400" y="55" textAnchor="middle" 
                          fill="var(--color-ink)" 
                          fontSize="16" 
                          fontWeight="600">Execute</text>
                    <text x="400" y="75" textAnchor="middle" 
                          fill="var(--color-ink-soft)" 
                          fontSize="12">Implementation</text>
                  </g>
                  
                  {/* Arrow 2→3 */}
                  <line x1="490" y1="60" x2="570" y2="60" 
                        stroke="var(--color-border)" 
                        strokeWidth="2" 
                        markerEnd="url(#arrowhead)"/>
                  
                  {/* Stage 3: Verify */}
                  <g>
                    <rect x="570" y="30" width="180" height="60" rx="8" 
                          fill="var(--color-accent-soft)" 
                          stroke="var(--color-accent)" 
                          strokeWidth="2"/>
                    <text x="660" y="55" textAnchor="middle" 
                          fill="var(--color-ink)" 
                          fontSize="16" 
                          fontWeight="600">Verify</text>
                    <text x="660" y="75" textAnchor="middle" 
                          fill="var(--color-ink-soft)" 
                          fontSize="12">Testing & Review</text>
                  </g>
                  
                  {/* Arrow marker definition */}
                  <defs>
                    <marker id="arrowhead" markerWidth="10" markerHeight="10" 
                            refX="9" refY="3" orient="auto" markerUnits="strokeWidth">
                      <polygon points="0 0, 10 3, 0 6" fill="var(--color-border)" />
                    </marker>
                  </defs>
                </svg>
              </div>

              {/* Run details */}
              <div className="grid grid-cols-2 gap-4 mt-4">
                <div className="p-3 bg-surface-muted rounded">
                  <div className="text-xs text-ink-soft mb-1">Status</div>
                  <div className="font-semibold">{selectedRun.status}</div>
                </div>
                <div className="p-3 bg-surface-muted rounded">
                  <div className="text-xs text-ink-soft mb-1">Progress</div>
                  <div className="font-semibold">
                    {selectedRun.stages_done} / {selectedRun.stages_total}
                  </div>
                </div>
                <div className="p-3 bg-surface-muted rounded">
                  <div className="text-xs text-ink-soft mb-1">Runtime</div>
                  <div className="font-semibold">{selectedRun.runtime || "N/A"}</div>
                </div>
                <div className="p-3 bg-surface-muted rounded">
                  <div className="text-xs text-ink-soft mb-1">Duration</div>
                  <div className="font-semibold">
                    {selectedRun.duration_ms ? `${Math.round(selectedRun.duration_ms / 1000)}s` : "N/A"}
                  </div>
                </div>
              </div>

              {/* Workflow description */}
              <div className="mt-4 p-4 bg-surface rounded border border-border">
                <h3 className="font-semibold mb-2">Workflow Description</h3>
                <p className="text-sm text-ink-soft">
                  This demo shows a typical 3-stage workflow: Plan → Execute → Verify.
                  Each stage represents a phase in the execution lifecycle. The visualization
                  helps understand the flow and progress of each run.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
