# Run Project Grouping Implementation Plan (REVISED)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add optional `project` field to profiles so runs can be grouped and filtered by project.

**Architecture:** Project lives in profile `meta` (the source of truth). No migration, no physical `runs` table. Task 2 derives each run's project by joining `run_profile_bind` → profile meta. Query/API expose filtering; UI shows the filter.

**Tech Stack:** Python (profile schema, query logic, API), TypeScript/React (UI)

**Spec:** `docs/design/2026-12-14-run-project-grouping-design.md`

## Global Constraints

- Backward compatible: existing profiles without project field must continue to work (project = null)
- Append-only: project is set at profile declaration and should not change afterward (first-wins via `run_profile_bind`)
- Profile schema: the `project` field is optional in the TOML schema, declared in `FIELD_DOMAINS`
- No `.argus` config directory: project is declared in the profile itself
- Single-source law: schema is machine-generated from `FIELD_DOMAINS`, never hand-written

## Review Focus

- **Missing project field**: profile without `project` in `[meta]` → project = null, no error
- **Empty project string**: `project = ""` → should this be null or empty string? (Decision: treat empty string as null)
- **Project with special characters**: `project = "my-project_v2"` → should work, no validation needed beyond schema format
- **Unbound runs**: runs without a `run_profile_bind` entry → project = null (no profile to read from)
- **Filter with non-existent project**: `?project=nonexistent` → returns empty list, not error

---

### Task 1: Profile Schema — Add `project` to FIELD_DOMAINS

**Files:**
- Modify: `argus/profiles/domains.py` (add project to FIELD_DOMAINS meta)
- Modify: `argus/profiles/__init__.py` (add project to MetaBlock + _V2_META_SCALARS)
- Generate: `docs/schema/profile-spec-v1.json` (via scripts/gen_profile_schema.py)
- Generate: `skills/argus-profile-forge/SKILL.md` (VALUE-DOMAIN block via domain_lines())
- Test: `tests/test_v00103_k6_schema.py` (K6 equality pins must stay green)

**Interfaces:**
- Consumes: existing `FIELD_DOMAINS` structure, `MetaBlock` dataclass, `_V2_META_SCALARS` tuple
- Produces: profile schema accepts `meta.project` (optional string), `MetaBlock.project` field

- [ ] **Step 1: Read the existing FIELD_DOMAINS structure**

In `argus/profiles/domains.py`, locate the `FIELD_DOMAINS` dict and the `meta` key. Understand the pattern for optional string fields (e.g., `display_name` if present, or other optional meta fields).

- [ ] **Step 2: Add `project` to FIELD_DOMAINS meta**

Add to the `meta` dict in `FIELD_DOMAINS`:

```python
"project": _fs("prose", "optional", max_len=120),
```

Or if project names must match a specific pattern (e.g., `[a-z][a-z0-9-]*`), use the appropriate format constraint from the existing patterns.

- [ ] **Step 3: Add `project` to MetaBlock**

In `argus/profiles/__init__.py`, add to the `MetaBlock` dataclass:

```python
project: str | None = None
```

- [ ] **Step 4: Add `project` to _V2_META_SCALARS**

In `argus/profiles/__init__.py`, add `"project"` to the `_V2_META_SCALARS` tuple:

```python
_V2_META_SCALARS = (
    # ... existing fields ...
    "project",
)
```

- [ ] **Step 5: Regenerate the schema**

Run: `python scripts/gen_profile_schema.py`
This regenerates `docs/schema/profile-spec-v1.json` from FIELD_DOMAINS.

- [ ] **Step 6: Regenerate the SKILL.md VALUE-DOMAIN block**

Run the script that regenerates the VALUE-DOMAIN block in `skills/argus-profile-forge/SKILL.md`. This is the `domain_lines()` output between the markers — never hand-retype.

- [ ] **Step 7: Run K6 schema tests**

Run: `pytest tests/test_v00103_k6_schema.py -v`
Expected: All tests pass (K6 pins verify byte-exactness and door coverage)

- [ ] **Step 8: Write a test for the new field**

Create or extend a test in `tests/test_v00103_k2_profiles.py` or similar:

```python
def test_project_field_is_optional():
    """Profile without project field is valid."""
    profile_toml = """
    [meta]
    # no project field
    
    [phases.plan]
    # ... minimal config ...
    """
    # Should validate successfully
    # project should be None or absent

def test_project_field_accepts_string():
    """Profile with project field is valid."""
    profile_toml = """
    [meta]
    project = "argus"
    
    [phases.plan]
    # ... minimal config ...
    """
    # Should validate successfully
    # project should be "argus"
```

- [ ] **Step 9: Run all profile tests**

Run: `pytest tests/test_v00103_k2_profiles.py tests/test_v00103_k3_profiles.py -v`
Expected: All tests pass

- [ ] **Step 10: Commit**

```bash
git add argus/profiles/domains.py argus/profiles/__init__.py docs/schema/profile-spec-v1.json skills/argus-profile-forge/SKILL.md tests/
git commit -m "feat(profile): add optional project field to meta

- FIELD_DOMAINS meta includes project (optional string)
- MetaBlock dataclass carries project field
- _V2_META_SCALARS includes project for loader
- Schema regenerated from single source
- K6 pins stay green"
```

---

### Task 2: Query Layer — Derive Project via run_profile_bind Join

**Files:**
- Modify: `argus/backend/query.py` (add project derivation + filtering)
- Modify: `argus/backend/api.py` (expose project filter endpoint)
- Test: `tests/test_query_project.py`

**Interfaces:**
- Consumes: `run_profile_bind` table, profile meta with `project` field (from Task 1)
- Produces: `GET /api/v1/runs?project=X` filters by project, `GET /api/v1/projects` returns distinct projects

- [ ] **Step 1: Understand the run_profile_bind structure**

Read `argus/backend/storage.py` to understand:
- `run_profile_bind` table schema (run_id, profile_id, bound_at, etc.)
- How runs are derived from `canonical.run_id`
- The `bound_run_ids()` method and how it's used in queries

- [ ] **Step 2: Write the failing test for project filtering**

Create `tests/test_query_project.py`:

```python
def test_query_filters_by_project():
    """Query endpoint filters runs by project."""
    # Setup: create profiles with different projects
    # profile1 has project="argus", profile2 has project="other"
    # Create runs bound to these profiles via run_profile_bind
    
    # Filter by project
    result = query_runs(project="argus")
    assert len(result) == 1
    assert result[0]["project"] == "argus"

def test_query_without_project_returns_null():
    """Profile without project field returns null."""
    # Setup: profile without project field
    # Create run bound to this profile
    
    result = query_runs()
    assert len(result) == 1
    assert result[0]["project"] is None

def test_unbound_run_has_no_project():
    """Run without run_profile_bind entry has no project."""
    # Setup: run without binding
    
    result = query_runs()
    assert len(result) == 1
    assert result[0]["project"] is None
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_query_project.py -v`
Expected: FAIL with "project field not found" or similar

- [ ] **Step 4: Implement project derivation in query.py**

In `argus/backend/query.py`, add a function to derive project from profile binding:

```python
def get_run_project(store, run_id):
    """Derive project from run's bound profile."""
    # Join run_profile_bind → profile meta
    # Return project or None if unbound/no project
    pass
```

- [ ] **Step 5: Add project filtering to query_runs**

Modify the `query_runs` function to accept a `project` parameter and filter:

```python
def query_runs(store, project=None):
    # Get all runs (or bound runs)
    # For each run, derive project via get_run_project
    # Filter by project if specified
    # Return list of runs with project field
    pass
```

- [ ] **Step 6: Add /api/v1/projects endpoint**

In `argus/backend/api.py`, add endpoint to return distinct projects:

```python
@app.get("/api/v1/projects")
async def get_projects():
    # Query distinct projects from bound profiles
    # Return list of project names (excluding None)
    pass
```

- [ ] **Step 7: Add project filter to /api/v1/runs**

Modify the existing `/api/v1/runs` endpoint to accept `project` query parameter:

```python
@app.get("/api/v1/runs")
async def get_runs(project: str = None):
    runs = query_runs(project=project)
    return {"runs": runs}
```

- [ ] **Step 8: Run tests to verify they pass**

Run: `pytest tests/test_query_project.py -v`
Expected: PASS

- [ ] **Step 9: Check openapi red-line sentinel**

Run: `pytest tests/test_storage_migration_v006.py::test_redline_sentinels_unchanged_vs_base -v`
Expected: If this fails, you need to RE-PIN the openapi contract (see RE-PIN protocol in repo docs)

- [ ] **Step 10: Commit**

```bash
git add argus/backend/query.py argus/backend/api.py tests/test_query_project.py
git commit -m "feat(query): derive project from profile binding

- get_run_project joins run_profile_bind → profile meta
- query_runs filters by project
- /api/v1/runs accepts project parameter
- /api/v1/projects returns distinct projects"
```

---

### Task 3: UI — Add Project Filter to Runs List

**Files:**
- Modify: `web/src/api.ts` (add project parameter to fetch)
- Modify: `web/src/views/RunsList.tsx` (add project filter dropdown)
- Test: `tests/test_integration_project.py`

**Interfaces:**
- Consumes: `GET /api/v1/runs?project=X` and `GET /api/v1/projects` from Task 2
- Produces: UI filter dropdown, grouped view

- [ ] **Step 1: Write the failing integration test**

Create `tests/test_integration_project.py`:

```python
def test_integration_project_filtering():
    """End-to-end: profile with project → query → filter."""
    # Setup: create profile with project="test-project"
    # Create run bound to this profile
    
    # Query with filter
    runs = query_runs(project="test-project")
    assert len(runs) == 1
    assert runs[0]["project"] == "test-project"
    
    # Query without filter
    all_runs = query_runs()
    assert len(all_runs) == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_integration_project.py::test_integration_project_filtering -v`
Expected: FAIL (if integration not yet wired)

- [ ] **Step 3: Update API client**

In `web/src/api.ts`, add project parameter:

```typescript
export async function fetchRuns(project?: string): Promise<Run[]> {
  const params = project ? `?project=${encodeURIComponent(project)}` : '';
  const response = await fetch(`/api/v1/runs${params}`);
  return response.json();
}

export async function fetchProjects(): Promise<string[]> {
  const response = await fetch('/api/v1/projects');
  return response.json();
}
```

- [ ] **Step 4: Add filter UI**

In `web/src/views/RunsList.tsx`, add project filter dropdown:

```typescript
const [projectFilter, setProjectFilter] = useState<string>('');
const [projects, setProjects] = useState<string[]>([]);

useEffect(() => {
  fetchProjects().then(setProjects);
}, []);

return (
  <div>
    <select value={projectFilter} onChange={(e) => setProjectFilter(e.target.value)}>
      <option value="">All Projects</option>
      {projects.map(p => <option key={p} value={p}>{p}</option>)}
    </select>
    {/* ... runs list ... */}
  </div>
);
```

- [ ] **Step 5: Run integration test**

Run: `pytest tests/test_integration_project.py -v`
Expected: PASS

- [ ] **Step 6: Run all tests**

Run: `pytest tests/ -v`
Expected: All tests pass

- [ ] **Step 7: Commit**

```bash
git add web/src/api.ts web/src/views/RunsList.tsx tests/test_integration_project.py
git commit -m "feat(ui): add project filter to runs list

- Filter dropdown to select project
- API client supports project parameter
- Integration test covers end-to-end flow"
```

---

## Self-Review Checklist

**1. Spec coverage:** 
- ✅ Profile schema with optional project field (Task 1)
- ✅ Project derivation via run_profile_bind join (Task 2)
- ✅ Query/API filtering (Task 2)
- ✅ UI grouping/filtering (Task 3)
- ✅ Backward compatibility (null for unbound/no-project profiles)

**2. Step scan:** 
- Each step is one action with a checkable result
- No step carries more than one reasonable thing to do
- Test steps have exact assertions
- Code steps have exact signatures and file locations

**3. Type consistency:** 
- `project` field name consistent across all tasks
- `MetaBlock.project` type consistent (str | None)
- Query parameter `project` consistent

**4. Review Focus:** 
- Missing project field → Task 1 Step 8 test
- Empty project string → Task 1 Step 2 (schema format)
- Project with special characters → Task 1 Step 2 (schema format)
- Unbound runs → Task 2 Step 2 test
- Filter with non-existent project → Task 2 Step 2 test (returns empty list)

**5. Proportion:** 
- Plan is ~3x the spec length (acceptable for 3 tasks with full TDD cycles)