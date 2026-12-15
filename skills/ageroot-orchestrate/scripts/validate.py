#!/usr/bin/env python3
"""Offline structural validation for neutral orchestration templates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ROLES = {"Owner", "Coordinator", "Researcher", "Author", "Builder", "Reviewer", "Integrator"}
PHASE_FIELDS = {
    "metadata",
    "participating_roles",
    "entry_criteria",
    "exit_criteria",
    "handoff_artifacts",
    "budget_slice",
    "escalation_gates",
}
BUDGET_DIMENSIONS = {"iterations", "agent_turns", "model_capability_units", "wall_clock_minutes"}
REQUIRED_ARTIFACTS = {"task-brief", "task-spec", "implementation-manifest", "release-packet", "change-request"}


class ValidationError(ValueError):
    pass


def load_json_yaml(path: Path) -> dict[str, Any]:
    """Read JSON-compatible YAML without a third-party YAML dependency."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValidationError(f"{path}: use JSON-compatible YAML: {error.msg}") from error
    if not isinstance(value, dict):
        raise ValidationError(f"{path}: top-level value must be an object")
    return value


def validate_manifest(manifest: dict[str, Any]) -> None:
    required = {"version", "lifecycle_map", "handoff_schema"}
    missing = required - manifest.keys()
    if missing:
        raise ValidationError(f"manifest missing: {', '.join(sorted(missing))}")
    if manifest["version"] != "1.0.0":
        raise ValidationError("manifest version must be 1.0.0")
    if manifest["handoff_schema"] != "schemas/handoff.schema.json":
        raise ValidationError("manifest handoff_schema must reference handoff.schema.json")
    for schema in (
        "schemas/manifest.schema.json",
        "schemas/phase-template.schema.json",
        "schemas/lifecycle-map.schema.json",
        "schemas/handoff.schema.json",
    ):
        if not (ROOT / schema).is_file():
            raise ValidationError(f"required schema is missing: {schema}")


def validate_phase(phase: dict[str, Any]) -> None:
    missing = PHASE_FIELDS - phase.keys()
    if missing:
        raise ValidationError(f"phase missing: {', '.join(sorted(missing))}")
    unknown = set(phase["participating_roles"]) - ROLES
    if unknown:
        raise ValidationError(f"unknown participating role: {', '.join(sorted(unknown))}")
    metadata = phase["metadata"]
    if not isinstance(metadata, dict) or {"id", "phase_index", "name", "summary"} - metadata.keys():
        raise ValidationError("phase metadata must include id, phase_index, name, summary")
    if not isinstance(phase["handoff_artifacts"], list):
        raise ValidationError("phase handoff_artifacts must be an array")
    if set(phase["budget_slice"]) != BUDGET_DIMENSIONS:
        raise ValidationError("phase budget_slice must declare every budget dimension")
    if any(not isinstance(value, int) or value < 0 for value in phase["budget_slice"].values()):
        raise ValidationError("phase budget_slice values must be non-negative integers")


def validate_handoff(handoff: dict[str, Any], source_roles: set[str], target_roles: set[str]) -> None:
    required = {"id", "from_phase", "to_phase", "producer_role", "consumer_role", "artifact_schema"}
    missing = required - handoff.keys()
    if missing:
        raise ValidationError(f"handoff missing: {', '.join(sorted(missing))}")
    if handoff["producer_role"] not in source_roles:
        raise ValidationError("handoff producer_role is absent from source phase")
    if handoff["consumer_role"] not in target_roles:
        raise ValidationError("handoff consumer_role is absent from target phase")


def validate_budget(phases: dict[str, dict[str, Any]], limits=None) -> None:
    limits = load_lifecycle()["budget_limits"] if limits is None else limits
    totals = {dimension: sum(phase["budget_slice"][dimension] for phase in phases.values()) for dimension in limits}
    for dimension, limit in limits.items():
        if totals[dimension] > limit:
            raise ValidationError(f"budget slices exceed {dimension} limit")


def validate_lifecycle(lifecycle: dict[str, Any]) -> None:
    order = lifecycle["phase_order"]
    if not order or len(order) != len(set(order)) or set(order) != set(lifecycle["phases"]):
        raise ValidationError("phase_order must list each declared phase once")
    gate_names = {gate.get("name") for gate in lifecycle.get("owner_gates", []) if isinstance(gate, dict)}
    if {"Start", "Plan-to-Build", "Final Acceptance"} - gate_names:
        raise ValidationError("lifecycle is missing a required Owner gate")
    if any(gate["phase"] not in order or gate["timing"] not in {"before", "after"}
           for gate in lifecycle["owner_gates"]):
        raise ValidationError("invalid Owner gate placement")
    limits = lifecycle["budget_limits"]
    if set(limits) != BUDGET_DIMENSIONS or any(type(limit) is not int or limit < 0 for limit in limits.values()):
        raise ValidationError("invalid lifecycle budget limits")
    if type(lifecycle["rework_limit"]) is not int or lifecycle["rework_limit"] < 0:
        raise ValidationError("invalid lifecycle rework limit")
    if not lifecycle.get("loopbacks"):
        raise ValidationError("lifecycle must declare loopbacks")


def validate_reviewer_independence(phase: dict[str, Any]) -> None:
    if {"Builder", "Reviewer"} - set(phase["participating_roles"]):
        raise ValidationError("implementation phase must include Builder and Reviewer")
    if phase["exit_criteria"].get("reviewer_independence") is not True:
        raise ValidationError("implementation phase must require reviewer independence")


def load_frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValidationError(f"{path}: missing opening frontmatter marker")
    try:
        raw, _ = text[4:].split("\n---\n", 1)
    except ValueError as error:
        raise ValidationError(f"{path}: missing closing frontmatter marker") from error
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValidationError(f"{path}: frontmatter must be JSON-compatible YAML: {error.msg}") from error
    if not isinstance(value, dict):
        raise ValidationError(f"{path}: frontmatter must be an object")
    return value


def load_lifecycle() -> dict[str, Any]:
    manifest = load_json_yaml(ROOT / "manifest.yaml")
    return load_frontmatter(ROOT / manifest["lifecycle_map"]["path"])


def validate_package() -> None:
    manifest = load_json_yaml(ROOT / "manifest.yaml")
    validate_manifest(manifest)
    lifecycle = load_lifecycle()
    validate_lifecycle(lifecycle)
    phases = lifecycle["phases"]
    for index, phase_id in enumerate(lifecycle["phase_order"], 1):
        phase = phases[phase_id]
        validate_phase(phase)
        if phase["metadata"]["id"] != phase_id or phase["metadata"]["phase_index"] != index:
            raise ValidationError(f"phase metadata disagrees with phase_order: {phase_id}")
        if not (ROOT / phase["instructions"]).is_file():
            raise ValidationError(f"missing instructions for {phase_id}")
        expected = {role.lower() for role in phase["participating_roles"]} - {"owner", "coordinator"}
        workers = phase["work_order"]
        if set(workers) - {"coordinator"} != expected or len(workers) != len(set(workers)):
            raise ValidationError(f"invalid work order for {phase_id}")
    for name, scenario in lifecycle["scenarios"].items():
        order = scenario["phases"]
        if order != [phase for phase in lifecycle["phase_order"] if phase in order]:
            raise ValidationError(f"invalid phase order for {name}")
        if any(role.title() not in ROLES - {"Owner"} or type(count) is not int or count < 1
               for role, count in scenario["instances"].items()):
            raise ValidationError(f"invalid role instances for {name}")
    auto = lifecycle["scenarios"]["auto"]
    if (auto["instances"].get("reviewer") != 2 or not auto["delegated_owner"]
            or auto["review_policy"] != "practical" or auto["phases"] != lifecycle["phase_order"]):
        raise ValidationError("auto requires delegated Owner and two reviewers")
    validate_reviewer_independence(phases["implementation"])
    validate_budget(phases, lifecycle["budget_limits"])
    artifacts = set()
    for phase in phases.values():
        for handoff in phase["handoff_artifacts"]:
            source = phases.get(handoff.get("from_phase"))
            target = phases.get(handoff.get("to_phase"))
            if source is None or target is None:
                raise ValidationError("handoff references an unknown phase")
            validate_handoff(handoff, set(source["participating_roles"]), set(target["participating_roles"]))
            if handoff["from_phase"] != phase["metadata"]["id"] or handoff["id"] in artifacts:
                raise ValidationError("handoff must occur once in its producer phase")
            artifacts.add(handoff["id"])
    if artifacts != REQUIRED_ARTIFACTS:
        raise ValidationError("package must declare exactly the five canonical handoff artifacts")


def schema_smoke_test() -> None:
    validate_phase({
        "metadata": {"id": "intake", "phase_index": 1, "name": "Intake", "summary": "x"},
        "participating_roles": ["Owner", "Coordinator"],
        "entry_criteria": {}, "exit_criteria": {}, "handoff_artifacts": [],
        "budget_slice": {"iterations": 0, "agent_turns": 0, "model_capability_units": 0, "wall_clock_minutes": 0}, "escalation_gates": [],
    })
    try:
        validate_phase({"participating_roles": ["Unknown"]})
    except ValidationError:
        return
    raise ValidationError("smoke test did not reject invalid phase")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "manifest.yaml")
    parser.add_argument("--schema-smoke-test", action="store_true")
    parser.add_argument("--package", action="store_true")
    args = parser.parse_args()
    validate_manifest(load_json_yaml(args.manifest))
    if args.schema_smoke_test:
        schema_smoke_test()
    if args.package:
        validate_package()
    print("orchestration validation: PASS")


if __name__ == "__main__":
    main()
