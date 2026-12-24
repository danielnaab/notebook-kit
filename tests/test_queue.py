"""The task queue (tools/task-queue.py, `just queue`): arrived tasks, the ranked next candidates, the undated sweep."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/task-queue.py"
spec = importlib.util.spec_from_file_location("check_tasks", ROOT / "tools/check-tasks.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
TODAY = "2026-03-10"


class QueueTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "notebook/tasks").mkdir(parents=True)

    def task(self, slug, status="ready", updated="2026-03-01", **meta):
        meta = {"type": "Task", "description": f"One sentence about {slug}.", "status": status, "created": "2026-03-01",
                "updated": updated, "owner": "The owner", "project": "docs", **meta}
        path = self.root / f"notebook/tasks/2026-03/{slug}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + f"---\n\n# {slug.replace('-', ' ')}\n")
        return f"notebook/tasks/2026-03/{slug}.md"

    def index(self):
        (self.root / "notebook/tasks/tasks.facts.json").write_text(checker.render(checker.facts(self.root)))

    def queue(self, *args, date=TODAY):
        return subprocess.run([sys.executable, str(TOOL), "--root", str(self.root), *(["--date", date] if date else []),
                               *args], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def paths(self, *args, **kw):
        proc = self.queue("--json", *args, **kw)
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        return [t["path"] for t in json.loads(proc.stdout)["tasks"]]

    def test_arrived_includes_today_and_excludes_tomorrow(self):
        today = self.task("today", review_on=TODAY)
        due = self.task("due-earlier", review_on="2026-04-01", due="2026-03-09")
        self.task("tomorrow", review_on="2026-03-11")
        self.task("undated")
        self.index()
        self.assertEqual([due, today], self.paths())
        proc = self.queue()
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn(f"Arrived on {TODAY}", proc.stdout)
        self.assertIn(f"2026-03-09  ready        due earlier  {due}", proc.stdout)
        self.assertNotIn("tomorrow", proc.stdout)
        self.assertEqual([], self.paths(date="2026-03-08"))

    def test_closed_tasks_never_arrive_or_rank(self):
        for status in ("completed", "canceled"):
            self.task(status, status=status, review_on="2026-03-01", due="2026-03-01", completed="2026-03-02")
        self.index()
        self.assertEqual([], self.paths())
        self.assertEqual([], self.paths("--next"))
        self.assertEqual([], self.paths("--sweep"))

    def test_next_ranks_arrived_then_in_progress_then_ready_by_priority_due_and_age(self):
        blocker = self.task("blocker", status="waiting", review_on="2026-05-01")
        order = [
            self.task("due-arrived", status="waiting", due="2026-03-02"),
            self.task("review-early", status="later", review_on="2026-03-01"),
            self.task("review-late", review_on="2026-03-05", priority="low"),
            self.task("doing", status="in-progress", review_on="2026-04-01"),
            self.task("ready-high", priority="high", updated="2026-03-09"),
            self.task("ready-due", due="2026-06-01", updated="2026-03-09"),
            self.task("ready-old", updated="2026-02-01"),
            self.task("ready-normal", priority="normal", updated="2026-03-05"),
            self.task("ready-low", priority="low", updated="2026-01-01"),
            self.task("ready-blocked", priority="high", blocked_by=[blocker]),
        ]
        self.task("waiting-undated", status="waiting")
        self.task("later-undated", status="later")
        self.index()
        self.assertEqual(order, self.paths("--next", "--limit", "20"))
        self.assertEqual(order[:3], self.paths("--next"))
        proc = self.queue("--next")
        self.assertIn(f"1. due 2026-03-02: due arrived  {order[0]}", proc.stdout)
        self.assertIn("3 of 10 candidates", proc.stdout)
        # the blocker finished: the blocked task is ready like the others
        self.task("blocker", status="completed", completed="2026-03-09", updated="2026-03-09")
        self.index()
        self.assertEqual("notebook/tasks/2026-03/ready-blocked.md", self.paths("--next", "--limit", "20")[4])

    def test_sweep_lists_in_progress_and_waiting_with_no_review_on(self):
        old = self.task("waiting-old", status="waiting", updated="2026-01-01")
        doing = self.task("doing", status="in-progress", due="2026-05-01")
        self.task("doing-dated", status="in-progress", review_on="2026-05-01")
        self.task("later-undated", status="later")
        self.task("ready-undated")
        self.index()
        self.assertEqual([old, doing], self.paths("--sweep"))
        self.assertIn("least recently updated first: 2", self.queue("--sweep").stdout)

    def test_named_tasks_post_check(self):
        done = self.task("re-dated", review_on="2026-03-24")
        left = self.task("left", review_on="2026-03-01")
        self.task("other", review_on="2026-03-01")
        self.index()
        self.assertEqual(0, self.queue(done).returncode)
        proc = self.queue(done, left)
        self.assertEqual(1, proc.returncode)
        self.assertIn("of the tasks named", proc.stdout)
        self.assertIn(left, proc.stdout)
        self.assertNotIn("other", proc.stdout)
        self.assertEqual(0, self.queue(str(self.root / done)).returncode, "an absolute path inside the workspace")
        proc = self.queue("notebook/tasks/2026-03/nope.md")
        self.assertEqual(1, proc.returncode)
        self.assertIn("not a task", proc.stderr)
        self.assertEqual(2, self.queue("--next", done).returncode, "paths go with the arrived list only")

    def test_json_shape(self):
        path = self.task("write-guide", status="in-progress", review_on="2026-03-01", priority="high")
        self.index()
        doc = json.loads(self.queue("--json").stdout)
        self.assertEqual({"date": TODAY, "mode": "arrived", "stale": False}, {k: doc[k] for k in ("date", "mode", "stale")})
        self.assertEqual({"id": path, "path": path, "title": "write guide", "status": "in-progress",
                          "surface_on": "2026-03-01", "due": None, "review_on": "2026-03-01", "priority": "high",
                          "updated": "2026-03-01", "blockers_open": []}, doc["tasks"][0])
        nxt = json.loads(self.queue("--json", "--next").stdout)
        self.assertEqual(("next", "review 2026-03-01"), (nxt["mode"], nxt["tasks"][0]["reason"]))

    def test_stale_facts_warn_and_still_show_the_file(self):
        self.task("a", review_on="2026-03-01")
        self.index()
        self.assertNotIn("stale", self.queue().stderr)
        self.task("a", review_on="2026-03-20")
        proc = self.queue()
        self.assertEqual(0, proc.returncode)
        self.assertIn("is stale: run just index", proc.stderr)
        self.assertIn("2026-03-01", proc.stdout, "the file as it is")
        self.assertTrue(json.loads(self.queue("--json").stdout)["stale"])
        post = self.queue("notebook/tasks/2026-03/a.md")
        self.assertEqual(2, post.returncode, "the post-check refuses a stale file")
        self.assertIn("before the post-check", post.stderr)

    def test_missing_empty_and_damaged_facts(self):
        facts = self.root / "notebook/tasks/tasks.facts.json"
        proc = self.queue()
        self.assertEqual(2, proc.returncode)
        self.assertIn("missing: run just index", proc.stderr)
        facts.write_text("")
        self.assertEqual(2, self.queue().returncode)
        facts.write_text('{"contract": "tasks/2", "tasks": []}\n')
        self.assertIn("not a tasks/1 document", self.queue().stderr)
        self.index()  # no task records: an empty document
        for args in ((), ("--next",), ("--sweep",)):
            proc = self.queue(*args)
            self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn(": 0.", self.queue().stdout)
        self.assertIn("no candidates", self.queue("--next").stdout)

    def test_the_seeded_empty_facts_read(self):
        (self.root / "notebook/tasks/tasks.facts.json").write_text(
            (ROOT / "seed/common/notebook/tasks/tasks.facts.json").read_text())
        self.assertEqual(0, self.queue(date=None).returncode)

    def test_tasks_false_skips(self):
        (self.root / "notebook-kit.yaml").write_text("tasks: false\n")
        proc = self.queue()
        self.assertEqual(0, proc.returncode)
        self.assertIn("skipped", proc.stdout)
        self.assertTrue(json.loads(self.queue("--json").stdout)["skipped"])
        (self.root / "notebook-kit.yaml").write_text("tasks: maybe\n")
        self.assertEqual(2, self.queue().returncode)

    def test_a_moved_tasks_folder(self):
        (self.root / "knowledge-base.yaml").write_text("rules:\n  checks:\n    tasks:\n      path: work/tasks\n")
        (self.root / "work/tasks/2026-03").mkdir(parents=True)
        meta = {"type": "Task", "description": "x.", "status": "ready", "created": "2026-03-01", "updated": "2026-03-01",
                "owner": "The owner", "project": "docs", "review_on": "2026-03-01"}
        (self.root / "work/tasks/2026-03/a.md").write_text("---\n" + yaml.safe_dump(meta) + "---\n\n# A\n")
        (self.root / "work/tasks/tasks.facts.json").write_text(checker.render(checker.facts(self.root)))
        self.assertEqual(["work/tasks/2026-03/a.md"], self.paths())


if __name__ == "__main__":
    unittest.main()
