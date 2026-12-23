"""Regression tests for the read-only task checker; fixtures contain no real work data."""
from datetime import date
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

spec = importlib.util.spec_from_file_location("check_tasks", Path(__file__).resolve().parents[1] / "tools/check-tasks.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class TasksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = self.root / "notebook/tasks"
        (self.folder / "2026-11").mkdir(parents=True)
        self.meta = {
            "type": "Task", "description": "An example task.",
            "status": "waiting", "created": date(2026, 11, 4), "updated": "2026-11-04",
            "owner": "assistant", "project": "workspace", "contexts": ["notebook"],
        }
        self.body = """# Example task

## Goal
Preserve a useful outcome.

## Next action
Wait for the handoff.

## Waiting on
A specified writer's completion evidence.

## Resurface when
The handoff arrives during an interaction.

## Done when
The outcome is verified within authorization.

## Sources
[Task index](../index.md)
"""
        self.write()
        self.index()

    def write(self, name="example.md", meta=None, body=None):
        path = self.folder / "2026-11" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith("/README.md") and body is None:
            body = self.body.replace("../index.md", "../../index.md")
        path.write_text("---\n" + yaml.safe_dump(self.meta if meta is None else meta) + "---\n\n" + (self.body if body is None else body))
        return path

    def index(self):
        """Regenerate the index and the tasks facts, as just index does."""
        folder = self.root / checker.tasks_path(self.root)
        if folder.is_dir():
            (folder / "index.md").write_text(checker.vault.task_index(folder))
            (folder / checker.FACTS).write_text(checker.render(checker.facts(self.root)))

    def errors(self, regenerate=True):
        if regenerate:
            self.index()
        return checker.validate(self.root)

    def assert_error(self, text):
        self.assertTrue(any(text in error for error in self.errors()), self.errors())

    def test_valid_waiting_record(self):
        self.assertEqual([], self.errors())

    def test_nested_layout_is_required(self):
        self.assertEqual([], self.errors())
        self.folder.rename(self.root / "tasks")
        self.assertEqual(["notebook/tasks: missing directory or symlink"], self.errors())

    def test_notebook_symlink_is_rejected(self):
        outside = self.root / "outside-notebook"
        (self.root / "notebook").rename(outside)
        (self.root / "notebook").symlink_to(outside, target_is_directory=True)
        self.assertEqual(["notebook/tasks: missing directory or symlink"], self.errors())

    def test_required_fields(self):
        for field in checker.REQUIRED:
            with self.subTest(field=field):
                meta = dict(self.meta)
                del meta[field]
                self.write(meta=meta)
                self.assert_error("missing required field " + field)

    def test_invalid_status_types_do_not_crash(self):
        for status in ["draft", ["waiting"], {"state": "waiting"}, None]:
            with self.subTest(status=status):
                self.write(meta={**self.meta, "status": status})
                self.assert_error("invalid status")

    def test_creation_month_and_date_format(self):
        self.write(meta={**self.meta, "created": "2026-10-31"})
        self.assert_error("creation month")
        for value in ["2026-11-99", "2026-1-4", 20261104, "2026-11-04T12:00:00"]:
            with self.subTest(value=value):
                self.write(meta={**self.meta, "created": value})
                self.assert_error("YYYY-MM-DD")

    def test_updated_must_not_precede_created(self):
        self.write(meta={**self.meta, "updated": "2026-11-03"})
        self.assert_error("updated precedes")

    def test_optional_metadata_types(self):
        for field, value in [("contexts", "notebook"), ("blocked_by", [False]), ("priority", "urgent"), ("due", "tomorrow"), ("review_on", False)]:
            with self.subTest(field=field):
                self.write(meta={**self.meta, field: value})
                self.assertTrue(self.errors())

    def test_completed_record_requires_date_and_outcome(self):
        self.write(meta={**self.meta, "status": "completed"})
        self.assert_error("completion date")
        self.assert_error("section Outcome")
        self.write(meta={**self.meta, "status": "completed", "completed": "2026-11-04"}, body=self.body + "\n## Outcome\nVerified. See the sources.\n")
        self.assertEqual([], self.errors())
        self.assertIn("## Recently completed", (self.folder / "index.md").read_text())

    def test_completion_chronology(self):
        for value in ["2026-11-03", "2026-11-05"]:
            self.write(meta={**self.meta, "status": "completed", "completed": value}, body=self.body + "\n## Outcome\nVerified.\n")
            self.assertTrue(self.errors())
        self.write(meta={**self.meta, "completed": "2026-11-04"})
        self.assert_error("only valid for completed")

    def test_canceled_is_not_completed(self):
        self.write(meta={**self.meta, "status": "canceled"})
        self.assert_error("section Outcome")
        self.write(meta={**self.meta, "status": "canceled"}, body=self.body + "\n## Outcome\nCanceled because the goal is no longer needed.\n")
        self.assertEqual([], self.errors())

    def test_waiting_reason_and_filled_sections(self):
        self.write(body=self.body.replace("A specified writer's completion evidence.", "<!-- Fill in later. -->"))
        self.assert_error("section Waiting on")
        self.write(body=self.body.replace("The handoff arrives during an interaction.", ""))
        self.assert_error("section Resurface when")

    def test_placeholders_and_links(self):
        self.write(body=self.body + "\n{{title}}\n")
        self.assert_error("unresolved template")
        self.write(body=self.body.replace("../index.md", "missing.md"))
        self.assert_error("missing local navigation")
        self.write(body=self.body.replace("[Task index](../index.md)", "No source yet."))
        self.assert_error("Sources requires")

    def test_dependencies_and_cycles(self):
        for value in ["notebook/tasks/2026-11/missing.md", "notebook/tasks/2026-11/example.md", "tasks/2026-11/other.md", "../outside.md"]:
            self.write(meta={**self.meta, "blocked_by": [value]})
            self.assert_error("another existing task identifier")
        self.write(meta={**self.meta, "blocked_by": ["notebook/tasks/2026-11/other.md"]})
        self.write("other.md", meta={**self.meta, "blocked_by": ["notebook/tasks/2026-11/example.md"]})
        self.assert_error("dependency cycle")
        self.write("other.md")
        self.assertEqual([], self.errors())

    def test_folder_record_and_adjacent_artifact(self):
        (self.folder / "2026-11/example.md").unlink()
        self.write("example/README.md")
        (self.folder / "2026-11/example/design.md").write_text("# Artifact\n")
        self.assertEqual([], self.errors())

    def test_invalid_path_and_symlink(self):
        path = self.folder / "2026-11/example.md"
        path.rename(path.with_name("Opaque_Name.md"))
        self.assert_error("unsupported task path")
        path.with_name("Opaque_Name.md").unlink()
        outside = self.root / "outside.md"
        outside.write_text("Not a task and must not be read as metadata.\n")
        path.symlink_to(outside)
        self.assert_error("symlinks are not allowed")

    def test_duplicate_yaml(self):
        path = self.folder / "2026-11/example.md"
        path.write_text(path.read_text().replace("status: waiting", "status: waiting\nstatus: ready"))
        self.assert_error("duplicate metadata")

    def test_type_and_description(self):
        self.write(meta={**self.meta, "type": "Topic"})
        self.assert_error("type must be Task")
        self.write(meta={**self.meta, "description": " "})
        self.assert_error("description must be a nonempty string")

    def test_index_is_generated_and_must_be_current(self):
        self.assertEqual([], self.errors())
        index = (self.folder / "index.md").read_text()
        self.assertIn("## Waiting\n\n* [Example task](2026-11/example.md) - An example task.", index)
        self.write("other.md", meta={**self.meta, "status": "ready"})
        self.assertTrue(any("index is stale" in e for e in self.errors(regenerate=False)))
        self.assertEqual([], self.errors())
        (self.folder / "index.md").unlink()
        self.assertTrue(any("missing index" in e for e in self.errors(regenerate=False)))

    # tasks.facts.json: the tasks/1 document (contracts/tasks-1.md)

    def task(self, name="example.md"):
        return next(t for t in checker.facts(self.root)["tasks"] if t["path"] == f"notebook/tasks/2026-11/{name}")

    def test_facts_missing_fails(self):
        (self.folder / checker.FACTS).unlink()
        self.assertEqual(["notebook/tasks/tasks.facts.json: missing tasks facts or symlink (run just index)"],
                         self.errors(regenerate=False))
        (self.folder / "index.md").unlink()
        self.assertEqual(2, sum("run just index" in e for e in self.errors(regenerate=False)), "both are reported")

    def test_facts_symlink_fails(self):
        outside = self.root / "outside.json"
        outside.write_text((self.folder / checker.FACTS).read_text())
        (self.folder / checker.FACTS).unlink()
        (self.folder / checker.FACTS).symlink_to(outside)
        self.assertIn("notebook/tasks/tasks.facts.json: missing tasks facts or symlink (run just index)",
                      self.errors(regenerate=False))

    def test_facts_stale_fails(self):
        self.write("other.md", meta={**self.meta, "status": "ready"})
        (self.folder / "index.md").write_text(checker.vault.task_index(self.folder))
        self.assertEqual(["notebook/tasks/tasks.facts.json: tasks facts are stale: run just index"],
                         self.errors(regenerate=False))
        self.assertEqual([], self.errors())
        for text in ["not json", "[]", '{"producer": "x"}']:  # and producers that are not exactly the kit's below
            with self.subTest(text=text):
                (self.folder / checker.FACTS).write_text(text)
                self.assertIn("notebook/tasks/tasks.facts.json: tasks facts are stale: run just index",
                              self.errors(regenerate=False))

    def test_facts_producer_must_be_the_kits(self):
        path = self.folder / checker.FACTS
        doc = json.loads(path.read_text())
        for producer in [{"tool": "other", "version": "1"}, {"tool": "notebook-kit", "version": "1", "extra": 1},
                         {"tool": "notebook-kit"}, {"tool": "notebook-kit", "version": 1}]:
            with self.subTest(producer=producer):
                path.write_text(checker.render({**doc, "producer": producer}))
                self.assertFalse(checker.facts_current(path, checker.facts(self.root)))

    def test_facts_producer_version_alone_is_not_stale(self):
        path = self.folder / checker.FACTS
        doc = json.loads(path.read_text())
        doc["producer"]["version"] = "0.0.1"
        path.write_text(checker.render(doc))
        self.assertEqual([], self.errors(regenerate=False))
        doc["tasks_path"] = "elsewhere"
        path.write_text(checker.render(doc))
        self.assertTrue(self.errors(regenerate=False))

    def test_facts_are_deterministic(self):
        self.write("b.md", meta={**self.meta, "status": "ready", "title": "Café ünïcode"})
        self.write("a.md", meta={**self.meta, "status": "later"})
        first = checker.render(checker.facts(self.root))
        self.assertEqual(first, checker.render(checker.facts(self.root)))
        self.assertTrue(first.endswith("}\n"))
        self.assertIn("Café ünïcode", first)
        doc = json.loads(first)
        self.assertEqual(["contract", "producer", "skipped", "tasks", "tasks_path"], list(doc))
        self.assertEqual(sorted(t["path"] for t in doc["tasks"]), [t["path"] for t in doc["tasks"]])
        self.assertEqual({"tool": "notebook-kit", "version": checker.version()}, doc["producer"])
        self.assertRegex(checker.version(), r"^\d+\.\d+\.\d+$")

    def test_facts_fields(self):
        self.write(meta={**self.meta, "priority": "high", "due": "2026-12-01", "review_on": date(2026, 11, 20)})
        self.assertEqual({
            "id": "notebook/tasks/2026-11/example.md", "path": "notebook/tasks/2026-11/example.md",
            "title": "Example task", "description": "An example task.", "status": "waiting", "owner": "assistant",
            "project": "workspace", "priority": "high", "contexts": ["notebook"], "created": "2026-11-04",
            "updated": "2026-11-04", "due": "2026-12-01", "review_on": "2026-11-20", "completed": None,
            "blocked_by": [], "active": True, "surface_on": "2026-11-20", "blockers_open": [],
        }, self.task())

    def test_facts_title_fallbacks(self):
        self.write(meta={**self.meta, "title": "From frontmatter"})
        self.assertEqual("From frontmatter", self.task()["title"])
        self.write(body="No heading here.\n")
        self.assertEqual("example", self.task()["title"])
        for title in ["   ", ["a", "b"], 3]:
            with self.subTest(title=title):
                self.write(meta={**self.meta, "title": title})
                self.assertEqual("Example task", self.task()["title"], "a blank or non-string title is no title")
        self.write(body="```\n# fenced\n```\n<!--\n# commented\n-->\n# Real `code` heading\n")
        self.assertEqual("Real `code` heading", self.task()["title"])

    def test_facts_active_per_status(self):
        for status, active in [("ready", True), ("in-progress", True), ("waiting", True), ("later", True),
                               ("completed", False), ("canceled", False), ("draft", False)]:
            with self.subTest(status=status):
                self.write(meta={**self.meta, "status": status})
                self.assertEqual(active, self.task()["active"])
                self.assertEqual(None if status == "draft" else status, self.task()["status"])

    def test_facts_surface_on(self):
        for extra, status, expected in [
            ({"due": "2026-12-01", "review_on": "2026-11-20"}, "ready", "2026-11-20"),
            ({"due": "2026-11-10", "review_on": "2026-11-20"}, "ready", "2026-11-10"),
            ({"due": "2026-12-01"}, "later", "2026-12-01"),
            ({"review_on": "2026-11-20"}, "waiting", "2026-11-20"),
            ({}, "ready", None),
            ({"due": "not a date"}, "ready", None),
            ({"due": "2026-12-01", "review_on": "2026-11-20"}, "canceled", None),
            ({"due": "2026-12-01", "review_on": "2026-11-20", "completed": "2026-11-04"}, "completed", None),
        ]:
            with self.subTest(extra=extra, status=status):
                self.write(meta={**self.meta, "status": status, **extra})
                self.assertEqual(expected, self.task()["surface_on"])

    def test_facts_blockers_open(self):
        base = "notebook/tasks/2026-11/"
        self.write("done.md", meta={**self.meta, "status": "completed", "completed": "2026-11-04"})
        self.write("dropped.md", meta={**self.meta, "status": "canceled"})
        self.write("open.md", meta={**self.meta, "status": "ready"})
        blockers = [base + "open.md", base + "done.md", base + "missing.md", base + "dropped.md"]
        self.write(meta={**self.meta, "blocked_by": blockers})
        self.assertEqual(blockers, self.task()["blocked_by"])
        self.assertEqual([base + "open.md", base + "missing.md"], self.task()["blockers_open"])
        self.write(meta={**self.meta, "status": "canceled", "blocked_by": blockers})
        self.assertEqual(blockers, self.task()["blocked_by"])
        self.assertEqual([], self.task()["blockers_open"], "an inactive task has no open blockers")

    def test_facts_invalid_values_become_null(self):
        self.write(meta={**self.meta, "description": " ", "owner": 3, "project": ["x"], "priority": "urgent",
                         "status": ["waiting"], "contexts": "notebook", "blocked_by": [False], "created": "2026-11-99",
                         "updated": 20261104, "due": "tomorrow", "review_on": False, "completed": "2026-11-04T12:00:00"})
        task = self.task()
        for key in ["description", "owner", "project", "priority", "status", "created", "updated", "due",
                    "review_on", "completed", "surface_on"]:
            self.assertIsNone(task[key], key)
        self.assertEqual((["notebook"], [], [], False), (task["contexts"], task["blocked_by"], task["blockers_open"], task["active"]),
                         "a lone string is a one-item list")
        meta = {k: v for k, v in self.meta.items() if k not in ("description", "owner", "contexts", "updated")}
        self.write(meta=meta)
        task = self.task()
        self.assertEqual((None, None, [], None), (task["description"], task["owner"], task["contexts"], task["updated"]))

    def test_facts_keep_the_valid_blockers(self):
        base = "notebook/tasks/2026-11/"
        self.write("open.md", meta={**self.meta, "status": "ready"})
        self.write(meta={**self.meta, "blocked_by": [base + "open.md", "", False]})
        task = self.task()
        self.assertEqual(([base + "open.md"], [base + "open.md"]), (task["blocked_by"], task["blockers_open"]))
        self.assert_error("blocked_by must be a list of nonempty strings")
        self.write(meta={**self.meta, "blocked_by": base + "open.md"})
        task = self.task()
        self.assertEqual(([base + "open.md"], [base + "open.md"]), (task["blocked_by"], task["blockers_open"]))
        self.assert_error("blocked_by must be a list of nonempty strings")

    def test_facts_skipped_or_invalid_status_blockers_stay_open(self):
        base = "notebook/tasks/2026-11/"
        self.write("broken.md").write_text("# No frontmatter\n")
        self.write("odd.md", meta={**self.meta, "status": "draft"})
        self.write(meta={**self.meta, "blocked_by": [base + "broken.md", base + "odd.md"]})
        self.assertEqual([base + "broken.md", base + "odd.md"], self.task()["blockers_open"])

    def test_facts_skip_unreadable_records(self):
        path = self.write("broken.md")
        path.write_text(path.read_text().replace("status: waiting", "status: waiting\nstatus: ready"))
        self.write("bare.md").write_text("# No frontmatter\n")
        (self.folder / "stray.md").write_text("# Not a record path\n")  # unsupported path: an error, not skipped
        outside = self.root / "outside.md"
        outside.write_text(self.write().read_text())
        (self.folder / "2026-11/linked.md").symlink_to(outside)  # a task symlink: an error, not skipped
        doc = checker.facts(self.root)
        reason = "missing/invalid frontmatter or duplicate metadata keys"
        self.assertEqual([{"path": "notebook/tasks/2026-11/bare.md", "reason": reason},
                          {"path": "notebook/tasks/2026-11/broken.md", "reason": reason}], doc["skipped"])
        self.assertEqual(["notebook/tasks/2026-11/example.md"], [t["path"] for t in doc["tasks"]])

    def test_facts_sorts_whatever_the_walk_order(self):
        self.write("a.md")
        self.write("z.md")
        for name in ("b-broken.md", "y-broken.md"):
            self.write(name).write_text("# No frontmatter\n")
        root = self.root.resolve()
        doc = checker.document(root, sorted(checker.scan(root), key=lambda item: item[1], reverse=True))
        self.assertEqual(sorted(t["path"] for t in doc["tasks"]), [t["path"] for t in doc["tasks"]])
        self.assertEqual(sorted(s["path"] for s in doc["skipped"]), [s["path"] for s in doc["skipped"]])
        self.assertEqual(2, len(doc["skipped"]))

    def test_facts_folder_record_id(self):
        (self.folder / "2026-11/example.md").unlink()
        self.write("example/README.md")
        (self.folder / "2026-11/example/design.md").write_text("# Artifact\n")
        self.assertEqual([], self.errors())
        self.assertEqual(["notebook/tasks/2026-11/example/README.md"], [t["id"] for t in checker.facts(self.root)["tasks"]])

    def test_facts_unquoted_impossible_date_is_null_not_skipped(self):
        path = self.write()
        path.write_text(path.read_text().replace("updated: '2026-11-04'", "updated: '2026-11-04'\ndue: 2026-02-30"))
        self.assertIn("due: 2026-02-30\n", path.read_text())
        doc = checker.facts(self.root)
        self.assertEqual([], doc["skipped"])
        self.assertIsNone(doc["tasks"][0]["due"])
        self.assert_error("due must be a YYYY-MM-DD date")
        self.assertIn("2026-11/example.md", (self.folder / "index.md").read_text(), "the index reads it the same way")

    def test_impossible_date_in_a_text_field_is_text(self):
        path = self.write()
        path.write_text(path.read_text().replace("description: An example task.", "description: 2026-02-30"))
        self.assertIn("description: 2026-02-30\n", path.read_text())
        self.assertEqual("2026-02-30", self.task()["description"])
        self.assertEqual([], self.errors())

    def test_facts_tasks_path_is_normalised(self):
        (self.root / "knowledge-base.yaml").write_text("rules:\n  checks:\n    tasks:\n      path: ./notebook/tasks/\n")
        doc = checker.facts(self.root)
        self.assertEqual("notebook/tasks", doc["tasks_path"])
        self.assertTrue(doc["tasks"][0]["id"].startswith("notebook/tasks/"))

    def test_facts_custom_path(self):
        (self.root / "knowledge-base.yaml").write_text("rules:\n  checks:\n    tasks:\n      path: /work/todo/\n")
        self.assertIsNone(checker.facts(self.root))
        (self.root / "work").mkdir()
        self.folder.rename(self.root / "work/todo")
        self.assertEqual([], self.errors())
        doc = checker.facts(self.root)
        self.assertEqual("work/todo", doc["tasks_path"])
        self.assertEqual(["work/todo/2026-11/example.md"], [t["path"] for t in doc["tasks"]])
        self.assertTrue((self.root / "work/todo" / checker.FACTS).is_file())

    def test_facts_skipped_with_tasks_false(self):
        (self.root / "notebook-kit.yaml").write_text("tasks: false\n")
        (self.folder / checker.FACTS).unlink()
        proc = self.run_check()
        self.assertEqual(0, proc.returncode, proc.stdout)

    def test_index_lists_ten_most_recently_completed(self):
        (self.folder / "2026-11/example.md").unlink()
        for n in range(11):
            day = f"2026-11-{n + 10:02d}"
            self.write(f"closed-{n}.md", meta={**self.meta, "status": "completed", "completed": day, "updated": day},
                       body=self.body + "\n## Outcome\nVerified.\n")
        self.assertEqual([], self.errors())
        index = (self.folder / "index.md").read_text()
        self.assertEqual(10, index.count("* ["))
        self.assertNotIn("closed-0.md", index)
        self.assertLess(index.index("closed-10.md"), index.index("closed-9.md"))

    def test_month_index_is_not_a_task(self):
        (self.folder / "2026-11/index.md").write_text("# 2026-11\n")
        self.assertEqual([], self.errors())

    def test_custom_path_is_read_from_knowledge_base_yaml(self):
        (self.root / "knowledge-base.yaml").write_text("rules:\n  checks:\n    tasks:\n      path: work/todo\n")
        self.assertEqual(["work/todo: missing directory or symlink"], self.errors())
        self.folder.rename(self.root / "todo-moved")
        (self.root / "work").mkdir()
        (self.root / "todo-moved").rename(self.root / "work/todo")
        self.assertEqual([], self.errors())

    def test_default_path_without_configuration(self):
        self.assertEqual("notebook/tasks", checker.tasks_path(self.root))

    # --findings: only the errors, one per line, sorted; nothing else

    def run_check(self, *args):
        return subprocess.run([sys.executable, spec.origin, "--root", str(self.root), *args], capture_output=True,
                              text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def test_findings_clean(self):
        proc = self.run_check("--findings")
        self.assertEqual((0, ""), (proc.returncode, proc.stdout), proc.stderr)
        self.assertIn("Task validation: 0 errors.", self.run_check().stdout, "the default output keeps its summary")

    def test_findings_are_the_error_lines(self):
        self.write("b.md", {**self.meta, "status": "nope"})
        self.write("a.md", {k: v for k, v in self.meta.items() if k != "owner"})
        self.index()
        proc = self.run_check("--findings")
        self.assertEqual(1, proc.returncode)
        lines = proc.stdout.splitlines()
        self.assertEqual(sorted(lines), lines)
        self.assertIn("notebook/tasks/2026-11/a.md: missing required field owner", lines)
        self.assertIn("notebook/tasks/2026-11/b.md: invalid status", lines)
        self.assertFalse(any("Task validation" in line or str(self.root) in line for line in lines), lines)
        self.assertEqual(proc.stdout, self.run_check("--findings").stdout, "the same files, the same lines")
        self.assertEqual(sorted(lines), sorted(self.run_check().stdout.splitlines()[:-1]))

    def test_findings_skipped_prints_nothing(self):
        (self.root / "notebook-kit.yaml").write_text("tasks: false\n")
        proc = self.run_check("--findings")
        self.assertEqual((0, ""), (proc.returncode, proc.stdout), proc.stderr)


if __name__ == "__main__":
    unittest.main()
