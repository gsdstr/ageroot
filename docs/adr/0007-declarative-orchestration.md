# Declarative orchestration lifecycle and autonomous execution

**Status** Accepted

## Context

ADR-0006 introduced phase contracts, offline role routing, and supervised
Orca execution. Phase contracts and the Orca adapter described assignments
separately. A full autonomous run needs delegated gate decisions and two
independent reviewers while retaining the existing human authority boundaries.

## Decision

- Keep phase order, role assignments, handoffs, gates, loopbacks, budget
  slices, and scenario overrides in `lifecycle-map.md`. The manifest locates
  the map. Phase files carry execution instructions. The validator and Orca
  adapter consume the same structure.
- Expose the standard lifecycle and `auto`, `plan`, `review`, and `roles`.
  In `auto`, the invoking agent is Delegated Owner and selects a separate
  Coordinator. The human Owner retains authority over architecture and scope
  changes, additional budget, and actions outside the task brief.
- Represent concurrent assignments as instances of a role. In `auto`,
  two read-only Reviewer instances independently review the full revision.
  At least one uses an Explicit model. Prefer three known families and different
  harnesses. Exclude known Builder-family overlap. Record opaque routed
  assignments as unverified. Coordinator resolves disagreements on evidence
  and escalates critical or unresolved findings to Owner.
- Keep the shared budget and three-cycle rework ceiling. Charge both reviews.
  Preflight checks the minimum worker turns. Coordinator checks remaining
  budget throughout execution and escalates any increase to the human Owner.
- Discover installed harnesses and declared routes offline. Select a viable
  Builder and review panel jointly within the winning configuration layers.
  Explicit Coordinator candidates need sufficient context. Prefer configured
  routes for expensive work where compatible with review constraints. Keep
  `auto`, `code`, and `plan` in the existing `model` field for OpenCode,
  OMP, and Pi. Delay an explicit route field. Verify provider access and
  isolation at runtime. Orca multiplexes execution.
- Keep the entry point short. Load scenario, phase, routing and Orca guidance
  as needed. Give workers only the instructions and evidence they need.

## Consequences

Two full reviewers can exhaust the implementation turn budget before the
rework ceiling. Preflight cannot guarantee provider access, price, model
family behind a route, or actual usage. Configured aliases need runtime
verification on each host. A provider may change the model between calls.

Specialized reviews remain deferred, as recorded in ADR-0006.
