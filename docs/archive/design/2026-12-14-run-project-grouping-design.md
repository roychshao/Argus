# Run Project Grouping Design

**Date**: 2026-12-14  
**Version target**: v0.0.13  
**Status**: Proposed

## Intent

Add project grouping to runs so they can be organized by project (e.g., "argus", "portfolio-site"). This allows filtering and grouping runs by project in the UI and API.

## Why

Roy wants to organize runs by project for better organization and filtering. Currently runs are flat (just run_id, profile, etc.) with no way to group them. Adding a project field lets users see "all runs for project X" at a glance.

## Goals

- Add an optional `project` field to the profile schema
- Store the project with each run when the profile is imported
- Allow filtering/grouping runs by project in queries and UI
- Backward compatible: existing runs without a project field remain valid (null)

## Non-goals

- Requiring a project field (it stays optional)
- Migrating existing runs to have a project (they stay null)
- Changing run behavior or lifecycle (only adding metadata)

## Anti-goals

- Breaking existing workflows or profiles
- Adding complexity to the import process (project should be simple to specify)

## Constraints

- **Backward compatibility**: Existing runs without a project field must continue to work (project = null)
- **Append-only**: The project is set at run creation (when the profile is imported) and should not change afterward
- **Schema migration**: Adding a field to the `runs` table requires a migration
- **Profile schema**: The project field is optional in the profile TOML schema

## Approaches

### Approach A: Add `project` field to profile schema (CHOSEN)

The client agent writes `project = "argus"` in the profile TOML. When the profile is imported, the project is stored with the run.

**Pros**:
- Natural fit: profile is already the declarative config for the workflow
- Simple: no CLI flags or config files needed
- Backward compatible: optional field, existing profiles work unchanged
- Consistent with how Argus works (profiles define everything)

**Cons**:
- Requires schema migration to add the field to `runs` table
- Need to update profile schema validation

**Why chosen**: This is the most natural place for the project. The profile already defines the workflow; adding project there is consistent and simple.

### Approach B: CLI flag `--project`

Add a `--project` flag to the import command: `argus import-profile --project argus`.

**Pros**:
- Explicit at invocation time
- No schema change to profile

**Cons**:
- Requires CLI changes
- Less natural: project is part of the workflow config, not a runtime flag
- More complex: need to thread the flag through the import process

**Why not chosen**: Less natural than putting it in the profile. The profile is the source of truth for workflow config.

### Approach C: Auto-detect from git repo or cwd

Infer the project from the current working directory or git repo name.

**Pros**:
- Zero configuration needed
- Automatic

**Cons**:
- Unpredictable: the same profile could get different projects depending on where it's run
- Hard to control: user can't explicitly set the project
- Edge cases: what if cwd is not a git repo? What if the repo name doesn't match the project?

**Why not chosen**: Too implicit and unpredictable. The user should explicitly declare the project.

## Design

### Schema changes

Add a `project` column to the `runs` table:

```sql
ALTER TABLE runs ADD COLUMN project TEXT;
```

The column is nullable (TEXT, no NOT NULL constraint) to maintain backward compatibility.

### Profile schema

Add an optional `project` field to the profile TOML schema:

```toml
[meta]
project = "argus"  # optional
```

The field is optional. If not present, project = null.

### Import process

When a profile is imported:
1. Read the `project` field from the profile metadata
2. Store it in the `runs.project` column
3. If the field is missing, store null

### Query/API changes

Add project filtering to the runs query:
- `GET /api/v1/runs?project=argus` returns only runs with project = "argus"
- `GET /api/v1/projects` returns a list of distinct projects (for UI dropdown)

### UI changes

Add project grouping/filtering to the runs list view:
- Filter dropdown to select a project
- Group runs by project (optional view mode)

## What's left to the builder

1. **Schema migration**: Write the migration to add the `project` column to `runs`
2. **Profile schema validation**: Update the schema to allow the optional `project` field
3. **Import logic**: Modify the import process to read and store the project field
4. **Query/API**: Add project filtering to the runs endpoint
5. **UI**: Add project filter/grouping to the runs list view
6. **Tests**: Add tests for the new field, migration, and filtering

## Estimated effort

Medium: 2-3 tasks
- Task 1: Schema migration + profile schema update
- Task 2: Import logic + query/API changes
- Task 3: UI changes + tests