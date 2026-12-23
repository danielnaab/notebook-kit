"""Read-only validation of task records and their current-work index. No scheduling/actions.

The tasks folder is `notebook/tasks` unless knowledge-base.yaml sets `rules.checks.tasks.path`. Its index.md is
generated (`just index`), and so is tasks.facts.json beside it: the records' metadata as a tasks/1 document
(contracts/tasks-1.md) for other programs. This check fails when either is missing or stale.

Exit 0 clean (or skipped), 1 errors, 2 a malformed notebook-kit.yaml (on stderr). --findings prints only the errors,
one per line and sorted (`notebook/tasks/2026-11/x.md: invalid status`), with no summary and nothing when skipped.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import unquote

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_settings  # noqa: E402
import vault  # noqa: E402

STATUSES = {"ready", "in-progress", "waiting", "later", "completed", "canceled"}
ACTIVE = STATUSES - {"completed", "canceled"}
REQUIRED = {"type", "description", "status", "created", "updated", "owner", "project"}
DEFAULT_TASKS_PATH = "notebook/tasks"
RECORD = re.compile(r"^(\d{4}-\d{2})/([a-z0-9]+(?:-[a-z0-9]+)*)(?:\.md|/README\.md)$")
LINK = re.compile(r"\[[^\]\n]*\]\(([^\s)]+)\)")
FACTS = "tasks.facts.json"
UNREADABLE = "missing/invalid frontmatter or duplicate metadata keys"


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    pairs = loader.construct_pairs(node, deep=deep)
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate metadata key")
        result[key] = value
    return result


def lenient_timestamp(loader, node):
    # an unquoted date that is no date (2026-02-30) stays a string, so it is one invalid field, not unreadable metadata
    try:
        return loader.construct_yaml_timestamp(node)
    except (ValueError, AttributeError):  # AttributeError: an explicit !!timestamp that is no timestamp
        return loader.construct_scalar(node)


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)
UniqueLoader.add_constructor("tag:yaml.org,2002:timestamp", lenient_timestamp)


def frontmatter(text):
    match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.S)
    if not match:
        raise ValueError("missing frontmatter")
    meta = yaml.load(match.group(1), Loader=UniqueLoader)
    if not isinstance(meta, dict):
        raise ValueError("metadata must be a mapping")
    return meta, text[match.end():]


def as_date(value):
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    raise ValueError("expected ISO date")


def prose(text):
    lines, fence = [], None
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            kind = marker.group(1)[0]
            fence = None if fence == kind else kind if fence is None else fence
        elif not fence:
            lines.append(line)
    return re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S)


def tasks_path(root: Path) -> str:
    """Repository-relative tasks folder from knowledge-base.yaml, else the default (the index's own reading)."""
    return vault.tasks_path(root)


def safe(root, path):
    return not any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(root))


def scan(root: Path):
    """The tasks folder's Markdown files in walk order, generated listings left out, as (path, rel, problem, meta,
    body, text): problem is None for a readable record, else why it was not read. None when the folder is missing."""
    folder = root / tasks_path(root)
    if not folder.is_dir() or not safe(root, folder):
        return None
    candidates = list(folder.rglob("*.md"))
    record_paths = {p for p in candidates if RECORD.fullmatch(p.relative_to(folder).as_posix())}
    artifact_folders = {p.parent for p in record_paths if p.name == "README.md"}
    items = []
    for path in candidates:
        rel = path.relative_to(root).as_posix()
        if path.name in vault.RESERVED:
            continue  # generated listings (index.md) and logs are not task records
        if path not in record_paths:
            if not any(path.is_relative_to(p) for p in artifact_folders):
                items.append((path, rel, "unsupported task path (use creation-month/task-name.md)", None, None, None))
            continue
        if not safe(root, path) or not path.resolve().is_relative_to(folder.resolve()):
            items.append((path, rel, "task symlinks are not allowed", None, None, None))
            continue
        try:
            text = path.read_text(encoding="utf-8")
            meta, body = frontmatter(text)
        except (ValueError, TypeError, yaml.YAMLError, UnicodeError):
            items.append((path, rel, UNREADABLE, None, None, None))
            continue
        items.append((path, rel, None, meta, body, text))
    return items


def _string(value):
    return value if isinstance(value, str) and value.strip() else None


def _strings(value):
    ok = isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)
    return list(value) if ok else []


def _date(value):
    try:
        return as_date(value).isoformat()
    except (ValueError, TypeError):
        return None


def document(root: Path, items) -> dict:
    """The tasks/1 document (contracts/tasks-1.md) for scan()'s items."""
    tasks = []
    for path, rel, problem, meta, body, _ in items:
        if problem is not None:
            continue
        status = meta.get("status")
        status = status if isinstance(status, str) and status in STATUSES else None
        task = {"id": rel, "path": rel, "title": vault._title(meta, path, body), "status": status,
                "priority": meta.get("priority") if meta.get("priority") in ("high", "normal", "low") else None}
        task |= {key: _string(meta.get(key)) for key in ("description", "owner", "project")}
        task |= {key: _strings(meta.get(key, [])) for key in ("contexts", "blocked_by")}
        task |= {key: _date(meta.get(key)) for key in ("created", "updated", "due", "review_on", "completed")}
        task["active"] = status in ACTIVE
        dates = [d for d in (task["review_on"], task["due"]) if d]
        task["surface_on"] = min(dates) if task["active"] and dates else None
        tasks.append(task)
    statuses = {task["id"]: task["status"] for task in tasks}
    for task in tasks:
        task["blockers_open"] = [dep for dep in task["blocked_by"] if statuses.get(dep) not in ("completed", "canceled")
                                 ] if task["active"] else []
    skipped = [{"path": rel, "reason": problem} for _, rel, problem, *_ in items if problem == UNREADABLE]
    return {"contract": "tasks/1", "producer": {"tool": "notebook-kit", "version": version()},
            "tasks_path": PurePosixPath(tasks_path(root)).as_posix(), "tasks": sorted(tasks, key=lambda t: t["path"]),
            "skipped": sorted(skipped, key=lambda s: s["path"])}


def facts(root: Path) -> dict | None:
    """The tasks/1 document of root's task records; None when the tasks folder is missing or a symlink."""
    root = root.resolve()
    items = scan(root)
    return None if items is None else document(root, items)


def render(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def facts_current(path: Path, doc: dict) -> bool:
    """Whether path holds render(doc), ignoring its producer: a kit upgrade alone does not make it stale."""
    if path.is_symlink() or not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8")
        producer = json.loads(text).get("producer")
    except (ValueError, AttributeError, UnicodeError):
        return False
    valid = isinstance(producer, dict) and all(isinstance(producer.get(k), str) for k in ("tool", "version"))
    return valid and text == render({**doc, "producer": producer})


def version() -> str:
    """The kit's version: the first released heading in its CHANGELOG.md."""
    changelog = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
    match = re.search(r"^## v(\d+\.\d+\.\d+)\b", changelog.read_text(), re.M) if changelog.is_file() else None
    return match.group(1) if match else "unknown"


def validate(root: Path) -> list[str]:
    root = root.resolve()
    tasks_rel = tasks_path(root)
    folder = root / tasks_rel
    errors, records, bodies, dependencies = [], {}, {}, {}

    def error(path, message):
        errors.append(f"{path}: {message}")

    items = scan(root)
    if items is None:
        return [f"{tasks_rel}: missing directory or symlink"]
    for path, rel, problem, meta, body, raw in items:
        if problem is not None:
            error(rel, problem)
            continue
        records[rel], bodies[rel] = meta, body
        for key in sorted(REQUIRED):
            if key not in meta:
                error(rel, f"missing required field {key}")
        status = meta.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            error(rel, "invalid status")
            status = None
        if "type" in meta and meta["type"] != "Task":
            error(rel, "type must be Task")
        for key in ["description", "owner", "project"]:
            if key not in meta:
                continue
            if not isinstance(meta.get(key), str) or not meta[key].strip():
                error(rel, f"{key} must be a nonempty string")
        dates = {}
        for key in ["created", "updated", "due", "review_on", "completed"]:
            if key not in meta:
                continue
            try:
                dates[key] = as_date(meta[key])
            except (ValueError, TypeError):
                error(rel, f"{key} must be a YYYY-MM-DD date")
        if "created" in dates:
            month = RECORD.fullmatch(path.relative_to(folder).as_posix()).group(1)
            if dates["created"].strftime("%Y-%m") != month:
                error(rel, "creation month does not match path")
        if "created" in dates and "updated" in dates and dates["updated"] < dates["created"]:
            error(rel, "updated precedes created")
        if status == "completed" and "completed" not in dates:
            error(rel, "completed tasks require a completion date")
        if "completed" in dates:
            if status != "completed":
                error(rel, "completion date is only valid for completed status")
            if "created" in dates and dates["completed"] < dates["created"]:
                error(rel, "completion precedes created")
            if "updated" in dates and dates["completed"] > dates["updated"]:
                error(rel, "updated precedes completion")
        if "priority" in meta and meta["priority"] not in ("high", "normal", "low"):
            error(rel, "invalid priority")
        for key in ["contexts", "blocked_by"]:
            value = meta.get(key, [])
            if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
                error(rel, f"{key} must be a list of nonempty strings")
                value = []
            if key == "blocked_by":
                dependencies[rel] = value
        text = prose(body)
        if "{{" in raw:
            error(rel, "unresolved template placeholder")
        if not re.search(r"^# \S", text, re.M):
            error(rel, "missing task title")
        headings = list(re.finditer(r"^## ([^\n]+)\s*$", text, re.M))
        sections = {}
        for n, heading in enumerate(headings):
            name = heading.group(1).strip()
            end = headings[n + 1].start() if n + 1 < len(headings) else len(text)
            if name in sections:
                error(rel, "duplicate body section")
            sections[name] = text[heading.end():end].strip()
        required = {"Goal", "Sources"}
        if status in ACTIVE:
            required |= {"Next action", "Resurface when", "Done when"}
        if status == "waiting":
            required.add("Waiting on")
        if status in {"completed", "canceled"}:
            required.add("Outcome")
        for name in sorted(required):
            if not sections.get(name):
                error(rel, f"missing/empty section {name}")
        if not LINK.search(sections.get("Sources", "")):
            error(rel, "Sources requires a Markdown evidence/context link")
        for target in LINK.findall(text):
            name = unquote(target.split("#", 1)[0])
            if name and not re.match(r"[a-zA-Z][\w+.-]*:", name) and not (path.parent / name).exists():
                error(rel, "missing local navigation target")

    for rel, deps in dependencies.items():
        for dep in deps:
            if dep == rel or dep not in records:
                error(rel, "blocked_by must reference another existing task identifier")
    visiting, visited = set(), set()

    def visit(rel):
        if rel in visiting:
            error(rel, "dependency cycle")
            return
        if rel in visited:
            return
        visiting.add(rel)
        for dep in dependencies.get(rel, []):
            if dep in records:
                visit(dep)
        visiting.remove(rel)
        visited.add(rel)

    for rel in records:
        visit(rel)
    index = folder / vault.INDEX
    index_rel = index.relative_to(root).as_posix()
    if not index.is_file() or not safe(root, index):
        errors.append(f"{index_rel}: missing index or symlink (run just index)")
    elif index.read_text() != vault.task_index(folder):
        error(index_rel, "index is stale: run just index")
    facts_file = folder / FACTS
    facts_rel = facts_file.relative_to(root).as_posix()
    if not facts_file.is_file() or not safe(root, facts_file):
        errors.append(f"{facts_rel}: missing tasks facts or symlink (run just index)")
    elif not facts_current(facts_file, document(root, items)):
        error(facts_rel, "tasks facts are stale: run just index")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root (default: cwd)")
    parser.add_argument("--findings", action="store_true", help="print only the errors, one per line")
    args = parser.parse_args()
    try:
        settings = kit_settings.load(args.root)
    except ValueError as error:
        print(f"check-tasks: {error}", file=sys.stderr)
        return 2
    if settings.get("tasks") is False:
        if not args.findings:
            print(f"Task validation: skipped (tasks: false in {kit_settings.SETTINGS_FILE}).")
        return 0
    errors = validate(args.root)
    # --findings: sorted, since the walk's order is the file system's
    for message in sorted(errors) if args.findings else errors:
        print(" ".join(message.splitlines()))
    if not args.findings:
        print(f"Task validation: {len(errors)} errors.")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
