"""Tests for the vault tools: index generation, moving notes, and converting a v0.1 workspace.

Fixtures are synthetic. The bundle and .okfignore come from knowledge-base-kit's checker (KBI_SRC; skipped if unset).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "tools"))

import vault  # noqa: E402

KB_YAML = 'rules:\n  checks:\n    okf:\n      bundle: notebook\n      version: "0.2"\n'
# with the seed's link scope, so check-kb checks the vault's links
KB_YAML_LINKS = KB_YAML + "    links:\n      include: [notebook/**]\n"


@unittest.skipUnless(os.environ.get("KBI_SRC"), "KBI_SRC not set")
class VaultTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "knowledge-base.yaml").write_text(KB_YAML)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def read(self, rel):
        return (self.root / rel).read_text()

    def tool(self, name, *args):
        return subprocess.run([sys.executable, str(KIT / "tools" / name), "--root", str(self.root), *args],
                              capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


class IndexTest(VaultTestCase):
    def test_folder_indexes_from_frontmatter(self):
        self.write("notebook/.okfignore", "templates/\n")
        self.write("notebook/templates/daily.md", "# {{date}}\n")
        self.write("notebook/.obsidian/x.md", "x\n")
        self.write("notebook/wiki/b.md", "---\ntype: Topic\ntitle: Bee [notes]\ndescription: About\n  bees.\n---\n")
        self.write("notebook/wiki/a.md", "---\ntype: Topic\n---\n# Ants\n")
        self.write("notebook/records/daily/2026-11/2026-11-05.md", "---\ntype: Daily Note\n---\n")
        self.write("notebook/records/daily/2026-11/2026-11-06.md", "---\ntype: Daily Note\n---\n")
        self.write("notebook/records/sessions/2026-11/2026-11-06-x/tool.py", "print()\n")
        indexes = vault.expected_indexes(self.root)
        self.assertEqual(
            sorted(indexes),
            ["notebook/index.md", "notebook/records/daily/2026-11/index.md", "notebook/records/daily/index.md",
             "notebook/records/index.md", "notebook/wiki/index.md"],
        )
        self.assertTrue(indexes["notebook/index.md"].startswith('---\nokf_version: "0.2"\n---\n\n# Notebook\n'))
        self.assertIn("* [records](records/) - Dated notes, written once", indexes["notebook/index.md"])
        self.assertNotIn("templates", indexes["notebook/index.md"])
        self.assertEqual(
            "# Wiki\n\n## Notes\n\n* [Ants](a.md)\n* [Bee (notes)](b.md) - About bees.\n",
            indexes["notebook/wiki/index.md"],
        )
        daily = indexes["notebook/records/daily/2026-11/index.md"]
        self.assertLess(daily.index("2026-11-06"), daily.index("2026-11-05"), "dated notes newest first")

    def test_names_with_spaces_are_encoded(self):
        self.write("notebook/wiki/people/Pat Lee.md", "---\ntype: Person\ntitle: Pat Lee\n---\n")
        self.assertIn("* [Pat Lee](Pat%20Lee.md)", vault.expected_indexes(self.root)["notebook/wiki/people/index.md"])

    def test_check_and_write(self):
        self.write("notebook/wiki/a.md", "---\ntype: Topic\n---\n")
        proc = self.tool("index.py", "--check")
        self.assertEqual(1, proc.returncode, proc.stdout)
        self.assertEqual(0, self.tool("index.py").returncode)
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_generated_indexes_pass_the_okf_checks(self):
        kbi = os.environ["KBI_SRC"]
        self.write("notebook/wiki/a.md", "---\ntype: Topic\ndescription: A topic.\n---\n")
        self.write("notebook/tasks/2026-11/t.md", "---\ntype: Task\nstatus: ready\n---\n# T\n")
        self.tool("index.py")
        for module in ("kb_linter", "link_validator"):
            proc = subprocess.run([sys.executable, "-m", module, str(self.root)], capture_output=True, text=True,
                                  env={**os.environ, "PYTHONPATH": kbi})
            self.assertEqual([], json.loads(proc.stdout)["violations"], module)


class TasksFactsTest(VaultTestCase):
    """index.py writes the tasks folder's tasks.facts.json (contracts/tasks-1.md) beside its index."""

    FACTS = "notebook/tasks/tasks.facts.json"

    def setUp(self):
        super().setUp()
        self.write("notebook/tasks/2026-11/b.md", "---\ntype: Task\nstatus: ready\nreview_on: 2026-12-01\n---\n# B\n")
        self.write("notebook/tasks/2026-11/a.md", "---\ntype: Task\nstatus: completed\n---\n# A\n")

    def test_index_writes_the_facts_and_a_second_run_writes_nothing(self):
        proc = self.tool("index.py")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn(f"written: {self.FACTS}", proc.stdout)
        text = self.read(self.FACTS)
        doc = json.loads(text)
        self.assertEqual("tasks/1", doc["contract"])
        self.assertEqual("notebook/tasks", doc["tasks_path"])
        self.assertEqual(["notebook/tasks/2026-11/a.md", "notebook/tasks/2026-11/b.md"],
                         [task["path"] for task in doc["tasks"]])
        self.assertEqual([False, True], [task["active"] for task in doc["tasks"]])
        self.assertEqual("2026-12-01", doc["tasks"][1]["surface_on"])
        self.assertEqual(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n", text, "sorted keys, two-space indent")
        from test_tasks_facts import SCHEMA, problems  # noqa: PLC0415 (the schema's validator, on the bytes written)
        self.assertEqual([], problems(doc, SCHEMA))
        again = self.tool("index.py")
        self.assertIn("Indexes: 0 written.", again.stdout)
        self.assertEqual(text, self.read(self.FACTS))
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_a_symlinked_facts_file_is_replaced_not_written_through(self):
        outside = self.root / "outside.json"
        outside.write_text("{}\n")
        (self.root / self.FACTS).symlink_to(outside)
        self.assertEqual(0, self.tool("index.py").returncode)
        self.assertFalse((self.root / self.FACTS).is_symlink())
        self.assertEqual("{}\n", outside.read_text())
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_check_reports_missing_and_stale_facts(self):
        self.tool("index.py")
        (self.root / self.FACTS).unlink()
        proc = self.tool("index.py", "--check")
        self.assertEqual(1, proc.returncode, proc.stdout)
        self.assertEqual(f"stale or missing: {self.FACTS}\nIndexes: 1 stale or missing.\n", proc.stdout)
        self.assertIn("Run `just index`", proc.stderr)
        self.assertFalse((self.root / self.FACTS).exists(), "--check writes nothing")
        self.tool("index.py")
        self.write("notebook/tasks/2026-11/b.md", "---\ntype: Task\nstatus: waiting\n---\n# B\n")
        proc = self.tool("index.py", "--check")
        self.assertEqual(1, proc.returncode, proc.stdout)
        self.assertIn(f"stale or missing: {self.FACTS}", proc.stdout)

    def test_a_new_producer_alone_is_not_stale(self):
        self.tool("index.py")
        doc = json.loads(self.read(self.FACTS))
        doc["producer"]["version"] = "0.0.1"
        self.write(self.FACTS, json.dumps(doc, indent=2, sort_keys=True) + "\n")
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_no_task_records_no_facts(self):
        self.write("notebook-kit.yaml", "tasks: false\n")
        self.assertEqual(0, self.tool("index.py").returncode)
        self.assertFalse((self.root / self.FACTS).exists())
        self.assertTrue((self.root / "notebook/tasks/index.md").is_file(), "the index is still the folder's")
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_tasks_false_removes_a_seeded_facts_file(self):
        self.tool("index.py")
        self.write("notebook-kit.yaml", "tasks: false\n")
        proc = self.tool("index.py", "--check")
        self.assertEqual((1, f"to remove: {self.FACTS}\nIndexes: 0 stale or missing. 1 to remove.\n"), (proc.returncode, proc.stdout))
        self.assertTrue((self.root / self.FACTS).exists(), "--check removes nothing")
        proc = self.tool("index.py")
        self.assertIn(f"removed: {self.FACTS}", proc.stdout)
        self.assertFalse((self.root / self.FACTS).exists())
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_tasks_false_never_removes_through_a_symlinked_folder(self):
        outside = self.root / "outside"
        (self.root / "notebook/tasks").rename(outside)
        (self.root / "notebook/tasks").symlink_to(outside, target_is_directory=True)
        (outside / "tasks.facts.json").write_text("{}\n")
        self.write("notebook-kit.yaml", "tasks: false\n")
        self.tool("index.py")
        self.assertTrue((outside / "tasks.facts.json").is_file())

    def test_tasks_false_never_removes_outside_the_root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        outside = Path(tmp.name).resolve()
        (outside / "tasks.facts.json").write_text("{}\n")
        self.write("notebook-kit.yaml", "tasks: false\n")
        rel = "../" * len(self.root.resolve().parts[1:]) + outside.as_posix().lstrip("/")  # a tasks path that leaves the root
        (self.root / "knowledge-base.yaml").write_text(KB_YAML + f"    tasks:\n      path: {rel}\n")
        self.tool("index.py")
        self.assertTrue((outside / "tasks.facts.json").is_file())

    def test_a_symlink_to_current_facts_is_still_replaced(self):
        self.tool("index.py")
        outside = self.root / "outside.json"
        (self.root / self.FACTS).rename(outside)
        (self.root / self.FACTS).symlink_to(outside)
        self.assertEqual(1, self.tool("index.py", "--check").returncode)
        self.tool("index.py")
        self.assertFalse((self.root / self.FACTS).is_symlink())
        self.assertEqual(0, self.tool("index.py", "--check").returncode)

    def test_a_tasks_rule_that_is_not_a_mapping_is_the_default_path(self):
        (self.root / "knowledge-base.yaml").write_text(KB_YAML + "    tasks: true\n")
        proc = self.tool("index.py")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn(f"written: {self.FACTS}", proc.stdout)

    def test_an_invalid_producer_is_stale(self):
        self.tool("index.py")
        doc = json.loads(self.read(self.FACTS))
        doc["producer"] = {}
        self.write(self.FACTS, json.dumps(doc, indent=2, sort_keys=True) + "\n")
        self.assertEqual(1, self.tool("index.py", "--check").returncode)

    def test_a_custom_tasks_path(self):
        (self.root / "knowledge-base.yaml").write_text(KB_YAML + "    tasks:\n      path: work/tasks\n")
        self.write("work/tasks/2026-11/t.md", "---\ntype: Task\nstatus: ready\n---\n# T\n")
        proc = self.tool("index.py")
        self.assertIn("written: work/tasks/tasks.facts.json", proc.stdout)
        doc = json.loads(self.read("work/tasks/tasks.facts.json"))
        self.assertEqual("work/tasks", doc["tasks_path"])
        self.assertEqual(["work/tasks/2026-11/t.md"], [task["path"] for task in doc["tasks"]])
        self.assertFalse((self.root / self.FACTS).exists())

    def test_malformed_settings_exit_2(self):
        self.write("notebook-kit.yaml", "tasks: maybe\n")
        for args in ((), ("--check",)):
            proc = self.tool("index.py", *args)
            self.assertEqual(2, proc.returncode, proc.stdout)
            self.assertTrue(proc.stderr.startswith("nb-index: notebook-kit.yaml: "), proc.stderr)
        self.assertFalse((self.root / "notebook/tasks/index.md").exists(), "nothing is written")


class MoveTest(VaultTestCase):
    def setUp(self):
        super().setUp()
        self.write("notebook/wiki/people/Pat Lee.md", "---\ntype: Person\n---\nSee [the plan](../plan.md#next-steps).\n")
        self.write("notebook/wiki/plan.md", "## Next steps\n[Pat](people/Pat%20Lee.md) and [Pat](<people/Pat Lee.md> \"t\")\n"
                   "and [rooted](/wiki/people/Pat%20Lee.md) and `wiki/people/Pat Lee.md` and\n"
                   "```\n[code](people/Pat%20Lee.md)\n```\n")
        self.write("README.md", "[Pat](notebook/wiki/people/Pat%20Lee.md) [web](https://x.test/people/Pat%20Lee.md)\n")

    def test_move_a_note(self):
        proc = self.tool("move.py", "notebook/wiki/people/Pat Lee.md", "notebook/wiki/people/pat-lee.md")
        self.assertEqual(0, proc.returncode, proc.stderr)
        plan = self.read("notebook/wiki/plan.md")
        self.assertIn("[Pat](people/pat-lee.md) and [Pat](<people/pat-lee.md> \"t\")", plan)
        self.assertIn("[rooted](/wiki/people/pat-lee.md)", plan)
        self.assertIn("[code](people/Pat%20Lee.md)", plan, "links in code are not touched")
        self.assertIn("[Pat](notebook/wiki/people/pat-lee.md) [web](https://x.test/people/Pat%20Lee.md)",
                      self.read("README.md"))
        self.assertIn("mentions", proc.stdout)

    def test_move_a_folder_rewrites_links_out_of_it(self):
        self.tool("move.py", "notebook/wiki/people", "notebook/people")
        self.assertIn("[the plan](../wiki/plan.md#next-steps)", self.read("notebook/people/Pat Lee.md"))
        self.assertIn("[Pat](../people/Pat%20Lee.md)", self.read("notebook/wiki/plan.md"))

    def test_dry_run_and_refusals(self):
        proc = self.tool("move.py", "--dry-run", "notebook/wiki/plan.md", "notebook/plan.md")
        self.assertIn("Would move", proc.stdout)
        self.assertTrue((self.root / "notebook/wiki/plan.md").exists())
        self.assertNotEqual(0, self.tool("move.py", "notebook/missing.md", "notebook/x.md").returncode)
        self.assertNotEqual(0, self.tool("move.py", "notebook/wiki", "notebook/wiki/sub").returncode)
        self.assertNotEqual(0, self.tool("move.py", "README.md", "notebook/wiki/plan.md").returncode)


class ConvertTest(VaultTestCase):
    """A v0.1 workspace: notebook/{daily,sessions,tasks,wiki,raw} with READMEs, .obsidian/ at the root."""

    def setUp(self):
        super().setUp()
        seed_readme = KIT / "tests/fixtures/v0.1-daily-README.md"
        self.write("notebook/daily/README.md", seed_readme.read_text())
        self.write("notebook/daily/2026-11/2026-11-06.md", "Daily note.\n\n- [Session](../../sessions/2026-11/2026-11-06-x/README.md)\n")
        self.write("notebook/sessions/README.md", "# Agent sessions\n\nLocal list.\n")
        self.write("notebook/sessions/2026-11/2026-11-06-x/README.md",
                   "# X\n\n[Tool](tool.py) [Task](../../../tasks/2026-11/t.md)\n")
        self.write("notebook/sessions/2026-11/2026-11-06-x/tool.py", "print()\n")
        self.write("notebook/tasks/README.md", "---\nstatus: living\n---\n\n# Tasks\n\n## Ready\n\n- [T](2026-11/t.md)\n")
        self.write("notebook/tasks/2026-11/t.md", "---\nstatus: ready\n---\n\n# T\n")
        self.write("notebook/wiki/topic.md", "---\nstatus: draft\n---\n\n# Topic\n")
        self.write("notebook/templates/daily.md", (KIT / "tests/fixtures/v0.1-daily-template.md").read_text())
        self.write(".obsidian/daily-notes.json", json.dumps({"folder": "notebook/daily", "template": "notebook/templates/daily"}))
        self.write(".obsidian/templates.json", json.dumps({"folder": "notebook/templates"}))
        self.write(".gitignore", ".obsidian/workspace*.json\n!.obsidian/plugins/calendar/\n.trash/\n")
        self.write("AGENTS.md", "[Tasks](notebook/tasks/README.md)\n")

    def test_convert(self):
        proc = self.tool("convert.py")
        self.assertEqual(0, proc.returncode, proc.stderr)
        session = "notebook/records/sessions/2026-11/2026-11-06-x.md"
        self.assertIn("[Tool](2026-11-06-x/tool.py) [Task](../../../tasks/2026-11/t.md)", self.read(session))
        self.assertTrue(self.read(session).startswith("---\ntype: Session\n---\n"))
        self.assertTrue((self.root / "notebook/records/sessions/2026-11/2026-11-06-x/tool.py").is_file())
        self.assertIn("(../../sessions/2026-11/2026-11-06-x.md)", self.read("notebook/records/daily/2026-11/2026-11-06.md"))
        self.assertEqual("[Tasks](notebook/tasks/index.md)\n", self.read("AGENTS.md"))
        self.assertTrue(self.read("notebook/tasks/2026-11/t.md").startswith("---\ntype: Task\nstatus: ready\n"))
        self.assertIn("type: Topic", self.read("notebook/wiki/topic.md"))
        self.assertEqual(self.read("notebook/templates/daily.md"), (KIT / "templates/daily.md").read_text())
        self.assertEqual("templates/", self.read("notebook/.okfignore").strip().splitlines()[-1])
        daily = json.loads(self.read("notebook/.obsidian/daily-notes.json"))
        self.assertEqual({"folder": "records/daily", "template": "templates/daily"}, daily)
        self.assertEqual({"folder": "templates"}, json.loads(self.read("notebook/.obsidian/templates.json")))
        self.assertEqual("notebook/.obsidian/workspace*.json\n!notebook/.obsidian/plugins/calendar/\n.trash/\n",
                         self.read(".gitignore"))
        self.assertFalse(any(self.root.glob("notebook/**/README.md")), "seeded READMEs become indexes")
        self.assertIn("by hand: notebook/records/sessions/README.md had local prose", proc.stdout)
        self.assertNotIn("by hand: notebook/records/daily/README.md", proc.stdout, "unchanged seed READMEs go silently")
        self.assertIn("add a one-line `description`", proc.stdout)
        self.assertEqual(0, self.tool("index.py", "--check").returncode)
        self.assertIn("done: wrote notebook/tasks/tasks.facts.json", proc.stdout)
        again = self.tool("convert.py")
        self.assertIn("Converted: 0 steps done", again.stdout)

    def test_convert_honours_tasks_false_and_refuses_malformed_settings(self):
        self.write("notebook-kit.yaml", "tasks: maybe\n")
        proc = self.tool("convert.py")
        self.assertNotEqual(0, proc.returncode)
        self.assertIn("convert: notebook-kit.yaml: ", proc.stderr)
        self.assertTrue((self.root / "notebook/daily/README.md").is_file(), "nothing moved")
        self.write("notebook-kit.yaml", "tasks: false\n")
        self.assertEqual(0, self.tool("convert.py").returncode)
        self.assertFalse((self.root / "notebook/tasks/tasks.facts.json").exists())
        self.assertEqual(0, self.tool("index.py", "--check").returncode)


if __name__ == "__main__":
    unittest.main()


class ReviewRegressionTest(VaultTestCase):
    """Cases from the 2026-11-06 review of the vault tools."""

    def test_link_forms_the_scanner_must_find(self):
        text = ("A [long link\ntext](b.md), [in [x]](b.md), [![img](i.png)](b.md), [p](p(1).md)\n"
                "[ref]: b.md\n  [r2]: <b.md> \"T\"\n`[code](b.md)`\n    \n")
        self.assertEqual(["b.md", "b.md", "i.png", "b.md", "p(1).md", "b.md", "<b.md>"],
                         [link.destination for link in vault.links(text)])

    def test_move_rewrites_every_link_form(self):
        self.write("notebook/wiki/b.md", "# B\n")
        self.write("notebook/wiki/p(1).md", "# P\n")
        self.write("notebook/wiki/a.md", "[long\ntext](b.md) [![i](i.png)](b.md) [p](p(1).md)\n[ref]: b.md\n")
        self.tool("move.py", "notebook/wiki/b.md", "notebook/wiki/sub/b.md")
        self.tool("move.py", "notebook/wiki/p(1).md", "notebook/wiki/sub/p(1).md")
        self.assertEqual("[long\ntext](sub/b.md) [![i](i.png)](sub/b.md) [p](sub/p%281%29.md)\n[ref]: sub/b.md\n",
                         self.read("notebook/wiki/a.md"))

    def test_rooted_links_outside_the_bundle_are_left_alone(self):
        self.write("notebook/wiki/b.md", "# B\n")
        self.write("README.md", "[b](/wiki/b.md)\n")
        self.tool("move.py", "notebook/wiki/b.md", "notebook/wiki/c.md")
        self.assertEqual("[b](/wiki/b.md)\n", self.read("README.md"))

    def test_index_entries_encode_parentheses(self):
        self.write("notebook/wiki/Untitled (1).md", "---\ntype: Topic\ntitle: x\\\n---\n")
        self.assertIn("* [x](Untitled%20%281%29.md)", vault.expected_indexes(self.root)["notebook/wiki/index.md"])

    def test_tasks_outside_the_bundle_get_an_index(self):
        (self.root / "knowledge-base.yaml").write_text(KB_YAML + "    tasks:\n      path: work/tasks\n")
        self.write("notebook/wiki/a.md", "---\ntype: Topic\n---\n")
        self.write("work/tasks/2026-11/t.md", "---\nstatus: ready\n---\n# T\n")
        self.assertIn("work/tasks/index.md", vault.expected_indexes(self.root))

    def test_convert_keeps_folder_notes_and_hand_written_indexes(self):
        self.write("notebook/wiki/README.md", (KIT / "tests/fixtures/v0.1-wiki-README.md").read_text())
        self.write("notebook/wiki/kafka/README.md", "---\nstatus: stable\n---\n# Kafka\n\nProse.\n")
        self.write("notebook/wiki/index.md", "# Hand-written map\n\n[Kafka](kafka/README.md)\n")
        self.write(".gitignore", "/.obsidian/workspace.json\n")
        proc = self.tool("convert.py")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn("Prose.", self.read("notebook/wiki/kafka/README.md"))
        self.assertIn("# Hand-written map", self.read("notebook/wiki/map.md"))
        self.assertIn("now map.md", proc.stdout)
        self.assertIn("a note named README.md", proc.stdout)
        self.assertNotIn("wiki/README.md had local prose", proc.stdout)
        self.assertIn("* [Hand-written map](map.md)", self.read("notebook/wiki/index.md"))
        self.assertEqual("/notebook/.obsidian/workspace.json\n", self.read(".gitignore"))


class NamesTest(VaultTestCase):
    """names.py: notes named by their titles, the repeated title and heading dropped."""

    def setUp(self):
        super().setUp()
        self.write("notebook/wiki/pat-lee.md", "---\ntype: Person\ntitle: Pat Lee\naliases:\n  - \"@Pat Lee\"\n---\n\n"
                   "# Pat Lee\n\nWorks on [the plan](q3-plan.md).\n")
        self.write("notebook/wiki/q3-plan.md", "---\ntype: Topic\ntitle: \"Q3: plan?\"\nstatus: draft\n---\n\n# Q3: plan?\n\n"
                   "With [Pat](pat-lee.md#role).\n")
        self.write("notebook/wiki/Kept Name.md", "---\ntype: Topic\nstatus: draft\n---\n\n# Kept Name\n\n## Notes\n")
        self.write("notebook/wiki/index.md", "# Wiki\n")
        self.write("notebook/records/daily/2026-11/2026-11-06.md", "---\ntype: Daily Note\n---\n\nMet [Pat Lee](../../../wiki/pat-lee.md).\n")

    def test_filename_for(self):
        import names
        self.assertEqual("Q3 - plan", names.filename_for("Q3: plan?"))
        self.assertEqual("A - B - C", names.filename_for("A/B | C"))
        self.assertEqual("Words, etc.", names.filename_for("Words, etc."))
        self.assertEqual("env notes", names.filename_for(".env notes"))
        self.assertEqual("Say 'hi' (draft)", names.filename_for('Say "hi" [draft]'))
        self.assertEqual("Luigi Ray-Montañez", names.filename_for("Luigi  Ray-Montan\u0303ez"))
        self.assertLessEqual(len(names.filename_for("word " * 100).encode()), 200)

    def test_report(self):
        proc = self.tool("names.py", "--strict")
        self.assertEqual(1, proc.returncode, proc.stdout)
        self.assertIn("notebook/wiki/pat-lee.md: named pat-lee.md, not its title: -> Pat Lee.md", proc.stdout)
        self.assertIn("notebook/wiki/pat-lee.md: title repeats the filename", proc.stdout)
        self.assertIn("notebook/wiki/Kept Name.md: first heading repeats the name", proc.stdout)
        self.assertNotIn("q3-plan.md: title repeats", proc.stdout, "a title a filename can't hold is kept")
        self.assertNotIn("index.md", proc.stdout)
        self.assertTrue((self.root / "notebook/wiki/pat-lee.md").exists(), "a report writes nothing")

    def test_fix(self):
        proc = self.tool("names.py", "--fix")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual("---\ntype: Person\naliases:\n  - \"@Pat Lee\"\n---\n\nWorks on [the plan](Q3%20-%20plan.md).\n",
                         self.read("notebook/wiki/Pat Lee.md"))
        self.assertEqual("---\ntype: Topic\ntitle: \"Q3: plan?\"\nstatus: draft\n---\n\nWith [Pat](Pat%20Lee.md#role).\n",
                         self.read("notebook/wiki/Q3 - plan.md"))
        self.assertEqual("---\ntype: Topic\nstatus: draft\n---\n\n## Notes\n", self.read("notebook/wiki/Kept Name.md"))
        self.assertIn("[Pat Lee](../../../wiki/Pat%20Lee.md)", self.read("notebook/records/daily/2026-11/2026-11-06.md"))
        self.assertFalse((self.root / "notebook/wiki/pat-lee.md").exists())
        again = self.tool("names.py", "--strict")
        self.assertEqual(0, again.returncode, again.stdout)
        self.assertEqual(0, self.tool("index.py").returncode)
        self.assertIn("* [Pat Lee](Pat%20Lee.md)", self.read("notebook/wiki/index.md"))
        self.assertIn("* [Q3: plan?](Q3%20-%20plan.md)", self.read("notebook/wiki/index.md"))

    def test_unwritten_links_named_by_slug_are_repointed(self):
        self.write("notebook/wiki/hub.md", "---\ntype: Topic\n---\n\n[10x BEARS](10x-bears.md#plan), [Ren\u00e9e M](people/renee-m.md),\n"
                   "[a nickname](sam-ortiz.md), [Q\\[3\\]](q-3.md), [Kept Name](kept-name.md)\n")
        self.write("notebook/records/daily/2026-11/2026-11-07.md", "---\ntype: Daily Note\n---\n\n[10x BEARS](../../../wiki/10x-bears.md)\n")
        report = self.tool("names.py")
        self.assertIn("notebook/wiki/hub.md: unwritten note linked by slug: 10x-bears.md#plan -> 10x%20BEARS.md#plan",
                      report.stdout)
        self.assertIn("5 unwritten links to repoint", report.stdout)
        self.tool("names.py", "--fix")
        hub = self.read("notebook/wiki/hub.md")
        self.assertIn("[10x BEARS](10x%20BEARS.md#plan)", hub)
        self.assertIn("(people/Ren%C3%A9e%20M.md)", hub)
        self.assertIn("[a nickname](sam-ortiz.md)", hub, "text that isn't the slugged name is left alone")
        self.assertIn("[Q\\[3\\]](Q%283%29.md)", hub)
        self.assertIn("[Kept Name](Kept%20Name.md)", hub, "a slug for a note that now exists is repointed to it")
        self.assertIn("[10x BEARS](../../../wiki/10x%20BEARS.md)", self.read("notebook/records/daily/2026-11/2026-11-07.md"))
        only_wiki = self.tool("names.py", "notebook/wiki/hub.md")
        self.assertIn("0 unwritten links", only_wiki.stdout)

    def test_unwritten_links_outside_the_scope_stay(self):
        self.write("notebook/wiki/hub.md", "---\ntype: Topic\n---\n\n[Ren M](people/ren-m.md)\n")
        self.tool("names.py", "--fix", "notebook/wiki/hub.md")
        self.assertIn("(people/ren-m.md)", self.read("notebook/wiki/hub.md"))

    def test_rename_only_keeps_the_copies(self):
        proc = self.tool("names.py", "--fix", "--rename-only")
        self.assertIn("2 notes renamed", proc.stdout)
        self.assertIn("title: Pat Lee", self.read("notebook/wiki/Pat Lee.md"))
        self.assertIn("# Pat Lee", self.read("notebook/wiki/Pat Lee.md"))
        self.assertIn("(Q3%20-%20plan.md)", self.read("notebook/wiki/Pat Lee.md"))
        self.tool("names.py", "--fix")
        self.assertNotIn("title:", self.read("notebook/wiki/Pat Lee.md"))

    def test_collisions_are_left_alone(self):
        self.write("notebook/wiki/Pat Lee.md", "---\ntype: Person\n---\n\nAnother Pat.\n")
        self.write("notebook/wiki/patricia.md", "---\ntype: Person\ntitle: Q3 - plan\n---\n")
        self.write("notebook/wiki/q3.md", "---\ntype: Person\ntitle: Q3 - plan\n---\n")
        proc = self.tool("names.py", "--fix", "notebook/wiki")
        self.assertIn("collision: notebook/wiki/pat-lee.md: notebook/wiki/Pat Lee.md is taken", proc.stderr)
        self.assertIn("collision: notebook/wiki/q3.md", proc.stderr)
        self.assertTrue((self.root / "notebook/wiki/pat-lee.md").exists())
        self.assertIn("title: Pat Lee", self.read("notebook/wiki/pat-lee.md"), "an unrenamed note keeps its title")
        self.assertEqual("Another Pat.", self.read("notebook/wiki/Pat Lee.md").split("---\n\n")[1].strip())

    def test_paths_limit_the_scope(self):
        self.tool("names.py", "--fix", "notebook/wiki/q3-plan.md")
        self.assertTrue((self.root / "notebook/wiki/pat-lee.md").exists())
        self.assertIn("(pat-lee.md#role)", self.read("notebook/wiki/Q3 - plan.md"))

    def test_move_many_in_one_pass(self):
        import move
        changed, _ = move.move_many(self.root, [("notebook/wiki/pat-lee.md", "notebook/wiki/people/Pat Lee.md"),
                                                ("notebook/wiki/q3-plan.md", "notebook/wiki/plans/Q3.md")])
        self.assertIn("[the plan](../plans/Q3.md)", self.read("notebook/wiki/people/Pat Lee.md"))
        self.assertIn("[Pat](../people/Pat%20Lee.md#role)", self.read("notebook/wiki/plans/Q3.md"))
        self.assertEqual(3, len(changed))
        with self.assertRaises(SystemExit):
            move.move_many(self.root, [("notebook/wiki/plans/Q3.md", "notebook/wiki/x.md"),
                                       ("notebook/wiki/Kept Name.md", "notebook/wiki/X.md")])


class CheckKbFindingsTest(VaultTestCase):
    """check-kb --findings: the failing findings, one per line, sorted; no summaries or notices."""

    def setUp(self):
        super().setUp()
        (self.root / "knowledge-base.yaml").write_text(KB_YAML_LINKS)

    def check_kb(self, *args):
        return self.tool("check-kb.py", *args)

    def test_clean_vault_prints_nothing(self):
        self.write("notebook/wiki/a.md", "---\ntype: Topic\n---\nSee [b](b.md), not written yet.\n")
        self.tool("index.py")
        proc = self.check_kb("--findings")
        self.assertEqual((0, ""), (proc.returncode, proc.stdout), proc.stderr)
        self.assertIn("link_validator: {", self.check_kb().stdout, "the default output keeps its summaries")

    def test_findings_are_the_violation_lines(self):
        self.write("notebook/wiki/a.md", "---\ntype: Topic\n---\nSee [[@Pat Lee]] and [[Plan]] and [x](../../x.md).\n")
        self.write("notebook/wiki/Plann.md", "---\ntype: Topic\n---\nA [likely typo](Plan.md).\n")
        self.tool("index.py")
        proc = self.check_kb("--findings")
        self.assertEqual(1, proc.returncode, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertIn("link_validator: wikilink: notebook/wiki/a.md: [[@Pat Lee]]", lines)
        self.assertIn("link_validator: wikilink: notebook/wiki/a.md: [[Plan]]", lines)
        self.assertEqual(sorted(lines), lines)
        self.assertFalse(any(line.startswith(" ") or "{" in line or "notice" in line or str(self.root) in line
                             for line in lines), lines)
        default = self.check_kb().stdout.splitlines()
        self.assertTrue(any("likely-typo" in line for line in default), "the default output lists notices")
        self.assertEqual(sorted(lines), sorted(line[2:] for line in default
                                               if line.startswith("  ") and "notice:" not in line))
        self.assertEqual(proc.stdout, self.check_kb("--findings").stdout, "the same files, the same lines")

    def test_configuration_error_is_exit_2_on_stderr(self):
        (self.root / "knowledge-base.yaml").write_text("rules:\n  checks:\n    okf: 3\n")
        proc = self.check_kb("--findings")
        self.assertEqual((2, ""), (proc.returncode, proc.stdout))
        self.assertIn("check-kb:", proc.stderr)


class FixLinksTest(unittest.TestCase):
    """fix-links.py: wikilinks become relative Markdown links. It runs on the standard library alone (python -S)."""

    DAILY = "notebook/records/daily/2026-11/2026-11-05.md"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "knowledge-base.yaml").write_text(KB_YAML)
        self.write("notebook/.okfignore", "templates/\n")
        self.write("notebook/wiki/people/Pat Lee.md", "---\ntype: Person\naliases: ['@Pat Lee']\n---\n")
        self.write("notebook/wiki/Plan (v2).md", "---\ntype: Topic\n---\n## Next steps\n")
        self.write("notebook/wiki/Retro.md", "---\ntype: Topic\n---\n")
        self.write("notebook/records/Retro.md", "---\ntype: Topic\n---\n")
        self.write("notebook/templates/Template.md", "# {{title}}\n")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())
        return path

    def read(self, rel):
        return (self.root / rel).read_bytes().decode()

    def fix(self, *args, stdlib=True):
        # -I -S: no site-packages, so no PyYAML, as on a machine with only the system python3
        flags = ["-I", "-S"] if stdlib else []
        return subprocess.run([sys.executable, *flags, str(KIT / "tools/fix-links.py"), "--root", str(self.root),
                               *args], capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def note(self, body, rel=DAILY):
        self.write(rel, "---\ntype: Daily Note\n---\n" + body)
        proc = self.fix(rel)
        self.assertEqual(0, proc.returncode, proc.stderr)
        return self.read(rel).split("---\n", 2)[2], proc.stdout

    def test_each_wikilink_form(self):
        body, out = self.note("[[Plan (v2)]] [[Plan (v2)|the plan]] [[Plan (v2)#Next steps]] "
                              "[[Plan (v2)#Next steps|next]] | [[Plan (v2)\\|cell]] |\n")
        href = "../../../wiki/Plan%20%28v2%29.md"
        self.assertEqual(f"[Plan (v2)]({href}) [the plan]({href}) [Plan (v2)]({href}#Next%20steps) "
                         f"[next]({href}#Next%20steps) | [cell]({href}) |\n", body)
        self.assertIn(f"{self.DAILY}: [[Plan (v2)]] -> [Plan (v2)]({href})", out.splitlines())

    def test_code_comments_frontmatter_and_embeds_are_left_alone(self):
        text = ("---\ntype: Daily Note\nup: \"[[Retro]]\"\n---\n`[[Plan (v2)]]` ![[Plan (v2)]] <!-- [[Plan (v2)]] -->\n"
                "```\n[[Plan (v2)]]\n```\n~~~md\n[[Plan (v2)]]\n~~~\n")
        self.write(self.DAILY, text)
        proc = self.fix(self.DAILY)
        self.assertEqual(text, self.read(self.DAILY))
        self.assertIn(f"{self.DAILY}: ![[Plan (v2)]] left: embed", proc.stdout)
        self.assertIn(f"{self.DAILY}: [[Retro]] left: in frontmatter", proc.stdout)
        self.assertEqual(2, len(proc.stdout.splitlines()), proc.stdout)

    def test_resolution(self):
        body, out = self.note("[[plan (V2)]] [[Retro]] [[New Topic]] [[Template]] [[wiki/Retro]]\n")
        self.assertEqual("[plan (V2)](../../../wiki/Plan%20%28v2%29.md) [[Retro]] "
                         "[New Topic](../../../wiki/New%20Topic.md) [Template](../../../wiki/Template.md) "
                         "[Retro](../../../wiki/Retro.md)\n", body, "case-insensitive; ambiguous; unwritten; "
                         "an ignored folder is not a note; a path")
        self.assertIn(f"{self.DAILY}: [[Retro]] left: ambiguous: records/Retro.md, wiki/Retro.md", out)

    def test_exact_match_wins_over_case(self):
        self.write("notebook/wiki/retro notes.md", "---\ntype: Topic\n---\n")
        self.write("notebook/records/Retro Notes.md", "---\ntype: Topic\n---\n")
        body, _ = self.note("[[Retro Notes]]\n")
        self.assertEqual("[Retro Notes](../../Retro%20Notes.md)\n", body)

    def test_people(self):
        body, _ = self.note("[[@Pat Lee]] [[@pat lee|Pat]] [[@Sam Roe]] [[@Retro]]\n")
        self.assertEqual("[Pat Lee](../../../wiki/people/Pat%20Lee.md) [Pat](../../../wiki/people/Pat%20Lee.md) "
                         "[Sam Roe](../../../wiki/people/Sam%20Roe.md) [[@Retro]]\n", body,
                         "a person note; any case; not written yet; a name only other notes have is ambiguous")

    def test_people_folder_setting(self):
        (self.root / "notebook-kit.yaml").write_text("tasks: false\npeople: wiki/folks/  # where people go\n"
                                                     "obsidian:\n  settings:\n    people: nope\n")
        body, _ = self.note("[[@Sam Roe]]\n", rel="notebook/wiki/a.md")
        self.assertEqual("[Sam Roe](folks/Sam%20Roe.md)\n", body)
        self.write("notebook/wiki/b.md", "[[@Sam Roe]]\n")
        self.fix("notebook/wiki/b.md", stdlib=False)  # read with PyYAML, where it is installed
        self.assertEqual("[Sam Roe](folks/Sam%20Roe.md)\n", self.read("notebook/wiki/b.md"))
        (self.root / "notebook-kit.yaml").write_text("people: ../out\n")
        proc = self.fix("notebook/wiki/a.md")
        self.assertEqual(2, proc.returncode)
        self.assertIn("notebook-kit.yaml", proc.stderr)

    def test_paths_are_relative_to_the_note(self):
        body, _ = self.note("[[Plan (v2)|r]]\n[[@Pat Lee]]\n", rel="notebook/records/Plan.md")
        self.assertEqual("[r](../wiki/Plan%20%28v2%29.md)\n[Pat Lee](../wiki/people/Pat%20Lee.md)\n", body)

    def test_idempotent_and_line_endings_kept(self):
        self.write(self.DAILY, "---\r\ntype: Daily Note\r\n---\r\n[[@Pat Lee]] and [[Retro]]\r\nno newline")
        self.fix(self.DAILY)
        once = self.read(self.DAILY)
        self.assertEqual("---\r\ntype: Daily Note\r\n---\r\n[Pat Lee](../../../wiki/people/Pat%20Lee.md) and "
                         "[[Retro]]\r\nno newline", once)
        mtime = (self.root / self.DAILY).stat().st_mtime_ns
        again = self.fix(self.DAILY)
        self.assertEqual(once, self.read(self.DAILY))
        self.assertEqual(mtime, (self.root / self.DAILY).stat().st_mtime_ns, "nothing changed, nothing written")
        self.assertNotIn("->", again.stdout)

    def test_dry_run(self):
        text = "---\ntype: Daily Note\n---\n[[Retro Board]]\n"
        self.write(self.DAILY, text)
        proc = self.fix("--dry-run", self.DAILY)
        self.assertEqual(0, proc.returncode)
        self.assertIn(f"{self.DAILY}: [[Retro Board]] -> [Retro Board](../../../wiki/Retro%20Board.md)", proc.stdout)
        self.assertEqual(text, self.read(self.DAILY))

    def test_only_vault_notes_are_touched(self):
        for rel in ("README.md", "notebook/templates/daily.md", "notebook/.obsidian/x.md", "notebook/wiki/a.txt"):
            self.write(rel, "[[Retro Board]]\n")
        outside = self.root.parent / "outside-fix-links.md"
        proc = self.fix("README.md", "notebook/templates/daily.md", "notebook/.obsidian/x.md", "notebook/wiki/a.txt",
                        "notebook/missing.md", str(outside), str(self.root / "notebook/wiki/Retro.md"))
        self.assertEqual((0, ""), (proc.returncode, proc.stdout), proc.stderr)
        for rel in ("README.md", "notebook/templates/daily.md", "notebook/.obsidian/x.md", "notebook/wiki/a.txt"):
            self.assertEqual("[[Retro Board]]\n", self.read(rel))

    def test_absolute_paths_inside_the_root(self):
        self.write(self.DAILY, "[[Retro Board]]\n")
        self.fix(str(self.root / self.DAILY))
        self.assertEqual("[Retro Board](../../../wiki/Retro%20Board.md)\n", self.read(self.DAILY))

    def test_usage_errors(self):
        self.assertEqual(2, self.fix("--nope").returncode)
        proc = subprocess.run([sys.executable, str(KIT / "tools/fix-links.py"), "--root", str(self.root / "no")],
                              capture_output=True, text=True)
        self.assertEqual(2, proc.returncode)

    @unittest.skipUnless(os.environ.get("KBI_SRC"), "KBI_SRC not set")
    def test_converted_links_pass_check_kb(self):
        (self.root / "knowledge-base.yaml").write_text(KB_YAML_LINKS)
        (self.root / "notebook/records/Retro.md").unlink()  # retro is unique again
        self.write(self.DAILY, "---\ntype: Daily Note\n---\n[[@Pat Lee]] [[@Sam Roe]] [[Plan (v2)#Next steps|n]] "
                               "[[New Topic]] [[retro]]\n")
        self.fix(self.DAILY)
        subprocess.run([sys.executable, str(KIT / "tools/index.py"), "--root", str(self.root)], check=True,
                       capture_output=True)
        check = [sys.executable, str(KIT / "tools/check-kb.py"), "--root", str(self.root), "--findings"]
        proc = subprocess.run(check, capture_output=True, text=True)
        self.assertEqual((0, ""), (proc.returncode, proc.stdout), proc.stderr)
        self.write("notebook/wiki/x.md", "---\ntype: Topic\n---\n[[Retro]]\n")  # the check does see wikilinks
        self.assertIn("wikilink: notebook/wiki/x.md: [[Retro]]", subprocess.run(check, capture_output=True,
                                                                                 text=True).stdout)


if __name__ == "__main__":
    unittest.main()
