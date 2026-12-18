---
name: ageroot-orchestrate
description: Run a gated multi-agent lifecycle, autonomous build with two reviews, planning-only, independent review, or role routing.
---

# Orchestrate

- `roles` or standalone `show`, `setup`, `resolve`, `discover`, `detect-host` → read [roles.md](roles.md). Use `scripts/roles.py`.
- Full cycle (no scenario), `auto`, `plan`, or `review` → read [scenarios.md](scenarios.md). Start only after the selected scenario's entry conditions are met.
- Host-first delegation (`mode=auto`, default): `scripts/roles.py preflight` detects the active host (`orca`, `herdal`) and returns `orchestrator.runbook`. Prefer the detected host's orchestration over built-in subagents; if `orchestrator.mode` falls back to `neutral`, surface `orchestrator.warnings` to the user. Explicit `mode=orca|herdal|neutral` overrides auto-detection.
