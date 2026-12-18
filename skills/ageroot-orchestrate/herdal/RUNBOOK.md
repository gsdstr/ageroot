# Herdal orchestration adapter runbook (TODO)

> **Status:** stub. Fill in verified Herdal session signals, CLI commands, and supervision loop.

Use when `roles.py preflight` resolves `orchestrator.mode == "herdal"` (detected host or explicit `mode=herdal`). Neutral orchestration templates remain the source of roles, budgets, gates, and handoffs.

## Host detection (TODO)

- Confirm exact Herdal session environment variables in `scripts/roles.py` (`HOST_ORCHESTRATORS['herdal']['env_vars']`).
- Confirm parent process names (`process_names`) and CLI binary name (`cli`).

## Dispatch & supervision (TODO)

- Document worker dispatch command with resolved `target.harness`, `target.model`, and optional `target.effort`.
- Document coordinator event loop (wait for completion, handle worker questions/escalations, release workers).
- Document worktree / read-only reviewer isolation flags.
