"""Build a workspace from seed/ the way docs/adoption.md says, then run every check on it.

Fixtures are synthetic. The patterns (git submodules in a real workspace) are simulated by copying the kit's
directories and its own grafted knowledge-base-kit, so no network is needed. Its checker comes from KBI_SRC (skipped if unset).
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
EXPORTED = ("docs", "templates", "skills", "tools", "seed")
PLACEHOLDER = re.compile(r"<<([A-Z_]+)>>")
VALUES = {
    "WORKSPACE_NAME": "Example Workspace",
    "ONE_LINE_DESCRIPTION": "A synthetic workspace for tests.",
    "OWNER": "the owner",
    "WHAT_WORK_BELONGS_HERE": "tests",
    "WHAT_STAYS_ELSEWHERE": "everything else",
    "SUITABLE_DATA": "synthetic data",
    "EXCLUDED_DATA": "real data",
    "APPROVED_SERVICES": "none",
    "EXCLUDED_SERVICES": "all",
}


def build_workspace(root: Path) -> None:
    for profile_or_common in ("profiles/generic", "common"):
        shutil.copytree(KIT / "seed" / profile_or_common, root, dirs_exist_ok=True,
                        copy_function=lambda s, d: None if Path(d).exists() else shutil.copy2(s, d))
    pattern = root / ".patterns" / "notebook-kit"
    pattern.mkdir(parents=True)
    for name in EXPORTED:
        shutil.copytree(KIT / name, pattern / name)
    for name in ("README.md", "CHANGELOG.md", "pattern.nix"):
        if (KIT / name).exists():
            shutil.copy2(KIT / name, pattern / name)
    shutil.copytree(KIT / ".patterns" / "knowledge-base-kit", root / ".patterns" / "knowledge-base-kit",
                    ignore=shutil.ignore_patterns(".git"))
    shutil.copy2(KIT / ".patterns" / "README.md", root / ".patterns" / "README.md")
    for template in (pattern / "templates").glob("*.md"):
        shutil.copy2(template, root / "notebook/templates" / template.name)
    for path in root.rglob("*"):
        if path.is_file() and ".patterns" not in path.parts and ".obsidian" not in path.parts:
            text = path.read_text()
            if PLACEHOLDER.search(text):
                path.write_text(PLACEHOLDER.sub(lambda m: VALUES[m.group(1)], text))


class SeedTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        build_workspace(self.root)

    def run_tool(self, *args, env=None):
        return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=self.root,
                              env={**os.environ, **(env or {}), "PYTHONDONTWRITEBYTECODE": "1"})

    def test_placeholders_are_all_documented(self):
        used = set()
        for path in (KIT / "seed").rglob("*"):
            if path.is_file():
                used |= set(PLACEHOLDER.findall(path.read_text()))
        self.assertEqual(set(), used - set(VALUES), "seed placeholders missing from the test's value map")

    def test_no_placeholders_remain_after_filling(self):
        for path in self.root.rglob("*"):
            if path.is_file() and ".patterns" not in path.parts and ".obsidian" not in path.parts:
                self.assertIsNone(PLACEHOLDER.search(path.read_text()), path)

    def test_adoption_grafts_the_release_it_ships_in(self):
        newest = re.search(r"^## (v[0-9.]+)", (KIT / "CHANGELOG.md").read_text(), re.M).group(1)
        self.assertIn(f"notebook-kit@{newest}", (KIT / "docs/adoption.md").read_text())

    def test_seed_pins_the_tuteur_the_kit_uses(self):
        pin = re.search(r"danielnaab/tuteur/v[0-9.]+", (KIT / "flake.nix").read_text()).group(0)
        self.assertIn(pin, (KIT / "seed/common/flake.nix").read_text())

    def test_flake_names_no_provider(self):
        # The patterns are git submodules; each wires itself (pattern.nix), so the flake has no provider inputs.
        # They are in tuteur's default folder, .patterns/, so the flake names no `dir`.
        flake = (self.root / "flake.nix").read_text()
        self.assertIn("inputs.self.submodules = true;", flake)
        self.assertNotIn("dir =", flake)
        self.assertNotIn("flake = false", flake)
        self.assertNotIn("notebook-kit", flake.split("outputs")[1])
        self.assertEqual("use flake\n", (self.root / ".envrc").read_text())

    def test_agents_points_at_the_patterns_index(self):
        # tuteur writes .patterns/README.md: what each pinned pattern ships and which of its docs to read
        self.assertIn("](.patterns/README.md)", (self.root / "AGENTS.md").read_text())
        self.assertTrue((self.root / ".patterns/README.md").is_file())

    def test_settings_file_is_seeded_with_the_defaults(self):
        sys.path.insert(0, str(KIT / "tools"))
        import kit_settings
        import obsidian_settings
        self.assertEqual(True, kit_settings.load(self.root)["tasks"])
        self.assertEqual({"settings": {}}, obsidian_settings.workspace_config(self.root))

    def test_task_check_passes_on_empty_workspace(self):
        proc = self.run_tool(str(KIT / "tools/check-tasks.py"), "--root", str(self.root))
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)

    def test_templates_match_canonical(self):
        proc = self.run_tool(str(KIT / "tools/check-templates.py"), "--root", str(self.root), "--strict")
        self.assertEqual(0, proc.returncode, proc.stdout)

    def test_daily_template_reserves_empty_human_notes_before_agent_sections(self):
        daily = (self.root / "notebook/templates/daily.md").read_text()
        self.assertEqual(["Notes", "Activity", "Lookups", "Agent sessions"],
                         re.findall(r"^## (.+)$", daily, re.M))
        self.assertRegex(daily, r"## Notes\n\n## Activity")
        self.assertNotIn("<!--", daily, "ownership guidance belongs in workflow docs, not every daily note")

    def test_obsidian_settings_match_the_seed(self):
        proc = self.run_tool(str(KIT / "tools/check-obsidian.py"), "--root", str(self.root), "--strict")
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)

    def test_integrity_checks_pass(self):
        kbi = os.environ.get("KBI_SRC")
        if not kbi:
            self.skipTest("KBI_SRC not set")
        proc = self.run_tool(str(KIT / "tools/check-kb.py"), "--root", str(self.root), env={"KBI_SRC": kbi})
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)

    def test_indexes_are_current(self):
        kbi = os.environ.get("KBI_SRC")
        if not kbi:
            self.skipTest("KBI_SRC not set")
        proc = self.run_tool(str(KIT / "tools/index.py"), "--root", str(self.root), "--check", env={"KBI_SRC": kbi})
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)

    def test_tasks_facts_are_seeded_and_current(self):
        # the seed's tasks.facts.json is what the tool generates (contracts/tasks-1.md), apart from its producer
        spec = importlib.util.spec_from_file_location("check_tasks", KIT / "tools/check-tasks.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        seeded = KIT / "seed/common/notebook/tasks" / checker.FACTS
        self.assertTrue(checker.facts_current(seeded, checker.facts(self.root)), "regenerate it with index.py")
        self.assertTrue((self.root / "notebook/tasks" / checker.FACTS).is_file())

    def test_vault_settings_live_in_the_vault(self):
        self.assertFalse((self.root / ".obsidian").exists())
        daily = json.loads((self.root / "notebook/.obsidian/daily-notes.json").read_text())
        self.assertEqual("records/daily", daily["folder"])
        self.assertTrue((self.root / "notebook" / (daily["template"] + ".md")).is_file())

    def test_hook_wrapper_is_executable_and_runs_the_kit_hook(self):
        wrapper = self.root / ".githooks/pre-commit"
        self.assertTrue(os.access(wrapper, os.X_OK), "git runs the wrapper itself, so it must be executable")
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        proc = subprocess.run([str(wrapper)], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)  # no staged Markdown: exits 0
        # a fresh clone before `git submodule update --init`: the pattern is an empty folder
        shutil.rmtree(self.root / ".patterns/notebook-kit")
        (self.root / ".patterns/notebook-kit").mkdir()
        proc = subprocess.run([str(wrapper)], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(1, proc.returncode)
        self.assertIn("git submodule update --init", proc.stderr)

    def test_hook_skips_staged_pattern_markdown(self):
        # Explicit paths bypass markdownlint's ignores, so the hook must not pass pattern files at all: the pattern's
        # seed links resolve only inside a workspace. The patterns folder is the one tuteur's marker README names.
        self.assertEqual(["--no-globs", "./README.md"], self.staged_lint_args(".patterns"))

    def test_hook_skips_a_patterns_folder_under_another_name_or_a_subdirectory_flake(self):
        # a workspace that kept graft's .scions/ (kit v3.0 and earlier), or whose flake sits in a subdirectory
        for folder in (".scions", "nix/workspace/.patterns", "nix/agent-tools/.scions"):
            with self.subTest(folder=folder):
                tmp = tempfile.TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                self.root = Path(tmp.name)
                build_workspace(self.root)
                (self.root / folder).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(self.root / ".patterns", self.root / folder)
                justfile = self.root / "justfile"
                justfile.write_text(justfile.read_text().replace('".patterns/', f'"{folder}/'))
                self.assertEqual(["--no-globs", "./README.md"], self.staged_lint_args(folder))

    def test_hook_passes_each_staged_name_as_one_argument(self):
        # Names a title can give a note: spaces and non-ASCII (git C-quotes those without -z), and leading # or !
        # (a negation to markdownlint-cli2, so each path gets ./); a leading - or a newline must not split or vanish.
        names = ["a note.md", "a \u2014 b.md", "#tag.md", "!bang.md", "-dash.md", "two\nlines.md", "sub dir/x [1].md"]
        (self.root / "sub dir").mkdir()
        for name in names:
            (self.root / name).write_text("# A\n\ntext\n")
        args = self.staged_lint_args(".patterns", names)
        self.assertEqual("--no-globs", args[0])
        self.assertEqual(sorted(["./README.md", *(f"./{name}" for name in names)]), sorted(args[1:]))

    @unittest.skipUnless(shutil.which("markdownlint-cli2"), "markdownlint-cli2 not on PATH")
    def test_hook_lints_staged_names_with_spaces_and_non_ascii(self):
        # The real markdownlint: a heading without its blank line fails in whichever staged file it is.
        for bad in ("a note.md", "a \u2014 b.md"):
            with self.subTest(bad=bad):
                tmp = tempfile.TemporaryDirectory()
                self.addCleanup(tmp.cleanup)
                self.root = Path(tmp.name)
                build_workspace(self.root)
                names = ["plain.md", "a note.md", "a \u2014 b.md"]
                for name in names:
                    (self.root / name).write_text("# A\ntext\n" if name == bad else "# A\n\ntext\n")
                proc = self.run_staged_hook(".patterns", names, lint=None)
                self.assertNotEqual(0, proc.returncode, proc.stdout + proc.stderr)
                self.assertIn("Linting: 4 file(s)", proc.stdout + proc.stderr)  # and README.md
                # markdownlint-cli2 0.21 (nixos-26.05) prints `FILE:1 error MD022`, older ones `FILE:1 MD022`
                self.assertRegex(proc.stdout + proc.stderr, re.escape(f"{bad}:1 ") + r"(error )?MD022")

    def staged_lint_args(self, patterns, names=()):
        record = self.root / ".lint-args"
        proc = self.run_staged_hook(patterns, names, lint=f'#!/bin/sh\nprintf "%s\\0" "$@" > "{record}"\n')
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        return record.read_text().split("\0")[:-1]

    def run_staged_hook(self, patterns, names, lint):
        """Stage README.md, the patterns folder's READMEs and names, then run the kit hook; lint stubs markdownlint."""
        hook = self.root / ".hook"
        shutil.copy2(KIT / "tools/hooks/pre-commit", hook)
        stubs = self.root / ".stubs"
        stubs.mkdir()
        if lint is not None:
            (stubs / "markdownlint-cli2").write_text(lint)
        (stubs / "nix").write_text("#!/bin/sh\nexit 0\n")
        (stubs / "just").write_text("#!/bin/sh\nexit 0\n")
        for stub in stubs.iterdir():
            stub.chmod(0o755)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        subprocess.run(["git", "--literal-pathspecs", "add", "--", "README.md", f"{patterns}/README.md",
                        f"{patterns}/notebook-kit/README.md", *names],
                       cwd=self.root, check=True)
        return subprocess.run(["sh", str(hook)], cwd=self.root, capture_output=True,
                              text=True, env={**os.environ, "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}"})

    def test_hook_never_runs_nix_without_a_root_flake(self):
        # A workspace whose flake is in a subdirectory: with no tools on PATH the hook says so, and never runs nix.
        stubs = self.root / ".stubs"
        stubs.mkdir()
        called = self.root / ".nix-called"
        (stubs / "nix").write_text(f'#!/bin/sh\ntouch "{called}"\n')
        (stubs / "nix").chmod(0o755)
        (self.root / "flake.nix").unlink()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "README.md"], cwd=self.root, check=True)
        for tool in ("git", "sh"):  # PATH holds only these and the stub, whatever else the machine has
            (stubs / tool).symlink_to(shutil.which(tool))
        proc = subprocess.run([str(stubs / "sh"), str(self.root / ".githooks/pre-commit")], cwd=self.root,
                              capture_output=True, text=True, env={**os.environ, "PATH": str(stubs)})
        self.assertEqual(1, proc.returncode, proc.stdout + proc.stderr)
        self.assertIn("no flake.nix at the top", proc.stderr)
        self.assertFalse(called.exists())

    def test_skill_files_are_loadable(self):
        for skill in (self.root / ".patterns/notebook-kit/skills").glob("*/SKILL.md"):
            head = skill.read_text().split("---")[1]
            self.assertRegex(head, r"(?m)^name: " + skill.parent.name + r"$")
            self.assertRegex(head, r"(?m)^description: .{40,}")
        settings = json.loads((self.root / ".pi/settings.json").read_text())
        target = (self.root / ".pi" / settings["skills"][0]).resolve()
        self.assertTrue(target.is_dir())


JUST = shutil.which("just")
KIT_RECIPES = {
    "check": ["check", "patterns-check", "check-kb", "check-tasks", "check-templates", "check-obsidian"],
    "notes": ["index", "move", "names", "fix-links", "queue"],
    "deps": ["outdated", "changelog", "upgrade", "migrate", "sync"],
    "migrations": ["convert", "upgrade-obsidian"],
}


@unittest.skipUnless(JUST, "just not on PATH")
class JustMenuTest(unittest.TestCase):
    """The seeded justfile imports the kit's menu from the pattern; recipes pass arguments through intact."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        build_workspace(self.root)
        # Stub tools record one line per call: their name and arguments, separated by \x1f, so quoting is exact.
        self.stubs = self.root / ".stubs"
        self.stubs.mkdir()
        self.log = self.root / ".calls"
        for name in ("check-kb", "check-tasks", "check-templates", "check-obsidian", "nb-index", "nb-move", "nb-names",
                     "nb-fix-links", "nb-convert", "nb-queue", "upgrade-obsidian", "tuteur"):
            stub = self.stubs / name
            stub.write_text(f'#!/bin/sh\n{{ printf {name}; for a; do printf "\\037%s" "$a"; done; echo; }} >> "{self.log}"\n')
            stub.chmod(0o755)
        self.env = {**os.environ, "KIT_RUN": f"{self.stubs}/{{}}", "PATTERNS_RUN": str(self.stubs / "tuteur")}

    def just(self, *args, cwd=None, env=None):
        return subprocess.run([JUST, *args], capture_output=True, text=True, cwd=cwd or self.root,
                              env=env or self.env)

    def calls(self):
        if not self.log.exists():
            return []
        return [line.split("\x1f") for line in self.log.read_text().splitlines()]

    def test_no_arguments_lists_the_grouped_menu(self):
        proc = self.just()
        self.assertEqual(0, proc.returncode, proc.stderr)
        for group, recipes in KIT_RECIPES.items():
            self.assertIn(f"[{group}]", proc.stdout)
            for recipe in recipes:
                line = re.search(rf"(?m)^\s+{re.escape(recipe)}\b.*# (.+)$", proc.stdout)
                self.assertIsNotNone(line, f"{recipe} is listed with a description")
        self.assertNotRegex(proc.stdout, r"(?m)^\s+(check-local|default)\b", "private recipes stay unlisted")
        # just finds the workspace justfile from inside the vault
        self.assertEqual(proc.stdout, self.just(cwd=self.root / "notebook").stdout)

    def test_every_recipe_resolves(self):
        for recipes in KIT_RECIPES.values():
            for recipe in recipes:
                proc = self.just("--show", recipe)
                self.assertEqual(0, proc.returncode, proc.stderr)

    def test_default_runs_tools_and_tuteur_through_the_root_flake(self):
        env = {k: v for k, v in os.environ.items() if k not in ("KIT_RUN", "PATTERNS_RUN", "GRAFT_RUN")}
        proc = self.just("--dry-run", "check-kb", "--root", ".", env=env)
        self.assertIn('nix run .#check-kb -- "$@"', proc.stderr)
        proc = self.just("--dry-run", "upgrade", "x@v1", env=env)
        self.assertIn('nix run .#tuteur -- upgrade "$@"', proc.stderr)

    def test_graft_names_still_work(self):
        # graft_run, GRAFT_RUN and the recipe graft-check, the names before v3.0.0
        env = {k: v for k, v in os.environ.items() if k not in ("KIT_RUN", "PATTERNS_RUN", "GRAFT_RUN")}
        proc = self.just("--dry-run", "outdated", env={**env, "GRAFT_RUN": "old-env"})
        self.assertIn('old-env outdated "$@"', proc.stderr)
        with (self.root / "justfile").open("a") as justfile:
            justfile.write(f'\ngraft_run := "{self.stubs}/tuteur"\n')
        proc = self.just("graft-check", env=env)
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual([["tuteur", "check"]], self.calls())

    def test_check_runs_every_kit_check(self):
        proc = self.just("check")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual([["tuteur", "check"], ["check-kb"], ["check-tasks"], ["nb-index", "--check"],
                          ["check-obsidian"]], self.calls())

    def test_an_empty_pattern_still_lists_the_workspace_recipes(self):
        # a fresh clone before `git submodule update --init`: `import?` skips the kit's menu
        shutil.rmtree(self.root / ".patterns/notebook-kit")
        (self.root / ".patterns/notebook-kit").mkdir()
        with (self.root / "justfile").open("a") as justfile:
            justfile.write("\n# A workspace recipe\nmine:\n    @echo mine\n")
        proc = self.just()
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn("mine", proc.stdout)

    def test_arguments_pass_through_intact(self):
        proc = self.just("move", "notebook/a b.md", "notebook/c.md", "--dry-run", cwd=self.root / "notebook")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.just("index", "--check")
        self.just("names", "notebook/wiki/a b.md", "--fix")
        self.just("changelog", "notebook-kit")
        self.just("fix-links", "--dry-run", "notebook/records/a b.md")
        self.just("check-kb", "--findings")
        self.just("check-tasks", "--findings")
        self.just("queue", "notebook/tasks/2026-01/a b.md", "--date", "2026-01-02")
        self.assertEqual([["nb-move", "notebook/a b.md", "notebook/c.md", "--dry-run"], ["nb-index", "--check"],
                          ["nb-names", "notebook/wiki/a b.md", "--fix"], ["tuteur", "changelog", "notebook-kit"],
                          ["nb-fix-links", "--dry-run", "notebook/records/a b.md"], ["check-kb", "--findings"],
                          ["check-tasks", "--findings"],
                          ["nb-queue", "notebook/tasks/2026-01/a b.md", "--date", "2026-01-02"]], self.calls())

    def test_sync_runs_tuteur_bare_and_upgrade_applies_obsidian_and_lists_next_steps(self):
        self.just("sync")
        proc = self.just("upgrade", "notebook-kit@v9.9.9")
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual([["tuteur"], ["tuteur", "upgrade", "notebook-kit@v9.9.9"], ["upgrade-obsidian"]],
                         self.calls())
        for step in ("just changelog", "just migrate", "just check", "Commit"):
            self.assertIn(step, proc.stdout)

    def test_workspace_overrides_how_tools_run_and_extends_check(self):
        env = {k: v for k, v in os.environ.items() if k not in ("KIT_RUN", "PATTERNS_RUN", "GRAFT_RUN")}
        with (self.root / "justfile").open("a") as justfile:
            justfile.write(f'\nkit_run := "{self.stubs}/{{}}"\npatterns_run := "{self.stubs}/tuteur"\n'
                           f'\ncheck-local:\n    @echo local >> "{self.log}"\n')
        proc = self.just("check", env=env)
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual([["tuteur", "check"], ["check-kb"], ["check-tasks"], ["nb-index", "--check"],
                          ["check-obsidian"], ["local"]], self.calls())
        self.just("outdated", env=env)
        self.assertEqual(["tuteur", "outdated"], self.calls()[-1])

    def test_check_passes_with_the_real_tools(self):
        kbi = os.environ.get("KBI_SRC")
        if not kbi:
            self.skipTest("KBI_SRC not set")
        tools = self.root / ".patterns/notebook-kit/tools"
        # each tool by its name in pattern.nix, as the tools package has it
        bin_ = self.root / ".bin"
        bin_.mkdir()
        for name, script in (("check-kb", "check-kb"), ("check-tasks", "check-tasks"), ("nb-index", "index"),
                             ("check-obsidian", "check-obsidian"), ("nb-queue", "task-queue")):
            (bin_ / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tools}/{script}.py" "$@"\n')
            (bin_ / name).chmod(0o755)
        # tuteur check needs the workspace's flake; its own tests cover it
        env = {**os.environ, "KIT_RUN": f"{bin_}/{{}}", "PATTERNS_RUN": "true", "PYTHONDONTWRITEBYTECODE": "1"}
        proc = self.just("check", env=env)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertIn("all checks passed", proc.stdout)
        # the seed's empty tasks.facts.json is current, and its queue is empty
        proc = self.just("queue", "--date", "2026-01-02", env=env)
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertEqual("Arrived on 2026-01-02 (surface_on on or before it): 0.\n", proc.stdout)
        self.assertNotIn("stale", proc.stderr)


if __name__ == "__main__":
    unittest.main()
