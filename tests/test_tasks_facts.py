"""tasks.facts.json against the tasks/1 contract: its schema, its fixtures, and a generated document.

jsonschema is not a test dependency, so this has a small validator for exactly the keywords the schema uses.
"""
import copy
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_tasks", ROOT / "tools/check-tasks.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

CONTRACT = ROOT / "contracts"
SCHEMA = json.loads((CONTRACT / "tasks-1.schema.json").read_text())
FIXTURES = sorted((CONTRACT / "fixtures/tasks-1").glob("*.json"))
KEYWORDS = {"$schema", "$id", "title", "$defs", "$ref", "type", "const", "enum", "required", "properties", "items",
            "pattern", "minLength"}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def problems(value, schema, at="$"):
    """Where value breaks schema, as messages; [] when it validates."""
    if "$ref" in schema:
        name = re.fullmatch(r"#/\$defs/(.+)", schema["$ref"]).group(1)
        return problems(value, SCHEMA["$defs"][name], at) + problems(value, {k: v for k, v in schema.items() if k != "$ref"}, at)
    found = []
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(type(value) is TYPES[t] for t in types):
            return [f"{at}: not {schema['type']}"]
    if "const" in schema and value != schema["const"]:
        found.append(f"{at}: not {schema['const']!r}")
    if "enum" in schema and not any(type(value) is type(e) and value == e for e in schema["enum"]):
        found.append(f"{at}: not one of {schema['enum']}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            found.append(f"{at}: does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            found.append(f"{at}: shorter than {schema['minLength']}")
    if isinstance(value, dict):
        found += [f"{at}: missing {key}" for key in schema.get("required", []) if key not in value]
        for key, sub in schema.get("properties", {}).items():
            if key in value:
                found += problems(value[key], sub, f"{at}.{key}")
    if isinstance(value, list) and "items" in schema:
        for n, item in enumerate(value):
            found += problems(item, schema["items"], f"{at}[{n}]")
    return found


def keywords(schema):
    """Every keyword the schema uses, at any depth (properties' and $defs' keys are names, not keywords)."""
    found = set(schema)
    for key, value in schema.items():
        if key in ("properties", "$defs"):
            for sub in value.values():
                found |= keywords(sub)
        elif key == "items":
            found |= keywords(value)
    return found


def record(meta, title):
    body = f"# {title}\n\n## Goal\nA goal.\n\n## Sources\n[Tasks](../index.md)\n"
    return "---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\n" + body


class SchemaTest(unittest.TestCase):
    def test_validator_covers_the_schema(self):
        self.assertLessEqual(keywords(SCHEMA), KEYWORDS)

    def test_fixtures_validate(self):
        self.assertEqual({"active.json", "empty.json", "skipped.json"}, {p.name for p in FIXTURES})
        for path in FIXTURES:
            with self.subTest(fixture=path.name):
                doc = json.loads(path.read_text())
                self.assertEqual([], problems(doc, SCHEMA))
                self.assertEqual(path.read_text(), checker.render(doc), "fixtures are in the rendered form")

    def test_seeded_facts_validate(self):
        seeded = Path(__file__).resolve().parents[1] / "seed/common/notebook/tasks/tasks.facts.json"
        self.assertEqual([], problems(json.loads(seeded.read_text()), SCHEMA))

    def test_validator_rejects_mutations(self):
        good = json.loads((CONTRACT / "fixtures/tasks-1/active.json").read_text())
        mutations = {
            "missing task field": lambda d: d["tasks"][0].pop("surface_on"),
            "missing document field": lambda d: d.pop("skipped"),
            "wrong contract": lambda d: d.update(contract="tasks/2"),
            "wrong status": lambda d: d["tasks"][0].update(status="draft"),
            "wrong priority": lambda d: d["tasks"][1].update(priority="urgent"),
            "bad date": lambda d: d["tasks"][0].update(due="2026-1-5"),
            "date not a string": lambda d: d["tasks"][0].update(created=20260102),
            "active not boolean": lambda d: d["tasks"][0].update(active=0),
            "non-string blocker": lambda d: d["tasks"][1].update(blockers_open=[None]),
            "empty id": lambda d: d["tasks"][0].update(id=""),
            "skipped without reason": lambda d: d.update(skipped=[{"path": "x.md"}]),
        }
        for name, mutate in mutations.items():
            with self.subTest(mutation=name):
                doc = copy.deepcopy(good)
                mutate(doc)
                self.assertTrue(problems(doc, SCHEMA))


class GeneratedTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "notebook/tasks"

    def write(self, rel, meta, title):
        path = self.folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(record(meta, title))
        return path

    def base(self, slug, created, updated, status, project="docs"):
        return {"type": "Task", "description": f"One sentence about {slug}.", "status": status, "created": created,
                "updated": updated, "owner": "The owner", "project": project}

    def test_generated_document_validates(self):
        self.folder.mkdir(parents=True)
        self.assertEqual([], problems(checker.facts(self.root), SCHEMA), "an empty folder")
        statuses = ["ready", "in-progress", "waiting", "later", "completed", "canceled", "draft"]
        for n, status in enumerate(statuses):
            meta = self.base(f"task {n}", "2026-11-04", "2026-11-05", status)
            meta |= {"due": "2026-12-01", "review_on": "2026-11-20", "priority": "low",
                     "blocked_by": ["notebook/tasks/2026-11/t0.md", "notebook/tasks/2026-11/gone.md"]}
            if status == "completed":
                meta["completed"] = "2026-11-05"
            self.write(f"2026-11/t{n}.md", meta, f"Task {n}")
        self.write("2026-11/weird.md", {"status": 7, "owner": None, "due": "soon", "contexts": "x"}, "Weird")
        (self.folder / "2026-11/broken.md").write_text("---\nstatus: ready\nstatus: later\n---\n# Broken\n")
        doc = checker.facts(self.root)
        self.assertEqual([], problems(doc, SCHEMA))
        self.assertEqual(8, len(doc["tasks"]))
        self.assertEqual(["notebook/tasks/2026-11/broken.md"], [s["path"] for s in doc["skipped"]])

    def test_reproduces_active_fixture(self):
        fixture = json.loads((CONTRACT / "fixtures/tasks-1/active.json").read_text())
        tasks = "notebook/tasks/2026-01/"
        self.write("2026-01/pick-host/README.md", self.base("pick a host", "2026-01-02", "2026-01-10", "completed")
                   | {"review_on": "2026-01-08", "completed": "2026-01-10"}, "Pick a host")
        self.write("2026-01/publish-guide.md", self.base("publish the setup guide", "2026-01-06", "2026-01-06", "waiting")
                   | {"blocked_by": [tasks + "write-guide.md"]}, "Publish the setup guide")
        self.write("2026-01/tidy-links.md", self.base("tidy old links", "2026-01-08", "2026-01-08", "ready")
                   | {"blocked_by": [tasks + "pick-host/README.md"]}, "Tidy old links")
        self.write("2026-01/try-search.md", self.base("try full-text search", "2026-01-07", "2026-01-07", "later", "tools")
                   | {"due": "2026-03-01"}, "Try full-text search")
        self.write("2026-01/write-guide.md", self.base("write the setup guide", "2026-01-05", "2026-01-20", "in-progress")
                   | {"contexts": ["writing"], "priority": "high", "due": "2026-02-15", "review_on": "2026-02-01"},
                   "Write the setup guide")
        doc = checker.facts(self.root)
        for key in ["contract", "tasks_path", "tasks", "skipped"]:
            self.assertEqual(fixture[key], doc[key], key)


if __name__ == "__main__":
    unittest.main()
