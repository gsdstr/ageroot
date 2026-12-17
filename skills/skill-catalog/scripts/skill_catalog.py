#!/usr/bin/python3
"""Cold skill catalog synchronization.

Requires /usr/bin/python3 with PyYAML for lockfile parsing. Network access is
used only by `sync`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import hashlib
import fcntl
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote, urlsplit
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

DEFAULT_COLD_DIR = Path(".agents/skill-catalog")
DEPLOY_SKILLS = Path(".agents/skills")
DIRECT_ENTRY_RE = re.compile(r"^\.agents/skills/([^/]+)/SKILL\.md$")
GITHUB_API_BASE = "https://api.github.com"


def _load_yaml(text: str):
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - interpreter guard
        raise RuntimeError(
            "PyYAML is required for skill-catalog lockfile parsing; run with /usr/bin/python3"
        ) from exc
    return yaml.safe_load(text)


def _project_root(args: argparse.Namespace) -> Path:
    return Path(args.project_root).expanduser().resolve()


def _cold_dir(args: argparse.Namespace) -> Path:
    root = _project_root(args)
    if args.cold_dir:
        return Path(args.cold_dir).expanduser().resolve()
    return root / DEFAULT_COLD_DIR


def _normalize_github_slug(value: str) -> str:
    slug = re.sub(r"^https?://", "", value.strip())
    slug = re.sub(r"^github\.com/", "", slug, flags=re.IGNORECASE)
    slug = slug.strip("/")
    if slug.endswith(".git"):
        slug = slug[:-4]
    parts = [p for p in slug.split("/") if p]
    if len(parts) >= 2:
        return f"{parts[0]}/{parts[1]}"
    return slug


def _canonical_repo(dep: dict) -> Tuple[str, str, str, bool]:
    """Return (group_key, display_name, api_repo, is_github)."""
    source = str(dep.get("source") or "").strip()
    repo_url = str(dep.get("repo_url") or "").strip()
    materialization = str(dep.get("materialization_repo_url") or "").strip()
    host = str(dep.get("host") or "").strip().lower()

    if source == "local" or repo_url.startswith("_local/"):
        return (repo_url or "local").lower(), repo_url or "local", "", False

    source_url = repo_url or materialization
    url_host = urlsplit(source_url).hostname if "://" in source_url else None
    if (host or url_host) not in (None, "", "github.com"):
        return f"{host or url_host}:{source_url}", source_url, "", False
    api_repo = _normalize_github_slug(source_url)
    display = _normalize_github_slug(materialization) if materialization else api_repo
    if not display:
        display = api_repo or repo_url
    is_github = (not host or host == "github.com") and "/" in api_repo
    return api_repo.lower(), display, api_repo, is_github


def read_catalog(cold_dir: Path) -> List[dict]:
    """Read locked, deployed direct skill entry points from the cold project."""
    lock_path = cold_dir / "apm.lock.yaml"
    if not lock_path.is_file():
        return []
    data = _load_yaml(lock_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return []
    deps = data.get("dependencies") or []
    if not isinstance(deps, list):
        return []

    entries: List[dict] = []
    seen: set = set()
    for dep in deps:
        if not isinstance(dep, dict):
            continue
        deployed_files = dep.get("deployed_files") or []
        if not isinstance(deployed_files, list):
            continue
        group_key, display, api_repo, is_github = _canonical_repo(dep)
        for rel in deployed_files:
            if not isinstance(rel, str):
                continue
            match = DIRECT_ENTRY_RE.fullmatch(rel)
            if not match or match.group(1) in {".", ".."}:
                continue
            skill_id = match.group(1)
            entry_file = cold_dir / rel
            if not entry_file.resolve().is_relative_to((cold_dir / DEPLOY_SKILLS).resolve()):
                continue
            if not entry_file.is_file():
                continue
            unique = (group_key, skill_id, entry_file.resolve())
            if unique in seen:
                continue
            seen.add(unique)
            entries.append(
                {
                    "id": skill_id,
                    "api_repo": api_repo,
                    "repo_key": group_key,
                    "repo": display,
                    "is_github": is_github,
                    "skill_rel": rel,
                    "skill_path": entry_file,
                }
            )
    entries.sort(key=lambda e: (e["repo_key"], e["id"]))
    return entries


def fetch_repo_description(repo: str) -> str:
    """Fetch one GitHub repository description. Empty/None description is valid."""
    url = f"{GITHUB_API_BASE}/repos/{quote(repo, safe=chr(47))}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ageroot-skill-catalog",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    request = urllib.request.Request(url, headers=headers)
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"unexpected GitHub response for {repo}")
    description = payload.get("description")
    if description is None:
        return ""
    return str(description).strip()


def _repo_filename(key: str) -> str:
    slug = re.sub(r"[^a-z0-9._-]+", "-", key.lower()).strip("-") or "repo"
    return f"{slug}.md"


def _one_line(text: str) -> str:
    return re.sub(r"([\\`*_{}\[\]()<>#+!&~|])", r"\\\1", " ".join(str(text).split()))


def render_indexes(entries: Sequence[dict], descriptions: Dict[str, str]) -> Dict[str, str]:
    """Render root index plus per-repository Markdown files."""
    groups: Dict[str, dict] = {}
    for entry in entries:
        key = entry["repo_key"]
        group = groups.setdefault(
            key,
            {"key": key, "repo": entry["repo"], "skills": [], "filename": _repo_filename(key)},
        )
        group["skills"].append(entry)

    files: Dict[str, str] = {}
    root_lines = [
        "# Cold skill catalog",
        "",
        f"Installed cold skills: {len(entries)} across {len(groups)} repositories.",
        "",
        "## Repositories",
        "",
    ]
    if not groups:
        root_lines.append("No cold skills are currently installed.")
        root_lines.append("")

    for key in sorted(groups):
        group = groups[key]
        skills = sorted(group["skills"], key=lambda e: e["id"])
        repo = _one_line(group["repo"])
        description = _one_line(descriptions.get(key, ""))
        count_label = "1 skill" if len(skills) == 1 else f"{len(skills)} skills"
        repo_lines = [f"# {repo}", ""]
        if description:
            repo_lines.extend([description, ""])
        repo_lines.append(f"Installed skills: {len(skills)}")
        repo_lines.append("")
        for entry in skills:
            link = "../" + quote(entry["skill_rel"])
            lines = entry["skill_path"].read_text(encoding="utf-8").splitlines()
            metadata = {}
            if lines and lines[0] == "---" and "---" in lines[1:]:
                end = lines.index("---", 1)
                metadata = _load_yaml("\n".join(lines[1:end])) or {}
            if not isinstance(metadata, dict):
                metadata = {}
            name = _one_line(metadata.get("name") or entry["id"])
            summary = _one_line(metadata.get("description") or "")
            repo_lines.append(f"- [{name}]({link})" + (f" — {summary}" if summary else ""))
        repo_lines.append("")
        page = "\n".join(repo_lines)
        digest = hashlib.sha256((key + "\n" + page).encode()).hexdigest()
        filename = group["filename"].removesuffix(".md") + f"-{digest}.md"
        files[f"repos/{filename}"] = page
        summary = f" — {description}" if description else ""
        root_lines.append(f"- [{repo}](repos/{filename}){summary} ({count_label})")
    root_lines.append("")
    files["_index.md"] = "\n".join(root_lines)
    return files


def write_indexes_atomically(cold_dir: Path, renders: Dict[str, str]) -> None:
    """Replace generated indexes only after all content is ready."""
    with tempfile.TemporaryDirectory(prefix=".index-stage-", dir=cold_dir) as tmp:
        stage = Path(tmp)
        for rel, content in renders.items():
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        for rel in renders:
            if rel == "_index.md":
                continue
            destination = cold_dir / rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / rel, destination)
        os.replace(stage / "_index.md", cold_dir / "_index.md")
    for old_page in (cold_dir / "repos").glob("*.md"):
        if (
            re.fullmatch(r"[a-z0-9._-]+-[0-9a-f]{64}\.md", old_page.name)
            and f"repos/{old_page.name}" not in renders
        ):
            try:
                old_page.unlink()
            except OSError as exc:
                print(f"Warning: could not remove obsolete page {old_page}: {exc}", file=sys.stderr)


def run_apm(cold_dir: Path, argv: Sequence[str]) -> None:
    apm_bin = os.environ.get("APM_BIN") or "apm"
    result = subprocess.run(
        [apm_bin, *argv],
        cwd=str(cold_dir),
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(
            f"apm {' '.join(argv)} failed in {cold_dir} (exit {result.returncode})"
            + (f": {detail}" if detail else "")
        )


def cmd_sync(args: argparse.Namespace) -> int:
    cold_dir = _cold_dir(args)
    if not cold_dir.is_dir():
        print(f"Error: cold catalog directory not found: {cold_dir}", file=sys.stderr)
        return 1
    if not (cold_dir / "apm.yml").is_file():
        print(f"Error: cold manifest not found: {cold_dir / 'apm.yml'}", file=sys.stderr)
        return 1

    try:
        with (cold_dir / ".sync-lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            with tempfile.TemporaryDirectory(prefix=".sync-", dir=cold_dir) as tmp:
                backup = Path(tmp)
                paths = (DEPLOY_SKILLS, Path("apm.lock.yaml"))
                for rel in paths:
                    existing = cold_dir / rel
                    if existing.is_dir():
                        shutil.copytree(existing, backup / rel, symlinks=True)
                    elif existing.is_file():
                        shutil.copy2(existing, backup / rel)
                try:
                    if args.update:
                        run_apm(cold_dir, ["update", "--yes"])
                    run_apm(cold_dir, ["install"])
                    entries = read_catalog(cold_dir)
                    descriptions: Dict[str, str] = {}
                    for entry in entries:
                        key = entry["repo_key"]
                        if key in descriptions:
                            continue
                        if entry["is_github"]:
                            descriptions[key] = fetch_repo_description(entry["api_repo"])
                        else:
                            descriptions[key] = ""
                    renders = render_indexes(entries, descriptions)
                    write_indexes_atomically(cold_dir, renders)
                except Exception:
                    for rel in paths:
                        live = cold_dir / rel
                        saved = backup / rel
                        if live.is_symlink() or live.is_file():
                            live.unlink()
                        elif live.is_dir():
                            shutil.rmtree(live)
                        if saved.exists():
                            live.parent.mkdir(parents=True, exist_ok=True)
                            os.replace(saved, live)
                    raise
    except Exception as exc:
        print(f"Error: sync failed; previous indexes preserved: {exc}", file=sys.stderr)
        return 1

    repos = len({e["repo_key"] for e in entries})
    print(f"Synced {len(entries)} skills across {repos} repositories: {cold_dir / '_index.md'}")
    return 0


def _add_common(parser: argparse.ArgumentParser, suppress: bool = False) -> None:
    default = argparse.SUPPRESS if suppress else None
    parser.add_argument(
        "--project-root",
        default=default,
        help="Project root containing .agents/skill-catalog (default: current directory)",
    )
    parser.add_argument("--cold-dir", default=default, help="Cold APM project directory")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill_catalog.py",
        description="Synchronize the cold Ageroot skill catalog.",
    )
    _add_common(parser)
    parser.set_defaults(project_root=".", cold_dir=None)
    sub = parser.add_subparsers(dest="command", required=True)

    sync = sub.add_parser("sync", help="Run apm update/install in the cold project and rebuild indexes")
    _add_common(sync, suppress=True)
    sync.add_argument("--update", action="store_true", help="Refresh cold dependency versions")
    sync.set_defaults(handler=cmd_sync)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
