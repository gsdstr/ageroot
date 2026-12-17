▼
TASK SPECIFICATION: ADR 0008 — COLD SKILL CATALOG (skill-catalog)

1. Objective
Implement and ship the directly invocable skill-catalog skill via template and distribution while leaving all existing hot skills unchanged. Provide a separate cold APM manifest and deterministic Markdown index under .agents/skill-catalog using /usr/bin/python3 with PyYAML.

2. Architecture & Constraints
- Distribution & Template: Add skill-catalog to the template and distribution pipeline as a directly invocable skill. Do not alter existing hot skills or the hot APM manifest.
- Separate Cold Manifest: Isolate cold skills in a dedicated project APM manifest under .agents/skill-catalog.
- Runtime: Implement in Python targeting /usr/bin/python3 with PyYAML (and Python standard library).
- Simplicity Boundaries:
  - No custom schema definition or validation layer.
  - No local HTTP/metadata cache.
  - No MCP integration or server.
  - Network access is permitted only during sync; all other operations (inspection, lookup, export, rollback) must run strictly offline.

3. Sync Behavior
- Working Directory: Execute apm install and apm update with .agents/skill-catalog as the current working directory (cwd).
- Source of Truth: Parse only locked, deployed .agents/skills/<id>/SKILL.md files under the cold catalog; ignore un-deployed or unlocked entries.
- Grouping & Metadata:
  - Group installed cold skills by their GitHub source repo_url.
  - Fetch the GitHub repository description at most once per unique repo_url per sync invocation.
  - Treat an empty repository description as valid without errors or warnings.
- Failure Handling: On any HTTP failure while fetching repository metadata, preserve all previously generated index files intact (do not overwrite or truncate existing root or per-repo indexes).

4. Generated Indexes
- Output Files: Generate a root Markdown index and one per-repo Markdown index file.
- Determinism: Sort repositories and skills deterministically so repeated syncs over identical state produce byte-identical Markdown output.
- Navigation: Use valid, clickable relative links connecting the root index to each per-repo Markdown file, and each per-repo Markdown file to the deployed .agents/skills/<id>/SKILL.md files.

5. Export & Rollback
- Support exporting selected skills from the cold catalog (e.g., promoting into active/hot use) and rolling back exported changes cleanly without corrupting the cold catalog or existing hot skills.

6. Verification & Test Requirements
- Existing Hot Skills: Verify existing hot skills and manifests remain unmodified.
- Partial Catalog Sync (3-of-40, then +2):
  1. Configure a cold manifest referencing 40 skills where 3 are installed/deployed; run sync and verify only the 3 locked deployed skills are indexed, grouped by repo_url, with one description fetch per unique repo.
  2. Install/add 2 more skills (5-of-40 deployed), re-run sync, and verify deterministic index updates.
- Export & Rollback: Execute export on the tested catalog state, verify expected target state, execute rollback, and verify clean restoration.
- Edge Cases:
  - Empty GitHub repo description succeeds and renders valid Markdown.
  - Simulated HTTP failure preserves previous root and per-repo index files unchanged.
  - Non-sync commands perform zero network calls.
  - Repeated syncs produce identical output.
▲
