---
name: skill-catalog
description: Discover optional cold APM skills in .agents/skill-catalog by syncing and reading the generated _index.md and per-repository pages.
---

# Skill catalog

Discover optional "cold" skills installed in a separate APM project under
`.agents/skill-catalog`, without loading them into active `.agents/skills/`.

## Triggers

- Discover installed cold skills by reading `.agents/skill-catalog/_index.md`
- Initialize `.agents/skill-catalog/apm.yml` from the starter example when the
  cold project does not have a manifest yet
- Refresh the cold catalog after changing `.agents/skill-catalog/apm.yml`
  (`skill_catalog.py sync`)
- Refresh cold dependencies and indexes with `skill_catalog.py sync --update`

## Runtime

- Interpreter: `/usr/bin/python3` with PyYAML. The system interpreter is
  required for lockfile parsing; a PATH `python3` without PyYAML fails with an
  explicit error.
- Network access happens **only** in `sync` (via APM and GitHub repository
  description fetches). Reading `_index.md` and its linked pages is
  filesystem-only.
- Cold project directory: `.agents/skill-catalog` under the project root.
- Source of truth: locked entries in `.agents/skill-catalog/apm.lock.yaml`
  whose direct `.agents/skills/<id>/SKILL.md` entry point is deployed under the
  cold catalog. Unlocked or undeployed entries are ignored.

## Setup

The cold manifest is user-owned. The skill ships a starter example at
`apm.yml.example` beside this file (deployed as
`.agents/skills/skill-catalog/apm.yml.example`). Copy it explicitly during
setup **only if** `.agents/skill-catalog/apm.yml` is absent; never overwrite an
existing manifest:

```bash
if [ ! -f .agents/skill-catalog/apm.yml ]; then
  mkdir -p .agents/skill-catalog
  cp .agents/skills/skill-catalog/apm.yml.example .agents/skill-catalog/apm.yml
fi
```

Then add desired cold dependencies to `.agents/skill-catalog/apm.yml` and run
`sync`.

## Commands

The runner is at `scripts/skill_catalog.py` (or
`.agents/skills/skill-catalog/scripts/skill_catalog.py` when deployed). `sync`
is the only command:

```bash
RUNNER=.agents/skills/skill-catalog/scripts/skill_catalog.py

# Default: apm install in .agents/skill-catalog, then rebuild indexes
/usr/bin/python3 "$RUNNER" sync

# Opt in to apm update --yes before apm install
/usr/bin/python3 "$RUNNER" sync --update

# Target a project root other than the current directory
/usr/bin/python3 "$RUNNER" sync --project-root /path/to/project
```

There are no `list`, `show`, `export`, or `rollback` commands. Read the
generated `_index.md` directly to browse installed cold skills.

## Sync behavior

1. Require `.agents/skill-catalog/apm.yml`; do not modify or create it from
   `sync`.
2. Run `apm install` with cwd `.agents/skill-catalog` by default. Only
   `--update` opts into `apm update --yes` (followed by install).
3. Read locked dependencies and keep only deployed direct entry points
   `.agents/skills/<id>/SKILL.md`.
4. Group skills by GitHub source repository (`repo_url`, using
   `materialization_repo_url` for display case when present).
5. Fetch each repository description once per sync. Empty descriptions are
   valid and produce no warnings.
6. Write `_index.md` and content-addressed per-repository pages
   deterministically. If any HTTP fetch fails, all previous index files stay
   unchanged.

## Discovery

Open `.agents/skill-catalog/_index.md` first. It links to content-addressed
per-repository pages, which link to each deployed cold skill's `SKILL.md`.
These files are generated; do not edit them by hand.

## Guardrails

- Keep cold dependencies in `.agents/skill-catalog/apm.yml`; do not add them
  to the root hot `apm.yml`.
- Copy `apm.yml.example` only when `.agents/skill-catalog/apm.yml` is absent.
- `sync` is the only network-using operation; browsing the generated catalog is
  offline.
