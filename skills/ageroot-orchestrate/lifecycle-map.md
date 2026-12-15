---
{
  "phase_order": ["intake", "research-planning", "implementation", "review-integration"],
  "owner_gates": [
    {"name": "Start", "decision": "approve, revise, or stop objective/scope/budget", "phase": "intake", "timing": "before"},
    {"name": "Plan-to-Build", "decision": "proceed, revise plan, reduce scope, or stop", "phase": "implementation", "timing": "before"},
    {"name": "Final Acceptance", "decision": "accept, return required changes, or reject", "phase": "review-integration", "timing": "after"}
  ],
  "loopbacks": [
    {"kind": "autonomous", "from": "implementation", "to": "research-planning", "artifact": "change-request", "condition": "minor deficit within remaining budget"},
    {"kind": "escalation", "from": "implementation", "to": "Owner", "condition": "architecture, scope, review-limit, or hard-limit change"}
  ],
  "phases": {
    "intake": {
      "metadata": {"id": "intake", "phase_index": 1, "name": "Intake", "summary": "Define objective, scope, and budget."},
      "participating_roles": ["Owner", "Coordinator"],
      "entry_criteria": {"required": ["Owner request"]},
      "exit_criteria": {"deliverables": ["task_brief.md"], "gate": "Start"},
      "handoff_artifacts": [{"id": "task-brief", "from_phase": "intake", "to_phase": "research-planning", "producer_role": "Coordinator", "consumer_role": "Researcher", "artifact_schema": "task-brief"}],
      "budget_slice": {"iterations": 2, "agent_turns": 4, "model_capability_units": 8, "wall_clock_minutes": 10},
      "escalation_gates": ["Start", "missing access", "irreversible action"],
      "instructions": "phases/01-intake.md",
      "work_order": ["coordinator"]
    },
    "research-planning": {
      "metadata": {"id": "research-planning", "phase_index": 2, "name": "Research and planning", "summary": "Turn evidence into a buildable plan."},
      "participating_roles": ["Coordinator", "Researcher", "Author"],
      "entry_criteria": {"required": ["task_brief.md", "Owner Start approval"]},
      "exit_criteria": {"deliverables": ["task_spec.md"], "gate": "Plan-to-Build"},
      "handoff_artifacts": [{"id": "task-spec", "from_phase": "research-planning", "to_phase": "implementation", "producer_role": "Author", "consumer_role": "Builder", "artifact_schema": "task-spec"}],
      "budget_slice": {"iterations": 3, "agent_turns": 8, "model_capability_units": 30, "wall_clock_minutes": 35},
      "escalation_gates": ["Plan-to-Build", "scope expansion", "architectural shift"],
      "instructions": "phases/02-research-planning.md",
      "work_order": ["researcher", "author"]
    },
    "implementation": {
      "metadata": {"id": "implementation", "phase_index": 3, "name": "Implementation", "summary": "Build and independently review executable artifacts."},
      "participating_roles": ["Coordinator", "Builder", "Reviewer"],
      "entry_criteria": {"required": ["task_spec.md", "Owner Plan-to-Build approval"]},
      "exit_criteria": {"deliverables": ["implementation_manifest.md"], "verification": "Reviewer sign-off", "reviewer_independence": true},
      "handoff_artifacts": [{"id": "implementation-manifest", "from_phase": "implementation", "to_phase": "review-integration", "producer_role": "Builder", "consumer_role": "Integrator", "artifact_schema": "implementation-manifest"}, {"id": "change-request", "from_phase": "implementation", "to_phase": "research-planning", "producer_role": "Coordinator", "consumer_role": "Author", "artifact_schema": "change-request"}],
      "budget_slice": {"iterations": 4, "agent_turns": 12, "model_capability_units": 45, "wall_clock_minutes": 55},
      "escalation_gates": ["Reviewer blocking objection", "three rework cycles", "hard limit"],
      "instructions": "phases/03-implementation.md",
      "work_order": ["builder", "reviewer"]
    },
    "review-integration": {
      "metadata": {"id": "review-integration", "phase_index": 4, "name": "Review and integration", "summary": "Integrate accepted artifacts and prepare final acceptance."},
      "participating_roles": ["Coordinator", "Integrator", "Reviewer"],
      "entry_criteria": {"required": ["implementation_manifest.md", "Reviewer sign-off"]},
      "exit_criteria": {"deliverables": ["release_packet.md"], "gate": "Final Acceptance"},
      "handoff_artifacts": [{"id": "release-packet", "from_phase": "review-integration", "to_phase": "intake", "producer_role": "Integrator", "consumer_role": "Owner", "artifact_schema": "release-packet"}],
      "budget_slice": {"iterations": 3, "agent_turns": 6, "model_capability_units": 17, "wall_clock_minutes": 20},
      "escalation_gates": ["Final Acceptance", "regression failure", "hard limit"],
      "instructions": "phases/04-review-integration.md",
      "work_order": ["reviewer", "integrator"]
    }
  },
  "scenarios": {
    "standard": {"phases": ["intake", "research-planning", "implementation", "review-integration"], "instances": {}, "delegated_owner": false, "review_policy": "strict"},
    "auto": {"phases": ["intake", "research-planning", "implementation", "review-integration"], "instances": {"reviewer": 2}, "delegated_owner": true, "review_policy": "practical"},
    "plan": {"phases": ["intake", "research-planning"], "instances": {}, "delegated_owner": false, "review_policy": "strict"},
    "review": {"phases": [], "standalone_roles": ["reviewer"], "instances": {}, "delegated_owner": false, "review_policy": "strict"},
    "roles": {"phases": [], "instances": {}, "delegated_owner": false, "review_policy": "strict"}
  },
  "budget_limits": {"iterations": 12, "agent_turns": 30, "model_capability_units": 100, "wall_clock_minutes": 120},
  "rework_limit": 3
}
---

# Lifecycle map

Read the selected scenario and current phase contract. Phase instructions live at each phase’s instructions path.
