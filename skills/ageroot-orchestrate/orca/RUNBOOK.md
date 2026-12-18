# Orca orchestration adapter runbook

Use when `scripts/roles.py preflight` resolves `orchestrator.mode == "orca"` (auto-detected inside an Orca session or explicitly requested via `mode=orca`). Neutral orchestration
templates remain the source of roles, budgets, gates, and handoffs.

## Mapping

- One Owner task → one Orca Run.
- Intake, Research/Planning, Implementation, Review/Integration → four Orca
  Tasks, linked in dependency order.
- A bounded role assignment → Dispatch.
- A human gate → coordinator-owned decision Task. Block dependents until Owner
  structured reply is recorded.

## Safety

- Begin with dry-run. It makes no Orca calls.
- `--apply` creates only disposable Run/Task/DAG state.
- `--execute` is separately explicit and requires recorded Start approval
  before Dispatch or worktree creation.
- One Implementation Task owns one worktree. Overlapping Builder writes are
  serial. Parallel writes need child worktrees after Coordinator path review.
- Reviewer is read-only. Never delete a branch automatically.

## Coordinator event loop

Orca inbox is decoupled from Antigravity's message bus. The coordinator must
maintain active supervision after dispatching a worker:

```bash
# Wait for batch
orca orchestration check --wait --types "worker_done,escalation,question" --timeout-ms 900000 --json

# Process all messages in delivery:
# 1. On question (ask): reply immediately
orca orchestration reply --id <message_id> --body "<answer>" --json

# 2. On worker_done: validate output against active dispatch, decide reuse / release / retain
orca orchestration worker-release --dispatch <dispatch_id> --json

# 3. Acknowledge processed batch and resume wait
orca orchestration check --ack <delivery_id> --wait --types "worker_done,escalation,question" --timeout-ms 900000 --json
```

- When receiving `question` (`ask`): reply promptly. Do not let workers stall into timeout.
- When human decision is required: pause branch and present structured Decision Packet to Owner; keep supervision live.
- Acknowledge a Delivery batch (`--ack <delivery_id>`) only AFTER processing its messages.

## Role-to-harness dispatch mapping

Resolve every assignment with the bundled resolver:

```bash
python3 <this-skill>/scripts/roles.py resolve builder --workspace <root>
python3 <this-skill>/scripts/roles.py resolve reviewer --workspace <root> --exclude-model <builder-model> --exclude-family <builder-family>
```

Use resolution JSON `target.harness`, `target.model`, and optional `target.effort`
for agent/model/effort parameters. Record the winning layer and candidate index.
If unavailable, pause and reconcile configuration; never bypass an explicit target
list. Check `unverified` runtime support before dispatch, and verify actual model
access locally. No network/model entitlement is inferred from PATH presence.

Pass `--scenario auto` or `--scenario plan` to the adapter when selected.
The dry run derives task IDs, role instances, dependencies, and gates from the
lifecycle map. Parallel Reviewer instances share a predecessor. Use preflight
evidence to verify runtime access before dispatch. Follow the scenario's
isolation and escalation rules. `--apply` creates the Run after recorded Start
approval. The Coordinator creates Tasks and Dispatches using the resulting plan.

When launching Orca workers, inspect the installed runtime's version-matched
orchestration guide and pass the resolved harness/model using supported
agent/model flags (and `--effort <target.effort>` when configured):
- `codex`: `--agent codex --model <model> --effort <effort>`
- `agy`: `--agent antigravity --model <model> --effort <effort>` (Orca passes `--effort` to `agy`)
- `hermes`: `--agent hermes` (reasoning effort via `--reasoning <effort>` or `agent.reasoning_effort` config)
- `opencode`: `--agent opencode --model <model>` (reasoning variant / thinking options)

A CLI-only harness requires a bound terminal rather than an unsupported agent flag.
Reconcile errors after execution starts explicitly; only pre-dispatch checks may
traverse candidates automatically.

## Audit and recovery

Write `.planning/<plan-id>/orca/run-map.json` and decision packets. Treat Orca
Run/Task state as operational control plane. On an interrupted run, read the
audit trail and Orca task state before any retry; do not recreate a Run or
Dispatch blindly.

