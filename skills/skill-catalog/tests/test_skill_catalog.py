"""Tests for the skill-catalog cold APM catalog."""

import http.server
import json
import os
import shutil
import socketserver
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER = REPO_ROOT / "skills/skill-catalog/scripts/skill_catalog.py"
PYTHON = "/usr/bin/python3"


def _write_skill(root: Path, skill_id: str, repo: str) -> None:
    d = root / ".agents/skills" / skill_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(f"---\nname: {skill_id}\ndescription: Useful {skill_id}\n---\n# {skill_id}\n", encoding="utf-8")


class _DescriptionServer:
    def __init__(self, responses):
        self.responses = responses
        self.requests = []
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                outer.requests.append(self.path)
                status, body = outer.responses.get(self.path, (404, {"message": "not found"}))
                data = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    @property
    def base(self):
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)


class SkillCatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="skill-catalog-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cold = self.root / ".agents/skill-catalog"
        self.cold.mkdir(parents=True)
        (self.cold / "apm.yml").write_text("name: cold\nversion: 0.1.0\ntargets:\n  - agent-skills\ndependencies:\n  apm: []\n")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        apm = self.bin / "apm"
        apm.write_text("#!/bin/sh\nexit 0\n")
        apm.chmod(0o755)
        self.env = dict(os.environ, APM_BIN=str(apm), GITHUB_TOKEN="", GH_TOKEN="")

    def _lockfile(self, deployed_ids, total=40, repos=None, empty_description=False):
        repos = repos or ["alpha/one", "beta/two", "gamma/three"]
        deps = []
        for i in range(total):
            repo = repos[i % len(repos)]
            skill_id = f"skill-{i:02d}"
            dep = {
                "repo_url": repo,
                "name": skill_id,
                "version": "1.0.0",
                "host": "github.com",
                "deployed_files": [f".agents/skills/{skill_id}", f".agents/skills/{skill_id}/SKILL.md"],
            }
            if skill_id in deployed_ids:
                _write_skill(self.cold, skill_id, repo)
            deps.append(dep)
        # Write YAML without needing PyYAML in tests.
        lines = ["lockfile_version: '4'", "dependencies:"]
        for dep in deps:
            lines.append(f"- repo_url: {dep['repo_url']}")
            lines.append(f"  name: {dep['name']}")
            lines.append(f"  version: {dep['version']}")
            lines.append("  host: github.com")
            lines.append("  deployed_files:")
            for f in dep["deployed_files"]:
                lines.append(f"  - {f}")
        (self.cold / "apm.lock.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _run(self, *args, env=None):
        args = list(args)
        marker = args.index("--api-base")
        base = args[marker + 1]
        del args[marker:marker + 2]
        injector = (
            "import runpy, sys; path, base = sys.argv[1:3]; "
            "ns = runpy.run_path(path); ns['main'].__globals__['GITHUB_API_BASE'] = base; "
            "raise SystemExit(ns['main'](sys.argv[3:]))"
        )
        return subprocess.run(
            [PYTHON, "-c", injector, str(RUNNER), base, "--project-root", str(self.root), *args],
            env=env or self.env,
            text=True,
            capture_output=True,
        )

    def _desc_responses(self, base):
        responses = {}
        for repo in self.repos:
            responses[f"/repos/{repo}"] = (200, {"description": f"desc for {repo}"})
        return responses

    def test_partial_three_then_five_of_forty(self):
        self.repos = ["alpha/one", "beta/two", "gamma/three"]
        self._lockfile(["skill-00", "skill-01", "skill-02"], total=40)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(server.requests), 3)
        _write_skill(self.cold, "skill-03", "alpha/one")
        _write_skill(self.cold, "skill-04", "beta/two")
        # Lockfile stays 40 entries but now 5 are deployed.
        self._lockfile(["skill-00", "skill-01", "skill-02", "skill-03", "skill-04"], total=40)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(server.requests), 3)
            index = (self.cold / "_index.md").read_text()
            self.assertIn("Installed cold skills: 5 across 3 repositories.", index)
            alpha = next((self.cold / "repos").glob("alpha-one-*.md")).read_text()
            self.assertIn("Installed skills: 2", alpha)
            beta = next((self.cold / "repos").glob("beta-two-*.md")).read_text()
            self.assertIn("Installed skills: 2", beta)
            gamma = next((self.cold / "repos").glob("gamma-three-*.md")).read_text()
            self.assertIn("Installed skills: 1", gamma)

    def test_ignores_unlocked_and_nested_supporting_skill_md(self):
        self.repos = ["alpha/one"]
        self._lockfile(["skill-00"], total=1, repos=self.repos)
        # Deployed but not locked.
        _write_skill(self.cold, "unlocked-skill", "alpha/one")
        # Nested supporting SKILL.md under a locked skill.
        nested = self.cold / ".agents/skills/skill-00/examples/nested"
        nested.mkdir(parents=True)
        (nested / "SKILL.md").write_text("---\nname: nested\n---\n")
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
        index = (self.cold / "_index.md").read_text()
        self.assertIn("Installed cold skills: 1", index)
        self.assertNotIn("unlocked-skill", index)
        self.assertNotIn("nested", index)

    def test_sync_runs_apm_commands_with_cold_cwd(self):
        self.repos = ["alpha/one"]
        self._lockfile(["skill-00"], total=1, repos=self.repos)
        log = self.root / "apm.log"
        apm = self.bin / "apm"
        apm.write_text(f"#!/bin/sh\necho \"$PWD|$*\" >> {log}\nexit 0\n")
        apm.chmod(0o755)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
        lines = log.read_text().splitlines()
        self.assertTrue(lines)
        for line in lines:
            cwd, invocation = line.split("|", 1)
            self.assertEqual(Path(cwd).resolve(), self.cold.resolve())
        self.assertEqual([line.split("|", 1)[1] for line in lines], ["install"])

    def test_deployed_hot_invocation(self):
        self.repos = ["alpha/one"]
        self._lockfile(["skill-00"], total=1, repos=self.repos)
        # Simulate direct hot deployment of skill-catalog itself.
        deployed = self.root / ".agents/skills/skill-catalog"
        shutil.copytree(RUNNER.parent.parent, deployed)
        runner = deployed / "scripts/skill_catalog.py"
        r = subprocess.run(
            [PYTHON, str(runner), "pipeline-invalid"],
            text=True,
            capture_output=True,
        )
        self.assertNotEqual(r.returncode, 0)
        result = subprocess.run([PYTHON, str(runner), "sync", "--help"], capture_output=True)
        self.assertEqual(result.returncode, 0)

    def test_partial_three_then_add_and_remove_two(self):
        self.repos = ["alpha/one", "beta/two", "gamma/three"]
        deployed = ["skill-00", "skill-01", "skill-02"]
        self._lockfile(deployed, total=40)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(server.requests), 3)
            self.assertEqual(sorted(server.requests), sorted(f"/repos/{x}" for x in self.repos))
            index = (self.cold / "_index.md").read_text()
            self.assertIn("Installed cold skills: 3 across 3 repositories.", index)
            for skill in deployed:
                link = self.cold / "repos" / f"{skill.replace('skill-0', '')}"  # ignored
            repo_files = sorted((self.cold / "repos").glob("*.md"))
            self.assertEqual(len(repo_files), 3)
            for repo_file in repo_files:
                content = repo_file.read_text()
                for line in content.splitlines():
                    if line.startswith("- [") and "](" in line:
                        target = line.split("](", 1)[1].split(")", 1)[0]
                        self.assertTrue((repo_file.parent / target).resolve().is_file(), target)
            for line in index.splitlines():
                if line.startswith("- [") and "](" in line:
                    target = line.split("](", 1)[1].split(")", 1)[0]
                    self.assertTrue((self.cold / target).resolve().is_file(), target)
            first = (self.cold / "_index.md").read_bytes()
            repo_bytes = {p.name: p.read_bytes() for p in repo_files}

            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((self.cold / "_index.md").read_bytes(), first)
            self.assertEqual({p.name: p.read_bytes() for p in (self.cold / "repos").glob("*.md")}, repo_bytes)

        # Remove one deployed entry (3 -> 2) and refresh the lockfile.
        shutil.rmtree(self.cold / ".agents/skills/skill-02")
        self._lockfile(["skill-00", "skill-01"], total=40)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            index = (self.cold / "_index.md").read_text()
            self.assertIn("Installed cold skills: 2 across 2 repositories.", index)
            self.assertNotIn("gamma/three", index)
            self.assertEqual(index.count("](repos/"), 2)

    def test_empty_description_is_valid(self):
        self.repos = ["alpha/one"]
        self._lockfile(["skill-00"], total=1, repos=self.repos)
        with _DescriptionServer({"/repos/alpha/one": (200, {"description": None})}) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stderr, "")
            self.assertEqual(len(server.requests), 1)
            self.assertIn("alpha/one", (self.cold / "_index.md").read_text())

    def test_http_failure_preserves_previous_indexes(self):
        self.repos = ["alpha/one", "beta/two"]
        self._lockfile(["skill-00", "skill-01"], total=2, repos=self.repos)
        with _DescriptionServer(self._desc_responses("")) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertEqual(r.returncode, 0, r.stderr)
        before = {
            p.relative_to(self.cold).as_posix(): p.read_bytes()
            for p in [self.cold / "_index.md", *sorted((self.cold / "repos").glob("*.md"))]
        }
        skill = self.cold / ".agents/skills/skill-00/SKILL.md"
        manifest_before = (self.cold / "apm.lock.yaml").read_bytes()
        (self.bin / "apm").write_text(
            '#!/bin/sh\nrm .agents/skills/skill-00/SKILL.md\n'
            'printf "\\n# changed\\n" >> apm.lock.yaml\n'
        )
        with _DescriptionServer({"/repos/alpha/one": (500, {})}) as server:
            r = self._run("sync", "--api-base", server.base)
            self.assertNotEqual(r.returncode, 0)
        after = {
            p.relative_to(self.cold).as_posix(): p.read_bytes()
            for p in [self.cold / "_index.md", *sorted((self.cold / "repos").glob("*.md"))]
        }
        self.assertEqual(before, after)
        self.assertTrue(skill.is_file())
        self.assertEqual((self.cold / "apm.lock.yaml").read_bytes(), manifest_before)

if __name__ == "__main__":
    unittest.main()
