#!/usr/bin/env python3
"""Generate the vault's OKF index.md listings from note frontmatter (OKF v0.2 §8), and the tasks facts.

Every folder in the bundle that holds notes gets an index: headed sections of `* [Title](path) - description`,
from each note's `title` and `description`. The bundle root's index declares `okf_version`; the tasks folder's
index lists active tasks by status and the ten most recently completed. Hidden folders and `.okfignore` matches
are skipped. The tasks folder also gets tasks.facts.json, its task records for other programs (contracts/tasks-1.md),
unless notebook-kit.yaml sets `tasks: false` (then one is removed); a facts file that differs only in its `producer` is current.
With --check, nothing is written and the exit code is 1 if any file is missing or stale, 2 if notebook-kit.yaml
is malformed.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

import kit_settings
import vault


def _check_tasks():
    spec = importlib.util.spec_from_file_location("check_tasks", Path(__file__).resolve().parent / "check-tasks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stale(root: Path) -> dict[str, str | None]:
    """Repository-relative path -> content to write, for each index or facts file that is missing or stale; None for a
    facts file to remove (`tasks: false`).

    ValueError (naming the file) when notebook-kit.yaml is malformed.
    """
    result = {}
    for rel, content in vault.expected_indexes(root).items():
        path = root / rel
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            result[rel] = content
    tasks = _check_tasks()
    rel = f"{tasks.tasks_path(root)}/{tasks.FACTS}"
    if kit_settings.load(root).get("tasks", True) is False:
        path = root / rel
        # no task records, so no facts: a seeded file goes, but never through a symlinked folder
        inside = path.parent.resolve().is_relative_to(root.resolve())
        if (path.is_file() or path.is_symlink()) and inside and tasks.safe(root, path.parent):
            result[rel] = None
    else:
        doc = tasks.facts(root)
        if doc is not None and not tasks.facts_current(root / rel, doc):
            result[rel] = tasks.render(doc)
    return result


def write(path: Path, content: str | None) -> None:
    """Write a generated file, or remove it (None); a symlinked facts file is replaced, never written through."""
    if path.name == "tasks.facts.json" and (path.is_symlink() or content is None):
        path.unlink()
    if content is not None:
        path.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root (default: cwd)")
    parser.add_argument("--check", action="store_true", help="Report missing or stale files; write nothing")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        files = stale(root)
    except ValueError as error:
        print(f"nb-index: {error}", file=sys.stderr)
        return 2
    if not args.check:
        for rel, content in files.items():
            write(root / rel, content)
    verb, gone = ("stale or missing", "to remove") if args.check else ("written", "removed")
    for rel, content in files.items():
        print(f"{verb if content is not None else gone}: {rel}")
    removed = sum(content is None for content in files.values())
    print(f"Indexes: {len(files) - removed} {verb}." + (f" {removed} {gone}." if removed else ""))
    if args.check and files:
        print("Run `just index` to regenerate them.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
