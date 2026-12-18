# Scenarios

Select the first argument after `/ageroot-orchestrate`. Default to `standard` and `mode=auto` (host-first: prefer active host orchestrator such as `orca` or `herdal` over built-in subagents; fall back to `neutral` when no host is active or its CLI is unavailable). Report unknown arguments before dispatch.

| Argument | Stop condition |
|---|---|
| (none) | Human Owner records Final Acceptance or stops the run |
| `auto` | Delegated Owner records Final Acceptance or returns a blocker |
| `plan` | Evidence and specification are delivered to the human Owner |
| `review` | Independent findings and verdict are delivered for the supplied revision |
| `roles` | Requested routing lookup or approved setup finishes |

## Start

1. Record objective, scope, acceptance evidence, authority, budget, and mode in `.planning/<plan-id>/`. In `auto`, the invoking agent acts as Delegated Owner and assigns a separate Coordinator using an Explicit target when eligible, with `lead` as fallback. The human retains scope and architecture changes, budget increases, and permissions outside the brief.
2. Read the selected scenario in `lifecycle-map.md`. Validate with `python3 scripts/validate.py --package`. Run `python3 scripts/roles.py preflight --scenario <name> --mode <auto|orca|herdal|neutral> --workspace <root>`. If `orchestrator.runbook` is returned, read it and delegate through that host orchestrator. If `orchestrator.warnings` is non-empty (host fallback to `neutral`), include the warning in your response. In standalone `review`, supply the Builder's model and harness with `--builder-model` and `--builder-harness`. Ask for provenance if absent. Use `--details` for candidate diagnostics.
3. Resolve blocked preflight with the Owner. Check actual runtime, model access, and isolation before each dispatch. Candidate traversal ends once execution starts. Reconcile usage and partial artifacts before replacing an executor. Keep Builder provenance from the actual run, including known routed families.

## Execute

1. Follow the map's phase order, gates, and handoffs. Coordinator sends each worker its instruction, inputs, and completion evidence. Read only the current phase instruction. Record gate decisions before proceeding. In `auto`, the task brief bounds the invoking agent's gate authority. Escalate exceptions to the human.
2. Record each Reviewer separately with an isolated, read-only context and full artifact coverage. Start the two `auto` reviewers in parallel against the same revision. At least one uses an Explicit model. Reject known overlap with any Builder family. Record unknown routed provenance as `unverified`. Prefer three known families and distinct harnesses. Both reports are required. Coordinator resolves disagreements with evidence, sends critical or unresolved issues to Owner, and returns confirmed blockers for rework.
3. Sum turns and model-capability usage across workers, including parallel work. Track elapsed wall time separately. At 80% report usage, forecast, and a scope reduction. At 100% start no new work. Rework stops at the map's limit or when the remaining budget cannot cover another round. Reserve budget for required handoffs and acceptance.
4. Deliver the scenario's output. For a full cycle include the release packet and recorded acceptance. For `plan`, stop before implementation. For `review`, leave the artifact read-only and report evidence, findings, and verdict.
