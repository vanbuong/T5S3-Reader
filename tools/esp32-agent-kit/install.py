#!/usr/bin/env python3
"""Install the ESP32 agent kit (Claude Code skills and rules) into a project.

    python3 install.py PATH_TO_PROJECT [--dry-run] [--force]

Upstream skills are fetched from GitHub at the commits pinned in manifest.json
and copied unmodified. Files you edited after a previous install are kept and
reported, unless --force is given. CLAUDE.md is never touched.

Needs Python 3.10+ and git. Re-run it to repair or upgrade an installation.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent
LOCK_PATH = ".claude/esp32-agent-kit.lock.json"
LICENSE_DIR = ".claude/third-party-licenses"


def git(cwd, *args):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def fetch_source(source, dest):
    """Check out exactly the pinned commit into dest."""
    dest.mkdir()
    git(dest, "init", "-q")
    git(dest, "config", "core.autocrlf", "false")
    git(dest, "fetch", "-q", "--depth", "1", source["repo"], source["commit"])
    git(dest, "checkout", "-q", "FETCH_HEAD")
    if git(dest, "rev-parse", "HEAD") != source["commit"]:
        sys.exit(f"{source['repo']}: fetched commit does not match the manifest")


def collect_files(manifest, roots):
    """Map each destination path to the source file that provides it."""
    excluded = set(manifest["exclude_dirs"])
    files = {}
    for item in manifest["items"]:
        src = roots[item["source"]] / item["from"]
        if src.is_file():
            files[item["to"]] = src
            continue
        found = [p for p in sorted(src.rglob("*")) if p.is_file() and not excluded & set(p.relative_to(src).parts)]
        if not found:
            sys.exit(f"{item['source']}: nothing found at {item['from']}")
        for path in found:
            files[f"{item['to']}/{path.relative_to(src).as_posix()}"] = path
    for name, source in manifest["sources"].items():
        if source["license"]:
            files[f"{LICENSE_DIR}/{name}.txt"] = roots[name] / source["license"]
    return files


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def install(project, files, old_hashes, force, dry_run):
    """Copy files into project. Returns (hashes for the lock file, locally edited paths)."""
    hashes, conflicts = {}, []

    for rel, src in files.items():
        dest, new, current = project / rel, digest(src), digest(project / rel)
        if current not in (None, new, old_hashes.get(rel)) and not force:
            conflicts.append(rel)
            if rel in old_hashes:
                hashes[rel] = old_hashes[rel]
            continue
        hashes[rel] = new
        if current == new:
            continue
        print(f"  {'add   ' if current is None else 'update'} {rel}")
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())
            dest.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)

    # Files an earlier kit version installed that this one no longer ships.
    for rel in sorted(set(old_hashes) - set(files)):
        dest = project / rel
        if digest(dest) not in (None, old_hashes[rel]) and not force:
            conflicts.append(rel)
            continue
        if dest.is_file():
            print(f"  remove {rel}")
            if not dry_run:
                dest.unlink()
                for parent in dest.relative_to(project).parents:
                    if parent == Path(".") or any((project / parent).iterdir()):
                        break
                    (project / parent).rmdir()

    return hashes, conflicts


def main():
    parser = argparse.ArgumentParser(description="Install the ESP32 agent kit into a project.")
    parser.add_argument("project", type=Path, help="root directory of the ESP32 project")
    parser.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    parser.add_argument("--force", action="store_true", help="overwrite files that were edited locally")
    args = parser.parse_args()

    project = args.project.resolve()
    if not project.is_dir():
        sys.exit(f"not a directory: {project}")

    manifest = json.loads((KIT_DIR / "manifest.json").read_text(encoding="utf-8"))
    lock_file = project / LOCK_PATH
    old_hashes = json.loads(lock_file.read_text(encoding="utf-8"))["files"] if lock_file.is_file() else {}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        roots = {"kit": KIT_DIR}
        for name, source in manifest["sources"].items():
            print(f"fetching {name} @ {source['commit'][:7]}")
            roots[name] = Path(tmp) / name
            fetch_source(source, roots[name])

        files = collect_files(manifest, roots)
        hashes, conflicts = install(project, files, old_hashes, args.force, args.dry_run)

    if not args.dry_run:
        lock = {
            "sources": {n: {"repo": s["repo"], "commit": s["commit"]} for n, s in manifest["sources"].items()},
            "files": dict(sorted(hashes.items())),
        }
        lock_file.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")

    print(f"{len(files)} files checked{' (dry run, nothing written)' if args.dry_run else ''}")
    if conflicts:
        print("kept because they differ from what the kit installed (--force overwrites):")
        for rel in conflicts:
            print(f"  {rel}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
