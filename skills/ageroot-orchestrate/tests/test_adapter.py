"""Exercise role routing in the adapter without calling Orca."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ADAPTER = Path(__file__).resolve().parents[1] / 'orca/adapter.py'


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / '.agents').mkdir()
        binaries = self.root / 'bin'
        binaries.mkdir()
        for name in ('codex', 'claude'):
            binary = binaries / name
            binary.write_text('#!/bin/sh\nexit 0\n')
            binary.chmod(0o755)
        self.env = dict(os.environ, PATH=str(binaries), XDG_CONFIG_HOME=str(self.root / 'xdg'))
        (self.root / '.agents/roles.yaml').write_text('''version: 1
roles:
  coordinator:
    targets:
      - harness: codex
        model: gpt-test
  researcher:
    targets:
      - harness: claude
        model: claude-research
  builder:
    targets:
      - harness: codex
        model: gpt-builder
  reviewer:
    targets:
      - harness: codex
        model: gpt-review
      - harness: claude
        model: claude-review
''')

    def run_adapter(self, *args, cwd=None):
        return subprocess.run([sys.executable, '-I', str(ADAPTER), '--plan-id', 'test', *args],
                              cwd=cwd or self.root, env=self.env, text=True, capture_output=True)

    def test_dynamic_models_and_reviewer_independence(self):
        result = self.run_adapter('--workspace', str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['routing_status'], 'resolved')
        self.assertEqual(next(task for task in plan['tasks'] if task['role'] == 'Builder')['assigned_model'], 'gpt-builder')
        reviewer = next(task for task in plan['tasks'] if task['role'] == 'Reviewer')
        self.assertEqual(reviewer['assigned_model'], 'claude-review')
        self.assertEqual(reviewer['assigned_harness'], 'claude')
        self.assertEqual(reviewer['resolution']['candidate_index'], 1)
        self.assertEqual(plan['orca_calls'], [])

    def test_nested_workspace_auto_discovery(self):
        nested = self.root / 'nested'
        nested.mkdir()
        result = self.run_adapter(cwd=nested)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['routing_status'], 'resolved')

    def test_disabled_role_blocks_apply_before_orca_call(self):
        (self.root / '.agents/roles.local.yaml').write_text('version: 1\nroles:\n  builder:\n    targets: []\n')
        dry = self.run_adapter()
        self.assertEqual(dry.returncode, 0, dry.stderr)
        plan = json.loads(dry.stdout)
        self.assertEqual(plan['routing_status'], 'unavailable')
        self.assertEqual(next(task for task in plan['tasks'] if task['role'] == 'Reviewer')['resolution']['reason'], 'builder-unavailable-for-independence')
        apply = self.run_adapter('--apply')
        self.assertEqual(apply.returncode, 2)
        self.assertIn('role routing unavailable', apply.stderr)

    def test_opaque_builder_family_cannot_establish_independence(self):
        path = self.root / '.agents/roles.yaml'
        path.write_text(path.read_text().replace('gpt-builder', 'default'))
        result = self.run_adapter()
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['routing_status'], 'unavailable')
        self.assertEqual(next(task for task in plan['tasks'] if task['role'] == 'Reviewer')['resolution']['reason'], 'builder-family-unverified')

    def test_auto_routes_two_reviewers_in_parallel(self):
        binary = self.root / 'bin/opencode'
        binary.write_text('#!/bin/sh\nexit 0\n')
        binary.chmod(0o755)
        path = self.root / '.agents/roles.yaml'
        path.write_text(path.read_text() + '      - harness: opencode\n        model: bifrost/auto\n')
        result = self.run_adapter('--scenario', 'auto')
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['routing_status'], 'resolved')
        self.assertEqual(plan['preflight']['independence'], 'unverified')
        tasks = [task for task in plan['tasks'] if task['phase'] == 'implementation']
        self.assertEqual([task['role'] for task in tasks], ['Builder', 'Reviewer', 'Reviewer'])
        self.assertEqual([task['assigned_model'] for task in tasks[1:]], ['claude-review', 'bifrost/auto'])
        self.assertEqual(tasks[1]['depends_on'], [tasks[0]['id']])
        self.assertEqual(tasks[1]['depends_on'], tasks[2]['depends_on'])
        self.assertNotEqual(tasks[1]['id'], tasks[2]['id'])
        self.assertIn('Author', {task['role'] for task in plan['tasks']})
        self.assertIn('Integrator', {task['role'] for task in plan['tasks']})

    def test_auto_honors_builder_route_before_explicit_model(self):
        binary = self.root / 'bin/omp'
        binary.write_text('#!/bin/sh\nexit 0\n')
        binary.chmod(0o755)
        path = self.root / '.agents/roles.yaml'
        path.write_text(path.read_text().replace(
            '  builder:\n    targets:\n',
            '  builder:\n    targets:\n      - harness: omp\n        model: code\n',
        ))
        plan = json.loads(self.run_adapter('--scenario', 'auto').stdout)
        self.assertEqual(plan['routing_status'], 'resolved')
        self.assertEqual(plan['preflight']['independence'], 'unverified')
        builder = next(task for task in plan['tasks'] if task['role'] == 'Builder')
        self.assertEqual((builder['assigned_harness'], builder['assigned_model']), ('omp', 'code'))

    def test_coordinator_prefers_explicit_and_can_fall_back_to_lead(self):
        binary = self.root / 'bin/omp'
        binary.write_text('#!/bin/sh\nexit 0\n')
        binary.chmod(0o755)
        path = self.root / '.agents/roles.yaml'
        original = path.read_text().replace(
            '  coordinator:\n    targets:\n',
            '  coordinator:\n    targets:\n      - harness: omp\n        model: lead\n',
        )
        path.write_text(original)
        plan = json.loads(self.run_adapter('--scenario', 'plan').stdout)
        self.assertEqual(plan['tasks'][0]['assigned_model'], 'gpt-test')
        path.write_text(original.replace('harness: codex\n        model: gpt-test',
                                         'harness: missing\n        model: gpt-test'))
        plan = json.loads(self.run_adapter('--scenario', 'plan').stdout)
        self.assertEqual(plan['tasks'][0]['assigned_model'], 'lead')

    def test_auto_blocks_without_two_eligible_reviewers(self):
        result = self.run_adapter('--scenario', 'auto')
        plan = json.loads(result.stdout)
        self.assertEqual(plan['preflight']['reasons']['reviewer'], 'no-compatible-review-panel')

    def test_plan_has_no_builder_or_review(self):
        result = self.run_adapter('--scenario', 'plan')
        plan = json.loads(result.stdout)
        self.assertEqual([task['role'] for task in plan['tasks']], ['Coordinator', 'Researcher', 'Author'])
        self.assertEqual(plan['decision_tasks'], ['Start'])

    def test_review_requires_builder_provenance(self):
        result = self.run_adapter('--scenario', 'review')
        plan = json.loads(result.stdout)
        self.assertEqual(plan['preflight']['reasons']['reviewer'], 'builder-provenance-required')
        result = self.run_adapter('--scenario', 'review', '--builder-model', 'gpt-builder',
                                  '--builder-harness', 'codex')
        self.assertEqual(json.loads(result.stdout)['tasks'][0]['assigned_model'], 'claude-review')

    def test_execute_requires_owner_start(self):
        result = self.run_adapter('--execute')
        self.assertEqual(result.returncode, 2)
        self.assertIn('Owner Start approval', result.stderr)


if __name__ == '__main__':
    unittest.main()
