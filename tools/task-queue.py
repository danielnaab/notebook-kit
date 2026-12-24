#!/usr/bin/env python3
"""Show the workspace's task queue from tasks.facts.json (contracts/tasks-1.md): read-only, no scheduling.

With no flags, list the active tasks that have arrived: `surface_on` (the earlier of `review_on` and `due`) on or
before today. With task paths, list only those, and exit 1 if any is still arrived or not a task: the post-check of a
triage pass (docs/tasks.md#working-the-queue). --next ranks a few candidates to work on, --sweep lists in-progress and
waiting tasks with no `review_on`. --date fixes today; --json prints the same for a program.

The tasks come only from the facts file. A facts file that no longer matches the task records gets a warning to run
`just index`. Exit 0 clean (or skipped: `tasks: false` in notebook-kit.yaml), 1 a named task still arrived or unknown,
2 a missing or unreadable facts file or a malformed notebook-kit.yaml (on stderr).
"""
from __future__ import annotations

import argparse
from datetime import date
import importlib.util
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_settings  # noqa: E402
import vault  # noqa: E402

FACTS = "tasks.facts.json"
PRIORITY = {"high": 0, None: 1, "normal": 1, "low": 2}
FIELDS = ("id", "path", "title", "status", "surface_on", "due", "review_on", "priority", "updated", "blockers_open")
NEXT = 3


def _check_tasks():
    spec = importlib.util.spec_from_file_location("check_tasks", Path(__file__).resolve().parent / "check-tasks.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load(path: Path) -> dict:
    """The tasks/1 document at path; ValueError saying why it cannot be read."""
    if not path.is_file():
        raise ValueError("missing: run just index")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("not JSON (empty or damaged): run just index") from None
    if not isinstance(doc, dict) or doc.get("contract") != "tasks/1" or not isinstance(doc.get("tasks"), list):
        raise ValueError("not a tasks/1 document: run just index")
    return doc


def is_stale(root: Path, path: Path) -> bool:
    """Whether the facts file no longer matches the task records (the index tool's own check)."""
    try:
        tasks = _check_tasks()
        doc = tasks.facts(root)
    except Exception:  # a record the generator cannot read is check-tasks' report, not the queue's
        return False
    return doc is not None and not tasks.facts_current(path, doc)


def arrived(task: dict, today: str) -> bool:
    return bool(task.get("active") and task.get("surface_on") and task["surface_on"] <= today)


def ranked(tasks: list[dict], today: str) -> list[tuple[str, dict]]:
    """(reason, task) for every candidate, best first: arrived due dates, arrived reviews, in-progress, ready tasks
    with no open blockers, then ready tasks with open blockers. Within a tier: priority (high, unset or normal, low),
    earliest due, oldest updated, path."""
    def key(task):
        return (PRIORITY.get(task.get("priority"), 1), task.get("due") or "9999-99-99",
                task.get("updated") or "0000-00-00", task["path"])

    tiers = []
    for task in tasks:
        if not task.get("active"):
            continue
        due, status = task.get("due"), task.get("status")
        if due and due <= today:
            tiers.append(((0, due), f"due {due}", task))
        elif arrived(task, today):
            tiers.append(((1, task["surface_on"]), f"review {task['surface_on']}", task))
        elif status == "in-progress":
            tiers.append(((2, ""), "in progress", task))
        elif status == "ready" and not task.get("blockers_open"):
            tiers.append(((3, ""), "ready", task))
        elif status == "ready":
            tiers.append(((4, ""), "ready, blocked", task))
    tiers.sort(key=lambda t: (t[0], key(t[2])))
    return [(reason, task) for _, reason, task in tiers]


def swept(tasks: list[dict]) -> list[dict]:
    """In-progress and waiting tasks with no review_on, least recently updated first."""
    found = [t for t in tasks if t.get("status") in ("in-progress", "waiting") and not t.get("review_on")]
    return sorted(found, key=lambda t: (t.get("updated") or "0000-00-00", t["path"]))


def repo_path(root: Path, given: str) -> str:
    """A task path as tasks/1 names it, from the repository's top (an absolute path inside root is made relative)."""
    path = Path(given)
    if path.is_absolute() and path.resolve().is_relative_to(root):
        return path.resolve().relative_to(root).as_posix()
    return path.as_posix()


def line(task: dict, when: str | None) -> str:
    text = f"{when or '-':<10}  {task.get('status') or '-':<11}  {task.get('title')}  {task['path']}"
    if task.get("blockers_open"):
        text += f"  (blocked by {', '.join(task['blockers_open'])})"
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="task records to check (repository-relative); exit 1 if any arrived")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root (default: cwd)")
    parser.add_argument("--date", type=date.fromisoformat, help="today, as YYYY-MM-DD (default: the real date)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--next", action="store_true", help="rank a few candidates to work on")
    mode.add_argument("--sweep", action="store_true", help="list in-progress and waiting tasks with no review_on")
    parser.add_argument("--limit", type=int, default=NEXT, help=f"candidates --next shows (default {NEXT})")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args()
    if args.paths and (args.next or args.sweep):
        parser.error("task paths go with the arrived list, not --next or --sweep")
    root = args.root.resolve()
    today = (args.date or date.today()).isoformat()
    mode = "next" if args.next else "sweep" if args.sweep else "arrived"

    try:
        settings = kit_settings.load(root)
    except ValueError as error:
        print(f"nb-queue: {error}", file=sys.stderr)
        return 2
    if settings.get("tasks") is False:
        if args.json:
            print(json.dumps({"date": today, "mode": mode, "skipped": True, "tasks": []}, indent=2))
        else:
            print(f"Task queue: skipped (tasks: false in {kit_settings.SETTINGS_FILE}).")
        return 0
    rel = f"{vault.tasks_path(root)}/{FACTS}"
    try:
        doc = load(root / rel)
    except ValueError as error:
        print(f"nb-queue: {rel}: {error}", file=sys.stderr)
        return 2
    stale = is_stale(root, root / rel)
    if stale and args.paths:
        print(f"nb-queue: {rel} is stale: run just index before the post-check", file=sys.stderr)
        return 2
    if stale:
        print(f"nb-queue: {rel} is stale: run just index (showing it as committed)", file=sys.stderr)
    tasks = [t for t in doc["tasks"] if isinstance(t, dict) and isinstance(t.get("path"), str)]

    unknown, code = [], 0
    if mode == "next":
        rows = ranked(tasks, today)
        total, rows = len(rows), rows[:max(args.limit, 0)]
    elif mode == "sweep":
        rows = [(None, t) for t in swept(tasks)]
    else:
        pool = tasks
        if args.paths:
            by_path = {t["path"]: t for t in tasks}
            wanted = [repo_path(root, p) for p in args.paths]
            unknown = [p for p in wanted if p not in by_path]
            pool = [by_path[p] for p in dict.fromkeys(wanted) if p in by_path]
        rows = [(None, t) for t in sorted((t for t in pool if arrived(t, today)),
                                          key=lambda t: (t["surface_on"], t["path"]))]
        code = int(bool(args.paths and (rows or unknown)))

    if args.json:
        out = [{k: t.get(k) for k in FIELDS} | ({"reason": reason} if mode == "next" else {}) for reason, t in rows]
        result = {"date": today, "mode": mode, "stale": stale, "tasks": out}
        if unknown:
            result["unknown"] = unknown
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return code
    for path in unknown:
        print(f"not a task in {rel}: {path}", file=sys.stderr)
    if mode == "next":
        print(f"Next on {today}: {len(rows)} of {total} candidates." if rows else f"Next on {today}: no candidates.")
        for n, (reason, task) in enumerate(rows, 1):
            print(f"{n}. {reason}: {task.get('title')}  {task['path']}"
                  + (f"  (blocked by {', '.join(task['blockers_open'])})" if task.get("blockers_open") else ""))
    elif mode == "sweep":
        print(f"In progress or waiting with no review_on, least recently updated first: {len(rows)}.")
        for _, task in rows:
            print(line(task, task.get("updated")))
    else:
        scope = "of the tasks named " if args.paths else ""
        print(f"Arrived on {today} {scope}(surface_on on or before it): {len(rows)}.")
        for _, task in rows:
            print(line(task, task["surface_on"]))
    return code


if __name__ == "__main__":
    sys.exit(main())
