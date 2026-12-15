---
name: ageroot-orchestrate
description: Run a gated multi-agent lifecycle, autonomous build with two reviews, planning-only, independent review, or role routing.
---

# Orchestrate

- `roles` or standalone `show`, `setup`, `resolve`, `discover` → read [roles.md](roles.md). Use `scripts/roles.py`.
- Full cycle (no scenario), `auto`, `plan`, or `review` → read [scenarios.md](scenarios.md). Start only after the selected scenario's entry conditions are met.
- Explicit `mode=orca` → also read [orca/RUNBOOK.md](orca/RUNBOOK.md). Neutral mode uses the same lifecycle without Orca.
