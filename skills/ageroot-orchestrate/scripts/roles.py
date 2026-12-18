#!/usr/bin/env python3
"""Standalone, offline role routing. Requires only Python 3's standard library."""
from __future__ import annotations

import argparse
from functools import lru_cache
from itertools import combinations, product
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile



ROLES = ('coordinator', 'researcher', 'author', 'builder', 'reviewer', 'integrator')
HARNESSES = ('agy', 'codex', 'claude', 'opencode', 'omp', 'pi', 'hermes')
HOST_ORCHESTRATORS = {
    'orca': {
        'env_vars': ('ORCA_AGENT_SESSION_ID', 'ORCA_STRUCTURED_SESSION', 'ORCA_ENVIRONMENT', 'ORCA_CLI_COMMAND'),
        'process_names': ('orca', 'orcad', 'orca-server'),
        'cli': 'orca',
        'cli_env': 'ORCA_CLI_COMMAND',
        'status_args': ('status', '--json'),
        'runbook': 'orca/RUNBOOK.md',
        'implemented': True,
    },
    'herdal': {
        # TODO: verify exact Herdal session env vars, process names, and CLI binary.
        'env_vars': ('HERDAL_SESSION_ID', 'HERDAL_ENVIRONMENT', 'HERDAL_CLI_COMMAND'),
        'process_names': ('herdal', 'herdal-server'),
        'cli': 'herdal',
        'cli_env': 'HERDAL_CLI_COMMAND',
        'runbook': 'herdal/RUNBOOK.md',
        'implemented': False,
    },
}
# Defaults are preferences, not claims of subscription/model availability.
DEFAULT_MODELS = {
    'agy': 'gemini-4-hydrogen',
    'codex': 'gpt-5.6-sol',
    'claude': 'claude-sonnet-4-6',
    'hermes': 'default',
}
DEFAULTS = {
    role: {'targets': [
        {'harness': harness, 'model': DEFAULT_MODELS[harness]}
        for harness in (('codex', 'claude', 'agy', 'hermes')
                        if role in ('author', 'reviewer', 'integrator')
                        else tuple(DEFAULT_MODELS))
    ]}
    for role in ROLES
}


class ConfigError(ValueError):
    """Invalid role configuration, with source and line information."""


def parse_config(text: str, source: str = '<string>') -> dict:
    """Parse strict block YAML: two-space mappings and lists of target mappings.

    Deliberately excludes implicit YAML typing, anchors, tags, block scalars,
    flow collections (except []), and arbitrary YAML syntax.
    """
    lines = []

    def fail(number, message):
        raise ConfigError(f'{source}:line {number}: {message}')

    # Strip comments only outside quoted scalars. Preserve quoted # and colons.
    for number, raw in enumerate(text.splitlines(), 1):
        quote = None
        escaped = False
        end = len(raw)
        for index, char in enumerate(raw):
            if char == '\t':
                fail(number, 'tabs are unsupported')
            if escaped:
                escaped = False
                continue
            if quote == '"' and char == '\\':
                escaped = True
            elif quote and char == quote:
                quote = None
            elif not quote and char in ('"', "'"):
                quote = char
            elif not quote and char == '#' and (index == 0 or raw[index - 1].isspace()):
                end = index
                break
        body = raw[:end].rstrip()
        if not body:
            continue
        indent = len(body) - len(body.lstrip(' '))
        if indent % 2:
            fail(number, 'indentation must use multiples of two spaces')
        lines.append((indent, body[indent:], number))
    if not lines:
        fail(1, 'expected version and roles mapping')

    def scalar(value, number):
        if value == '[]':
            return []
        if value.startswith('"'):
            try:
                result = json.loads(value)
            except (ValueError, TypeError):
                fail(number, 'invalid double-quoted scalar')
            if not isinstance(result, str):
                fail(number, 'expected string scalar')
            return result
        if value.startswith("'"):
            if not re.fullmatch(r"'(?:[^']|'')*'", value):
                fail(number, 'invalid single-quoted scalar')
            return value[1:-1].replace("''", "'")
        if value.lower() in ('null', '~', 'true', 'false', '.nan', '.inf', '+.inf', '-.inf'):
            fail(number, 'null, boolean, and non-finite numeric scalars are unsupported')
        if re.fullmatch(r'[0-9]+', value):
            return int(value)
        if re.fullmatch(r'[-+]?(?:[0-9][0-9_]*(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?|\.[0-9]+(?:[eE][-+]?[0-9]+)?|0[xob][0-9a-fA-F_]+)', value):
            fail(number, 'numeric identifiers must be quoted')
        if not value or any(c in value for c in '{}[]&*!|>\'"') or ': ' in value or value.startswith(('-', '?', '@', '`')):
            fail(number, 'unsupported scalar or flow structure')
        return value

    def pair(body, number):
        match = re.fullmatch(r'([A-Za-z_][A-Za-z0-9_-]*):(?: +(.*))?', body)
        if not match:
            fail(number, 'expected block mapping key: value')
        return match.group(1), match.group(2)

    def mapping(index, indent, initial=None):
        result = {}
        locations = {}

        def put(key, raw_value, number, next_index, key_indent):
            if key in result:
                fail(number, f'duplicate key: {key}')
            locations[key] = number
            if raw_value is not None:
                result[key] = scalar(raw_value, number)
            else:
                if next_index >= len(lines) or lines[next_index][0] != key_indent + 2:
                    fail(number, f'{key} requires a value')
                result[key], next_index = block(next_index, key_indent + 2)
            return next_index

        if initial is not None:
            key, raw_value, number = initial
            index = put(key, raw_value, number, index, indent)
        while index < len(lines) and lines[index][0] == indent:
            _, body, number = lines[index]
            key, raw_value = pair(body, number)
            index = put(key, raw_value, number, index + 1, indent)
        if index < len(lines) and lines[index][0] > indent:
            fail(lines[index][2], 'unexpected indentation')
        # Retain locations separately for schema diagnostics without polluting data.
        positions[id(result)] = locations
        return result, index

    def block(index, indent):
        if not lines[index][1].startswith('- '):
            return mapping(index, indent)
        result = []
        while index < len(lines) and lines[index][0] == indent:
            _, body, number = lines[index]
            if not body.startswith('- '):
                fail(number, 'expected target list item')
            key, value = pair(body[2:], number)
            item, index = mapping(index + 1, indent + 2, (key, value, number))
            result.append(item)
        return result, index

    positions = {}
    if lines[0][0] != 0:
        fail(lines[0][2], 'top-level mapping must be unindented')
    data, index = mapping(0, 0)
    if index != len(lines):
        fail(lines[index][2], 'unexpected content')

    def shape(value, fields, label, number):
        if not isinstance(value, dict) or set(value) != set(fields):
            fail(number, f'{label} must contain exactly {", ".join(fields)}')

    shape(data, ('version', 'roles'), 'configuration', 1)
    if type(data['version']) is not int or data['version'] != 1:
        fail(positions[id(data)]['version'], 'version must be integer 1')
    if not isinstance(data['roles'], dict):
        fail(positions[id(data)]['roles'], 'roles must be a block mapping')
    for role, definition in data['roles'].items():
        number = positions[id(data['roles'])][role]
        if role not in ROLES:
            fail(number, f'unknown role: {role}')
        shape(definition, ('targets',), f'role {role}', number)
        targets = definition['targets']
        if not isinstance(targets, list):
            fail(number, f'{role}.targets must be a list')
        for target in targets:
            if not isinstance(target, dict) or not ({'harness', 'model'}.issubset(target) and set(target).issubset({'harness', 'model', 'effort'})):
                fail(number, 'candidate must contain harness, model, and optional effort')
            for key in ('harness', 'model'):
                value = target[key]
                if not isinstance(value, str) or not value.strip() or value != value.strip() or any(ord(c) < 32 for c in value):
                    fail(positions[id(target)][key], f'{key} must be a nonempty string')
            if 'effort' in target:
                value = target['effort']
                if not isinstance(value, str) or not value.strip() or value != value.strip() or any(ord(c) < 32 for c in value):
                    fail(positions[id(target)]['effort'], 'effort must be a nonempty string')
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', target['harness']):
                fail(positions[id(target)]['harness'], 'harness must be a PATH binary name')
    return data


def discover_workspace(explicit=None) -> Path:
    if explicit is not None:
        root = Path(explicit).expanduser().resolve()
        if not root.is_dir():
            raise ConfigError(f'workspace is not a directory: {root}')
        return root
    cwd = Path.cwd().resolve()
    for root in (cwd, *cwd.parents):
        if (root / '.agents').is_dir():
            return root
    raise ConfigError('no .agents/ workspace found; pass --workspace or --root')


def global_config_path() -> Path:
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'ageroot' / 'roles.yaml'


def load_roles(workspace: Path) -> dict:
    """Load every file strictly, then pick each role's entire winning definition."""
    layers = []
    for layer, path in (('local', workspace / '.agents/roles.local.yaml'),
                        ('team', workspace / '.agents/roles.yaml'),
                        ('global', global_config_path())):
        if path.exists():
            layers.append((layer, path, parse_config(path.read_text(encoding='utf-8'), str(path))['roles']))
    layers.append(('builtin', None, DEFAULTS))
    active = {}
    for role in ROLES:
        for layer, path, definitions in layers:
            if role in definitions:
                active[role] = {'layer': layer, 'path': str(path) if path else None,
                                'targets': [dict(t) for t in definitions[role]['targets']]}
                break
    return active


def model_family(model: str) -> str:
    name = model.lower().split('/')[-1]
    for prefix, family in (('gpt-', 'gpt'), ('codex', 'gpt'), ('o1', 'gpt'), ('o3', 'gpt'),
                           ('o4', 'gpt'), ('gemini', 'gemini'), ('claude', 'claude'),
                           ('llama', 'llama'), ('qwen', 'qwen'), ('deepseek', 'deepseek'),
                           ('mimo', 'mimo')):
        if name.startswith(prefix):
            return family
    # An opaque/default model cannot establish Reviewer family independence.
    return 'unknown'


def readiness(target: dict) -> str:
    if target['harness'] == 'orca' or shutil.which(target['harness']) is None:
        return 'missing'
    # Binary presence verifies a known invocation surface only. Model access is
    # deliberately unverified offline (no provider/auth/network probe).
    return 'supported' if target['harness'] in ('agy', 'codex', 'claude') else 'unverified'


def resolve(role: str, active: dict, exclude_models=(), exclude_families=()) -> dict:
    config = active[role]
    result = {'version': 1, 'role': role, 'status': 'unavailable', 'layer': config['layer'],
              'target': None, 'candidate_index': None, 'rejections': []}
    for index, target in enumerate(config['targets']):
        state = readiness(target)
        family = model_family(target['model'])
        reason = None
        if target['model'] in exclude_models:
            reason = 'excluded-model'
        elif exclude_families and (family == 'unknown' or family in exclude_families):
            reason = 'excluded-family' if family != 'unknown' else 'unverified-family'
        elif state == 'missing':
            reason = 'missing-binary'
        if reason:
            result['rejections'].append({'candidate_index': index, 'target': target,
                                         'readiness': state, 'reason': reason})
            continue
        result.update(status='resolved', target=target, candidate_index=index,
                      readiness=state, family=family)
        return result
    result['reason'] = 'disabled' if not config['targets'] else 'targets-exhausted'
    return result


ROUTED_HARNESSES = {'opencode', 'omp', 'pi'}
ROUTES = {'auto', 'code', 'plan', 'lead'}
PREFERRED_ROUTE = {'researcher': 'auto', 'author': 'plan', 'builder': 'code', 'integrator': 'code'}


def route_name(target):
    return target['model'].rsplit('/', 1)[-1]


def routed(target):
    return target['harness'] in ROUTED_HARNESSES and route_name(target) in ROUTES


@lru_cache(maxsize=1)
def host_binaries():
    return {harness: shutil.which(harness) for harness in HARNESSES}


def discover(active):
    return {
        harness: {'binary': path, 'declared_routes': sorted({
            target['model'] for config in active.values() for target in config['targets']
            if target['harness'] == harness and routed(target)
        }), 'route_access': 'unverified'}
        for harness, path in host_binaries().items()
    }


def candidates(role, active, prefer_route=False):
    config = active[role]
    result = []
    seen = set()
    for index, target in enumerate(config['targets']):
        key = target['harness'], target['model']
        state = readiness(target)
        if key in seen or state == 'missing':
            continue
        if role == 'coordinator' and routed(target) and route_name(target) != 'lead':
            continue
        seen.add(key)
        result.append(dict(role=role, status='resolved', layer=config['layer'],
                           target=target, candidate_index=index, readiness=state,
                           family=model_family(target['model']), routed=routed(target)))
    if role == 'coordinator':
        result.sort(key=lambda item: item['routed'])
    elif prefer_route and role in PREFERRED_ROUTE:
        result.sort(key=lambda item: not (item['routed'] and
                    route_name(item['target']) == PREFERRED_ROUTE[role]))
    return result


def review_compatible(builder, reviewer, practical):
    families = builder['family'], reviewer['family']
    if 'unknown' not in families:
        return families[0] != families[1]
    return practical and all(item['family'] != 'unknown' or item['routed']
                             for item in (builder, reviewer))


def review_assignment(builders, reviewers, count, practical):
    options = []
    first_explicit = min((item['candidate_index'] for item in builders if not item['routed']
                          and 'candidate_index' in item), default=float('inf'))
    for builder, panel in product(builders, combinations(reviewers, count)):
        if not all(review_compatible(builder, reviewer, practical) for reviewer in panel):
            continue
        explicit = [reviewer for reviewer in panel if not reviewer['routed']]
        if not explicit:
            continue
        panel = tuple(explicit + [reviewer for reviewer in panel if reviewer['routed']])
        group = (builder, *panel)
        families = {item['family'] for item in group} - {'unknown'}
        harnesses = {item['target']['harness'] for item in group}
        # A route placed ahead of explicit Builders expresses a preference
        # that outweighs the optional third known family.
        priority = builder['candidate_index'] if practical and builder['routed'] else first_explicit
        score = (min(priority, first_explicit), -len(families), -len(harnesses)) if practical else ()
        options.append((score, builder, panel))
    return min(options, key=lambda option: option[0], default=None)


def _parent_process_names(pid: int | None = None, max_depth: int = 32) -> list[str]:
    names = []
    current = os.getppid() if pid is None else pid
    seen = set()
    for _ in range(max_depth):
        if current <= 1 or current in seen:
            break
        seen.add(current)
        proc_dir = Path(f'/proc/{current}')
        try:
            comm = (proc_dir / 'comm').read_text(encoding='utf-8', errors='replace').strip().lower()
            if comm:
                names.append(comm)
            status_text = (proc_dir / 'status').read_text(encoding='utf-8', errors='replace')
        except OSError:
            break
        match = re.search(r'^PPid:\s+(\d+)', status_text, re.MULTILINE)
        if not match:
            break
        current = int(match.group(1))
    return names


def _resolve_host_cli(spec: dict, env_map: dict, which_fn) -> str | None:
    cli_env = spec.get('cli_env')
    if cli_env and env_map.get(cli_env):
        candidate = env_map[cli_env].strip()
        if candidate:
            resolved = which_fn(candidate)
            if resolved:
                return resolved
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return which_fn(spec['cli'])


def _check_host_runtime(cli_path: str, spec: dict) -> tuple[bool, str | None]:
    status_args = spec.get('status_args')
    if not status_args:
        return True, None
    try:
        completed = subprocess.run(
            [cli_path, *status_args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or f'exit {completed.returncode}').strip()
        return False, detail
    try:
        payload = json.loads(completed.stdout)
    except ValueError:
        return True, None
    if isinstance(payload, dict):
        if payload.get('ok') is False:
            return False, str(payload.get('error') or 'status returned ok=false')
        app = (payload.get('result') or {}).get('app') if isinstance(payload.get('result'), dict) else None
        if isinstance(app, dict) and app.get('running') is False and not app.get('restarting'):
            return False, 'host app is not running'
    return True, None


def detect_host(mode: str = 'auto', env: dict | None = None,
                which=None, ancestors: list[str] | None = None,
                runtime_check=None) -> dict:
    env_map = os.environ if env is None else env
    which_fn = shutil.which if which is None else which
    runtime_fn = _check_host_runtime if runtime_check is None else runtime_check
    requested = mode.strip().lower()
    if requested == 'auto' and env_map.get('AGEROOT_ORCHESTRATOR'):
        requested = env_map['AGEROOT_ORCHESTRATOR'].strip().lower()
    valid_modes = ('auto', 'neutral', *HOST_ORCHESTRATORS)
    if requested not in valid_modes:
        raise ValueError(f'unknown orchestrator mode: {requested}')
    if requested == 'neutral':
        return {
            'version': 1, 'host': None, 'mode': 'neutral',
            'readiness': 'ready', 'cli': None, 'runbook': None,
            'signals': ['override:neutral'], 'warnings': [],
        }
    detected_host = None
    signals = []
    if requested in HOST_ORCHESTRATORS:
        detected_host = requested
        signals = [f'override:{requested}']
    else:
        for host_name, spec in HOST_ORCHESTRATORS.items():
            matched_env = [var for var in spec['env_vars'] if env_map.get(var)]
            if matched_env:
                detected_host = host_name
                signals = [f'env:{var}' for var in matched_env]
                break
        if detected_host is None:
            proc_names = [p.lower() for p in (_parent_process_names() if ancestors is None else ancestors)]
            for host_name, spec in HOST_ORCHESTRATORS.items():
                matched_proc = [p for p in proc_names if p in spec['process_names']]
                if matched_proc:
                    detected_host = host_name
                    signals = [f'process:{matched_proc[0]}']
                    break
    if detected_host is None:
        return {
            'version': 1, 'host': None, 'mode': 'neutral',
            'readiness': 'ready', 'cli': None, 'runbook': None,
            'signals': [], 'warnings': [],
        }
    spec = HOST_ORCHESTRATORS[detected_host]
    if not spec.get('implemented', True):
        warning = (f"Host orchestrator '{detected_host}' ({', '.join(signals)}) "
                   f"is not yet implemented (TODO stub); falling back to neutral mode.")
        return {
            'version': 1, 'host': detected_host, 'mode': 'neutral',
            'readiness': 'unavailable', 'cli': None, 'runbook': None,
            'signals': signals, 'warnings': [warning],
        }
    cli_path = _resolve_host_cli(spec, env_map, which_fn)
    if not cli_path:
        warning = (f"Detected host orchestrator '{detected_host}' ({', '.join(signals)}), "
                   f"but CLI '{spec['cli']}' is unavailable; falling back to neutral mode.")
        return {
            'version': 1, 'host': detected_host, 'mode': 'neutral',
            'readiness': 'unavailable', 'cli': None, 'runbook': None,
            'signals': signals, 'warnings': [warning],
        }
    runtime_ok, runtime_detail = runtime_fn(cli_path, spec)
    if not runtime_ok:
        detail_suffix = f' ({runtime_detail})' if runtime_detail else ''
        warning = (f"Detected host orchestrator '{detected_host}' ({', '.join(signals)}), "
                   f"but runtime check failed{detail_suffix}; falling back to neutral mode.")
        return {
            'version': 1, 'host': detected_host, 'mode': 'neutral',
            'readiness': 'unavailable', 'cli': cli_path, 'runbook': None,
            'signals': signals, 'warnings': [warning],
        }
    return {
        'version': 1, 'host': detected_host, 'mode': detected_host,
        'readiness': 'ready', 'cli': cli_path, 'runbook': spec['runbook'],
        'signals': signals, 'warnings': [],
    }


def preflight(lifecycle, name, active, source=None, details=False, mode='auto'):
    scenario = lifecycle['scenarios'][name]
    phases = lifecycle['phases']
    roles = dict.fromkeys(role for phase in scenario['phases'] for role in phases[phase]['work_order'])
    roles.update(dict.fromkeys(scenario.get('standalone_roles', [])))
    practical = scenario['review_policy'] == 'practical'
    instances = scenario['instances']
    choices = {role: candidates(role, active, practical) for role in roles}
    assignments = {role: options[:instances.get(role, 1)] for role, options in choices.items()}
    reasons = {}
    if 'reviewer' in roles:
        count = instances.get('reviewer', 1)
        builders = choices.get('builder', [source] if source else [])
        selection = review_assignment(builders, choices['reviewer'], count, practical)
        if selection:
            _, builder, panel = selection
            if 'builder' in roles:
                assignments['builder'] = [builder]
            assignments['reviewer'] = list(panel)
        else:
            assignments['reviewer'] = []
            reasons['reviewer'] = ('builder-provenance-required' if 'builder' not in roles and source is None
                                   else 'builder-unavailable-for-independence' if not builders
                                   else 'builder-family-unverified' if all(
                                       b['family'] == 'unknown' and not (practical and b['routed']) for b in builders)
                                   else 'no-compatible-review-panel')
    for role in roles:
        if len(assignments[role]) < instances.get(role, 1):
            reasons.setdefault(role, 'disabled' if not active[role]['targets'] else 'targets-exhausted')
    minimum = {phase: sum(instances.get(role, 1) for role in phases[phase]['work_order'])
               for phase in scenario['phases']}
    if any(turns > phases[phase]['budget_slice']['agent_turns'] for phase, turns in minimum.items()):
        reasons['budget'] = 'minimum-turns-exceed-phase-budget'
    if sum(minimum.values()) > lifecycle['budget_limits']['agent_turns']:
        reasons['budget'] = 'minimum-turns-exceed-total-budget'
    evidence = [item for role in ('builder', 'reviewer') for item in assignments.get(role, [])]
    result = dict(version=1, scenario=name, status='blocked' if reasons else 'ready',
                  orchestrator=detect_host(mode=mode),
                  assignments=assignments, minimum_phase_turns=minimum,
                  independence=('unverified' if any(item['family'] == 'unknown' for item in evidence)
                                else 'verified-families') if 'reviewer' in roles and not reasons else None,
                  runtime='unverified')
    if reasons:
        result['reasons'] = reasons
    if details or reasons:
        result['candidates'] = {role: {'layer': active[role]['layer'], 'targets': [
            dict(target=target, readiness=readiness(target), family=model_family(target['model']))
            for target in active[role]['targets']]} for role in roles}
    return result


def dump_config(roles: dict) -> str:
    lines = ['version: 1', 'roles:']
    for role, definition in roles.items():
        lines.append(f'  {role}:')
        targets = definition['targets']
        if not targets:
            lines.append('    targets: []')
        else:
            lines.append('    targets:')
            for target in targets:
                lines.extend([f'      - harness: {json.dumps(target["harness"])}',
                              f'        model: {json.dumps(target["model"])}'])
                if 'effort' in target and target['effort'] is not None:
                    lines.append(f'        effort: {json.dumps(target["effort"])}')
    return '\n'.join(lines) + '\n'


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix=f'.{path.name}.', delete=False) as stream:
            temporary = stream.name
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def setup(workspace: Path, scope: str, non_interactive: bool) -> dict:
    path = {'local': workspace / '.agents/roles.local.yaml',
            'team': workspace / '.agents/roles.yaml', 'global': global_config_path()}[scope]
    available = [harness for harness in HARNESSES if shutil.which(harness)]
    existing = parse_config(path.read_text(encoding='utf-8'), str(path))['roles'] if path.exists() else {}
    roles = {role: existing.get(role, {'targets': [dict(t) for t in DEFAULTS[role]['targets']
                                                  if t['harness'] in available]}) for role in ROLES}
    if not non_interactive:
        print(f'Detected harnesses: {", ".join(available) or "none"}; destination: {path}', file=sys.stderr)
        if input('Write configuration (preserving configured roles)? [y/N] ').strip().lower() not in ('y', 'yes'):
            return {'version': 1, 'status': 'cancelled', 'path': str(path)}
    content = dump_config(roles)
    parse_config(content, str(path))
    atomic_write(path, content)
    return {'version': 1, 'status': 'written', 'path': str(path), 'harnesses': available}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--workspace', '--root', dest='workspace', default=argparse.SUPPRESS)
    # Accept workspace flags both before and after the subcommand.
    parser.add_argument('--workspace', '--root', dest='workspace')
    commands = parser.add_subparsers(dest='command', required=True)
    show = commands.add_parser('show', parents=[common])
    show.add_argument('--format', choices=('text', 'json'), default='text')
    show.add_argument('--json', action='store_true', help='alias for --format json')
    route = commands.add_parser('resolve', parents=[common])
    route.add_argument('role', choices=ROLES)
    route.add_argument('--exclude-model', action='append', default=[])
    route.add_argument('--exclude-family', action='append', default=[])
    commands.add_parser('discover', parents=[common])
    detect = commands.add_parser('detect-host', parents=[common])
    detect.add_argument('--mode', choices=('auto', 'neutral', *HOST_ORCHESTRATORS), default='auto')
    check = commands.add_parser('preflight', parents=[common])
    check.add_argument('--scenario', default='auto')
    check.add_argument('--mode', choices=('auto', 'neutral', *HOST_ORCHESTRATORS), default='auto')
    check.add_argument('--details', action='store_true')
    check.add_argument('--builder-model')
    check.add_argument('--builder-harness')
    configure = commands.add_parser('setup', parents=[common])
    scope = configure.add_mutually_exclusive_group()
    for name in ('local', 'team', 'global'):
        scope.add_argument('--' + name, dest='scope', action='store_const', const=name)
    configure.set_defaults(scope='local')
    configure.add_argument('--non-interactive', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.command == 'detect-host':
            print(json.dumps(detect_host(mode=args.mode)))
            return 0
        # Machine-wide setup also works before a workspace exists.
        workspace = (Path.cwd() if args.command == 'setup' and args.scope == 'global'
                     and args.workspace is None else discover_workspace(args.workspace))
        if args.command == 'setup':
            print(json.dumps(setup(workspace, args.scope, args.non_interactive), indent=2))
        else:
            active = load_roles(workspace)
            if args.command == 'resolve':
                print(json.dumps(resolve(args.role, active, args.exclude_model, args.exclude_family), indent=2))
            elif args.command == 'discover':
                print(json.dumps({'version': 1, 'harnesses': discover(active)}))
            elif args.command == 'preflight':
                source = None
                if bool(args.builder_model) != bool(args.builder_harness):
                    parser.error('provide both --builder-model and --builder-harness')
                if args.builder_model:
                    target = dict(model=args.builder_model, harness=args.builder_harness)
                    source = dict(target=target, family=model_family(args.builder_model), routed=routed(target))
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                from validate import load_lifecycle
                lifecycle = load_lifecycle()
                if args.scenario not in lifecycle['scenarios']:
                    parser.error(f'unknown scenario: {args.scenario}')
                print(json.dumps(preflight(lifecycle, args.scenario, active, source, args.details, mode=args.mode)))
            elif args.format == 'json' or args.json:
                print(json.dumps({'version': 1, 'roles': active}, indent=2))
            else:
                print(f'{"ROLE":<14} {"LAYER":<8} TARGETS (in priority order)')
                for role, config in active.items():
                    targets = ', '.join(
                        f'{t["harness"]}/{t["model"]}' + (f' (effort: {t["effort"]})' if t.get('effort') else '') + f' [{readiness(t)}]'
                        for t in config['targets']
                    )
                    print(f'{role:<14} {config["layer"]:<8} {targets or "disabled"}')
        return 0
    except (ValueError, KeyError, OSError, EOFError) as error:
        print(json.dumps({'version': 1, 'status': 'error', 'error': str(error)}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
