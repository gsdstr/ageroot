#!/usr/bin/env python3
"""Dry-run mapper from neutral lifecycle to Orca supervised state."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from validate import load_lifecycle


def task_plan(lifecycle, scenario, routing):
    tasks = []
    preceding = []
    groups = [(phase, lifecycle['phases'][phase]['work_order']) for phase in scenario['phases']]
    if scenario.get('standalone_roles'):
        groups.append(('standalone-review', scenario['standalone_roles']))
    for phase, roles in groups:
        for role in roles:
            stage = []
            for index in range(scenario['instances'].get(role, 1)):
                assignment = routing['assignments'][role]
                resolution = assignment[index] if index < len(assignment) else {
                    'status': 'unavailable', 'reason': routing['reasons'][role]
                }
                target = resolution.get('target', {})
                harness = target.get('harness')
                task_id = f'{phase}/{role}/{index + 1}'
                tasks.append({
                    'id': task_id,
                    'phase': phase,
                    'role': role.title(),
                    'instance': index + 1,
                    'assigned_harness': harness,
                    'assigned_agent': 'antigravity' if harness == 'agy' else harness,
                    'assigned_model': target.get('model'),
                    'assigned_effort': target.get('effort'),
                    'resolution': resolution,
                    'depends_on': preceding,
                })
                stage.append(task_id)
            preceding = stage
    return tasks


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-id", required=True)
    parser.add_argument("--mode", choices=["neutral", "orca"], default="orca")
    parser.add_argument("--dry-run", action="store_true", default=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--start-approved", action="store_true")
    parser.add_argument("--workspace", "--root", type=Path)
    lifecycle = load_lifecycle()
    parser.add_argument('--scenario', choices=list(lifecycle['scenarios']), default='standard')
    parser.add_argument('--builder-model')
    parser.add_argument('--builder-harness')
    args = parser.parse_args()
    scenario = lifecycle['scenarios'][args.scenario]
    if args.scenario == 'roles':
        parser.error('use roles.py for role configuration')
    if args.mode != "orca":
        parser.error("adapter requires --mode orca")
    if args.execute and not args.start_approved:
        parser.error("--execute requires recorded Owner Start approval")
    audit = f".planning/{args.plan_id}/orca"
    commands = [["orca", "orchestration", "run-create", "--objective", args.plan_id, "--json"]]
    wait_loop_command = [
        "orca",
        "orchestration",
        "check",
        "--wait",
        "--types",
        "worker_done,escalation,question",
        "--timeout-ms",
        "900000",
        "--json",
    ]
    command = [sys.executable, str(SCRIPTS / 'roles.py'), 'preflight',
               '--scenario', args.scenario, '--mode', args.mode]
    for field in ('workspace', 'builder_model', 'builder_harness'):
        value = getattr(args, field)
        if value is not None:
            command.extend(['--' + field.replace('_', '-'), str(value)])
    try:
        routing = json.loads(subprocess.check_output(command, text=True))
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        parser.error(f'preflight failed: {error}')
    tasks = task_plan(lifecycle, scenario, routing)
    blocked = routing['status'] == 'blocked'
    if blocked and (args.apply or args.execute):
        parser.error('role routing unavailable; inspect dry-run resolution traces before dispatch')
    orchestrator = routing.get('orchestrator') or {}
    if args.apply and orchestrator.get('mode') != 'orca':
        warnings = '; '.join(orchestrator.get('warnings') or []) or 'orca orchestrator unavailable'
        parser.error(f'cannot apply Orca run ({warnings})')
    if args.apply and 'intake' in scenario['phases'] and not args.start_approved:
        parser.error("--apply requires recorded Owner Start approval")
    plan = {
        "mode": "execute-plan" if args.execute else "apply" if args.apply else "dry-run",
        "run": {"owner_task": args.plan_id},
        "tasks": tasks,
        "routing_status": "unavailable" if blocked else "resolved",
        "decision_tasks": [gate["name"] for gate in lifecycle["owner_gates"]
                           if gate["phase"] in scenario["phases"]],
        "scenario": args.scenario,
        "delegated_owner": scenario["delegated_owner"],
        "preflight": routing,
        "audit": {"run_map": f"{audit}/run-map.json", "decision_packets": f"{audit}/decision-packets/"},
        "coordinator_wait_loop": wait_loop_command,
        "orca_calls": [] if not args.apply else commands,
        "planned_orca_commands": commands,
    }
    if args.apply:
        receipt = json.loads(subprocess.check_output(commands[0], text=True))
        plan["apply_receipt"] = receipt
        plan["warning"] = "Run created; task DAG/Dispatch remains explicit adapter follow-up."
    if args.execute:
        plan["warning"] = (
            "Start approved; worktree/Dispatch commands require reviewed task specs and role-to-harness mapping. "
            "Coordinator must maintain active supervision loop."
        )
    print(json.dumps(plan, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
