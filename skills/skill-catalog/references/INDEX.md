# Cold catalog index format

<!-- generated-by: ageroot -->

Generated files live under the cold project directory `.agents/skill-catalog`:

- `_index.md` — root index. Shows installed skill count, repository count, and
  one link per repository to its content-addressed per-repository page.
- Content-addressed per-repository pages — each page is named from a hash of
  its repository key and rendered content, avoiding slug collisions. Each page shows the repository
  description (when non-empty) and relative links to each deployed entry point
  `../.agents/skills/<id>/SKILL.md`.

Repositories and skills are sorted deterministically by normalized key and id.
Repeated syncs over identical lockfile/deployment state produce byte-identical
files. Unlocked entries and entries whose direct `SKILL.md` is not deployed are
excluded. Empty GitHub descriptions render without an error or warning.

Generated index files are replaced atomically only after all content is ready:
if APM or any GitHub description fetch fails, the previous `_index.md` and
per-repository pages remain unchanged, and the prior deployed skills and
lockfile are restored.

## Starter manifest

The cold manifest `.agents/skill-catalog/apm.yml` is user-owned and is not
generated or modified by `sync`. A starter example ships with the skill at
`.agents/skills/skill-catalog/apm.yml.example` (source:
`skills/skill-catalog/apm.yml.example`). During setup, copy it to
`.agents/skill-catalog/apm.yml` explicitly **only if** that file is absent;
never overwrite an existing manifest.

## Sync invocation

`sync` runs with cwd set to the cold project directory and accepts only
`--update` and `--project-root PATH`:

- Default: `apm install`.
- `--update`: opts into `apm update --yes` before `apm install`.
- `--project-root PATH`: project containing `.agents/skill-catalog` (default:
  current directory).

There are no `list`, `show`, `export`, or `rollback` commands. Set `APM_BIN` to
override the APM executable. GitHub
authentication uses `GITHUB_TOKEN` or `GH_TOKEN` when present. Only `sync` uses
the network; reading `_index.md` and its pages is filesystem-only.
