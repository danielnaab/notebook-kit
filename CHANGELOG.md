# Changelog

## v4.1.0 - 2026-12-26

### Added

- Guides for three note types: [Session record](docs/guides/session-record.md),
  [Daily note](docs/guides/daily-note.md), and [Topic](docs/guides/topic.md) for wiki pages. Agents follow them
  when writing, and reviewers check against them. Each replaces its type's rules in the workflow doc, template
  comments, and `notebook-wrap`.
- New in substance:
  - A session record is written only when the task record and one daily line would lose something without it.
  - Session records are kept short.
  - The session template's headings are a suggestion. Other headings may fit a thread better.
  - A session record does not need a running log of steps or a copy of the task's Done when.
  - A session record or daily note does not need an empty heading the editor added. The daily template's
    headings stay.
  - A topic does not need a heading for every aspect or the history of how understanding changed.
  - A topic is revisited when a cited source changes, `stale_after` passes, or a newer decision is recorded.
  - A guide's qualities are ranked. When two conflict, the earlier one wins.

### Changed

- [docs/workflow.md](docs/workflow.md): Daily notes, Lookup signals, Sessions and closure, and Durable notes
  keep their headings and anchors. They now hold only the rules that apply to every type, and link the guides.
  A record can now take a dated follow-up after its date, not only a dated correction.
- `templates/session.md` and `templates/wiki.md`: one comment pointing to the guide replaces the per-section
  comments. Headings and frontmatter fields are unchanged. `templates/daily.md` is unchanged.
- `notebook-wrap` links the guides instead of restating them. [Layout](docs/layout.md#notes) links the Session
  record guide for `harness_sessions`.
- **The kit's pot input and its pot workflow take pot 0.17.0** (from 0.15.2; pot-action's ci root with it). Nothing
  changes for a workspace: the kit still needs pot 0.15.2 or later.

### Upgrading

1. Run `just check-templates`. `session.md` and `wiki.md` now report `changed`.
2. Find the workspace's patterns folder. It is `.patterns/` at the top, `nix/workspace/.patterns/` or another
   subdirectory in the subdirectory layout, or `.scions/` before kit v3.1.0. Substitute it for `<patterns>`
   below.
3. If the workspace had not adapted a template, copy the kit's version:
   `cp <patterns>/notebook-kit/templates/session.md <patterns>/notebook-kit/templates/wiki.md notebook/templates/`.
   If it had, replace its HTML comments by hand with the kit's pointer comment. The comment names
   `docs/guides/<guide>.md in the pinned notebook-kit`, which holds in any patterns folder.
4. Search the workspace's own docs for copies of the moved rules:
   `git grep -n -e 'Reserve Notes' -e 'harness_sessions' -e 'Stable means' -- docs AGENTS.md`. Where a local
   doc restates a daily, session or wiki rule, link the guide in `<patterns>/notebook-kit/docs/guides/`
   instead. Keep only the local difference.
5. Links to `workflow.md#daily-notes`, `#lookup-signals`, `#sessions-and-closure`, and `#durable-notes` still
   resolve. Nothing changes for them.
6. Done when `just check-templates` reports `same` for the templates you did not adapt, and `just check` passes.

## v4.0.0 - 2026-12-25

A breaking version for a workspace whose flake has `inputs.pot`: the kit declares pot's kit 1.3, which pot before
0.15.0 refuses, so that workspace takes pot 0.15.2 first. A workspace without `inputs.pot` gets nothing
new and loses nothing.

### Added

- **`check-kb` is a gate** (`produces = "check/1"` on its recipe, kit 1.3). A `pot dispatch --recipe check-kb` run
  leaves a [check/1](https://github.com/danielnaab/pot/blob/v0.15.2/contracts/check-1.md) note on the checked tree
  (`refs/notes/facts/check-1`): the outcome, the host and when. grove 0.15.0 reads the notes: `check.unrun` when the
  tree at `HEAD` has no line for the gate, `check.failed` when its latest line failed, and `facts.unpushed` until the
  notes are pushed. `just check-kb` and the other ways of running it leave no note.
- In a workspace that uses tuteur's generated `kits.just` (its justfile imports `.patterns/kits.just`), tuteur
  v0.7.0 with pot 0.15.0 or later writes `.patterns/exports.facts.json`
  ([exports/1](https://github.com/danielnaab/pot/blob/v0.15.2/contracts/exports-1.md)), which lists the kit's
  recipes with `check-kb` as the one that produces `check/1`; grove reads it to name the gate in `check.unrun`. A
  workspace on the kit's own `tools/kit.just` (the seed's justfile) gets no such file.
- A gate run needs pot 0.15.1 or later: every workspace that pins the kit has a nested submodule
  (`.patterns/notebook-kit/.patterns/knowledge-base-kit`), which pot 0.15.0's dispatch clone leaves out, so it
  writes no note (`submodules missing`).

### Changed

- **Kit 1.3** (was 1.2): the commands, their access and the recipes are unchanged; only `check-kb`'s recipe gains
  `produces`.
- The kit's own flake pins pot v0.15.2 (was v0.9.0), and its pot workflow runs pot 0.15.2 through pot-action.
- The seed's `flake.nix`, the kit's own flake and the adoption guide pin tuteur v0.7.0 (was v0.6.1), and the guide
  adds the kit at v4.0.0.

### Upgrading

1. Find out whether the workspace runs the kit under pot: `git grep -n 'danielnaab/pot' -- '*flake.nix'`. With no
   match, skip to step 4.
2. Move pot to 0.15.2 or later first. pot 0.15.0 accepts the kit but writes no gate note here (the nested
   submodule), and before 0.15.2 `tuteur ci check` fails on a machine that never built pot's source (a fresh CI
   runner: `path '/nix/store/…-pot' is not valid`) once the kits declare a recipe. Use `just upgrade pot@v0.15.2`
   (a new 0.y is taken only by name), or set the input to `github:danielnaab/pot/v0.15.2` and run
   `nix flake update pot` at the top, or `nix flake update --flake "path:$PWD/nix/workspace" pot` in the
   subdirectory layout (never from inside `nix/workspace`, which can copy the notes into the store). Commit the
   flake and its lock. A machine whose pot root is older than 0.15.0 refuses the kit when a command runs: move
   that root's pot to 0.15.2 too.
3. Move tuteur to v0.7.0: `just upgrade tuteur@v0.7.0`. In a workspace that uses `kits.just`
   (`grep -n 'kits.just' justfile`), then run `just sync`, which writes `.patterns/exports.facts.json` (the upgrade
   runs the older tuteur's step, which does not); with pot 0.15.0 or later, tuteur v0.7.0's check fails until that
   file is written.
4. Take this version by name: `just upgrade notebook-kit@v4.0.0`, then `just sync`, and commit `.patterns/` (the
   submodule and its README, and `exports.facts.json` where it was written).
5. Optional, with grove 0.15.0 and pot 0.15.2: run `pot dispatch --recipe check-kb --params {}` once, and push the
   notes when grove lists `facts.unpushed`.
6. Done when `just check` passes and, in a workspace that uses `kits.just` under pot,
   `.patterns/exports.facts.json` shows `"produces": "check/1"` for `check-kb`.

## v3.4.0 - 2026-12-24

### Added

- **Working the queue**, a new section of [docs/tasks.md](docs/tasks.md#working-the-queue): a repeatable pass over
  the task queue. **Triage** settles the active tasks whose review or due date has arrived on the evidence their
  records name, re-dates every task it touches, sweeps in-progress and waiting tasks with no `review_on`, and asks
  the rest as one batch of questions with recommendations. **Pick next** proposes at most three tasks to work on.
  The "Requested review" bullet links to it.
- **A third skill, `notebook-triage`** ([skills/notebook-triage/SKILL.md](skills/notebook-triage/SKILL.md)), for
  reviewing due tasks or working the queue. Pick-next stays in `notebook-start`, which now points at
  `just queue --next` and the pick-next rules. A workspace that loads the kit's `skills/` folder (the seed's
  `.pi/settings.json`) gets the new skill with the upgrade.
- **`just queue`** (the tool `nb-queue`, `tools/task-queue.py`; a read-only kit command): lists the arrived tasks from
  `tasks.facts.json` (`surface_on` on or before today). `--next` ranks candidates (arrived due dates, arrived
  reviews, in-progress, unblocked ready, blocked ready), `--sweep` lists in-progress and waiting tasks with no
  `review_on`, `--date YYYY-MM-DD` fixes today, `--json` is for agents. With task paths it lists only those and
  exits 1 if any is still arrived: a triage pass's post-check. It warns when the facts file is stale (the
  post-check refuses one, exit 2), fails (exit 2) when it is missing or unreadable, and skips with `tasks: false`. The tasks/1 contract is unchanged:
  arrival stays the reader's comparison.
- The seed's `AGENTS.md` names the three skills.

### Upgrading

1. Take the release with `just upgrade` (or the weekly upgrade).
2. Check that `just --list` shows `queue` in the `notes` group, and that `just queue` prints `Arrived on
   <today> ...` (or `skipped` with `tasks: false`). A stale warning means `just index` was not run since the last
   task edit: run it and commit the index and `tasks.facts.json`.
3. A workspace whose justfile overrides `kit_run` with a fixed tools path (`.local/tools/bin/{}`) needs the
   tools rebuilt so `nb-queue` is there; one that defines its own `queue` recipe keeps it (it replaces the kit's)
   and should rename it if it means something else.
4. Optional, in the workspace-owned `AGENTS.md`: search for ``Skills `notebook-start` and `notebook-wrap` `` and
   replace it with ``Skills `notebook-start`, `notebook-triage` and `notebook-wrap` ``. A workspace that lists
   skills elsewhere (an agent settings file naming each skill, not the folder) adds
   `.patterns/notebook-kit/skills/notebook-triage`.
5. Optional: a workspace dashboard that lists arrived reviews can link to the triage skill as the place to start a
   pass; nothing in the kit requires one.
6. Done when `just check` passes and `just queue --next` prints candidates (or `no candidates`).

## v3.3.0 - 2026-12-23

### Added

- **`tasks.facts.json`**, a generated file in the tasks folder (`notebook/tasks/tasks.facts.json` unless
  `knowledge-base.yaml` sets `rules.checks.tasks.path`): every task record's metadata as JSON, with the derived
  `active`, `surface_on` and `blockers_open`, under the `tasks/1` contract
  ([contracts/tasks-1.md](contracts/tasks-1.md)). Other programs (a dashboard of tasks whose review or due date has
  arrived, an agent) read it instead of the kit's frontmatter. `just index` writes it from the same parsed records
  the validator reads. It has no timestamp and is sorted, so regenerating an unchanged workspace changes nothing;
  the kit's version in `producer.version` does not count, so a new kit release alone does not make it stale.
  A list field with some invalid entries (`blocked_by: [a valid id, ""]`, or a lone string) keeps its valid strings
  in the file, so a blocked task still shows its blockers; `check-tasks` still reports the record.
- **A new check:** `check-tasks` (so `just check` and the flake's task check) fails when `tasks.facts.json` is
  missing or stale, with `run just index`; `just index --check` reports it too. A workspace with `tasks: false` in
  `notebook-kit.yaml` gets no file and no failure.
- The seed ships an empty `notebook/tasks/tasks.facts.json`; with `tasks: false`, `just index` removes it (and
  `just index --check` reports it as `to remove`). `just index` replaces a symlinked `tasks.facts.json` with the
  file instead of writing through the link.
- `docs/tasks.md`, `docs/layout.md`, `docs/conformance.md` and `docs/adoption.md` describe the file.

### Fixed

- An unquoted impossible date in a task's frontmatter (`due: 2026-02-30`) no longer crashes `just index`: the
  index lists the task, and `check-tasks` reports it as `due must be a YYYY-MM-DD date` instead of unreadable
  frontmatter. The same reading applies to every field of every note's frontmatter: an impossible unquoted date in a text field
  (`description: 2026-02-30`), which used to fail the whole record, is now that text.
- **Titles in indexes:** a note's title is its frontmatter `title` only when that is a non-blank string, else its
  first `# ` heading outside code blocks and HTML comments, else its file name. A blank or non-string `title`
  (`title: [a, b]`) and a `# ` line inside a code fence or comment no longer become the title. An index this
  changes is stale until `just index` (Upgrading step 2).

### Upgrading

1. Take the release with `just upgrade` (or the weekly upgrade).
2. Run `just index`. Unless `notebook-kit.yaml` sets `tasks: false` (then there is no file: skip to step 4), check
   that `tasks.facts.json` appeared in the tasks folder (`notebook/tasks/`, or the folder `rules.checks.tasks.path`
   names).
3. Commit it with the index, and commit it again whenever `just index` changes it: the flake's task check reads
   only files git tracks, so it fails with `missing tasks facts` until the file is added. Do not edit it by hand.
   `check-tasks` reads only `.md` files in the tasks folder, so it is not taken for a task record.
4. Done when `just check` passes.

A workspace with `tasks: false` in `notebook-kit.yaml` has no file to commit: if one is there (a workspace started
from this release's seed has one), `just index` removes it; commit the removal.

## v3.2.3 - 2026-12-11

### Changed

- **tuteur v0.6.1** (was v0.5.0), in the kit's flake and the seed's (`seed/common/flake.nix`): a new workspace
  starts on it, past the weekly `tuteur-upgrade` job's failure whenever tuteur's own pin moved (tuteur v0.6.1's fix).
  tuteur's nixpkgs is unchanged (nixos-26.05), so the kit's tools are too.
- **knowledge-base-kit v3.0.3** (was v3.0.1), the kit's own pattern: its flake and docs only; `tuteur.nix`, the tools
  and the check are unchanged.
- **The adoption guide** names tuteur v0.6.1 and knowledge-base-kit v3.0.3.

### Upgrading

Nothing to change in a workspace: `pattern.nix` is unchanged. A workspace seeded from an earlier release moves its
own tuteur pin with `nix run .#tuteur upgrade graft@v0.6.1` (tuteur's own Upgrading note for v0.6.1).

## v3.2.2 - 2026-12-09

### Changed

- **tuteur v0.5.0** (was v0.3.0), in the kit's flake and the seed's (`seed/common/flake.nix`): a new workspace
  starts on it. The kit's nixpkgs follows tuteur's, so its own flake moves to nixos-26.05 from the end-of-life
  25.05; consumers keep their own nixpkgs as before. 26.05's markdownlint-cli2 (0.21) prints `FILE:LINE error RULE`;
  the hook passes its output through unchanged.
- **The adoption guide's subdirectory workspace** puts the built tools on `PATH` in `.envrc` (`PATH_add
  .local/tools/bin`) instead of `use flake path:nix/workspace`, and names tuteur v0.5.0.

## v3.2.1 - 2026-12-06

### Changed

- **The kit's own repository runs its commands with pot.** Its `flake.nix` takes `inputs.pot`
  (`github:danielnaab/pot/v0.9.0`) and declares the kit's own commands as its repo kit, so tuteur's `mkFlake` builds
  `packages.<system>.pot-kits` (a new flake check builds it too). A new CI workflow, `pot`, runs `check-kb` through
  pot-action on a runner with no Nix, from an export a Nix job builds per commit; it sits beside `docs` and is not
  required yet. In the kit's dev shell the tools are pot's wrappers now: with a pot root on the host they run under
  it, else they run directly with a one-line notice. `nix run .#check-kb` and the other apps are unchanged.
- No consumer reads the kit's `flake.nix`, so a workspace gets nothing new: `pattern.nix` is unchanged.
- The adoption guide adds notebook-kit v3.2.1.

### Upgrading

Nothing to change: take the release with `nix run .#tuteur upgrade` (or the weekly upgrade).

## v3.2.0 - 2026-12-01

### Added

- **`just fix-links FILE...`** (the tool `nb-fix-links`, `tools/fix-links.py`): rewrites Obsidian wikilinks in the
  vault notes given as relative Markdown links, the vault's convention. `[[Name]]`, `[[Name|text]]`,
  `[[Name#Heading]]` and `[[Name#Heading|text]]` link the note whose filename is `Name` (exact, else any case), or
  `wiki/Name.md`, not written yet; `[[@Name]]` links a person in the people folder, then anywhere in the vault,
  or the unwritten `wiki/people/Name.md`. Ambiguous names, embeds (`![[...]]`), and wikilinks in code, comments
  or frontmatter are left and reported. One line per link (`FILE: [[old]] -> [text](href)` or
  `FILE: [[old]] left: REASON`); exit 0 when it ran, 2 on a usage or settings error; `--dry-run` writes nothing;
  a second run changes nothing. Files outside the vault, hidden folders, and `.okfignore` matches are skipped. It
  needs only `python3`'s standard library, so a sync script can run it without Nix:
  `python3 .patterns/notebook-kit/tools/fix-links.py --root . FILE...`.
- **`people`** in `notebook-kit.yaml`: the vault folder of people notes (default `wiki/people`).
- **`check-kb --findings`** prints only the failing findings, one per line and sorted, as the indented lines of the
  default output without their indent (`link_validator: wikilink: notebook/x.md: [[Name]]`): no summaries, no
  notices. **`check-tasks --findings`** prints only the errors, one per line and sorted: no summary, nothing when
  skipped. Exit codes are unchanged. A line is the same for the same files, so a caller can run a check before and
  after a change and fail only on new lines.
- The adoption guide adds notebook-kit v3.2.0.

### Upgrading

Nothing is required: take the release with `just upgrade notebook-kit@v3.2.0`.

- Optional: a script that commits notes typed in Obsidian without the hooks can run fix-links on the changed
  notes first, e.g. `python3 .patterns/notebook-kit/tools/fix-links.py --root . $(git diff --name-only -- notebook)`.
  Done when `just check-kb` reports no `wikilink` lines for them.
- Optional: set `people:` in `notebook-kit.yaml` if people notes live elsewhere than `wiki/people/`.
- A tool that runs `check-kb --findings` or `check-tasks --findings` (a baseline comparison) needs this version.

## v3.1.2 - 2026-12-01

### Fixed

- **The pre-commit hook lints every staged Markdown file, whatever its name.** With git's default
  `core.quotepath`, a name with non-ASCII characters (an em dash, say, as `just names` can give a note) came out
  C-quoted, so markdownlint got a path that does not exist and the file was silently not linted. The hook
  (`tools/hooks/pre-commit`, and the `nb-pre-commit` command) now reads the staged names NUL-separated
  (`git diff -z`, through `xargs -0`), so a name with spaces, non-ASCII characters or a newline is one argument, and
  puts `./` in front of each, since markdownlint-cli2 reads a leading `#` or `!` as a negation even with `--no-globs`.
  Globbing is off while it collects the patterns folder's pathspecs.
- `kit_settings.py` reads the patterns folders from `git grep -z`, so a folder name is never C-quoted.
- The adoption guide adds notebook-kit v3.1.2.

### Upgrading

Nothing to change: the workspace's `.githooks/pre-commit` wrapper runs the kit's hook in place. Take the release with
`just upgrade` (or the weekly upgrade). To check, stage a note whose name has a space or a non-ASCII character and
commit: markdownlint's `Linting: N file(s)` counts every staged Markdown file.

## v3.1.1 - 2026-11-28

### Fixed

- **`tuteur ci check` passes in an empty Nix store**, as on a fresh CI runner. `pattern.nix` read the consumer's
  `notebook-kit.yaml` through `"${consumer}/…"`, which copies a path consumer (the kit's own check of the seed,
  `kit ./seed/common`) to the store first; `nix flake check --no-build` is read-only, so the read failed with
  `path '…-common' is not valid`. It reads `consumer + "/notebook-kit.yaml"` now (or the consumer's `outPath`). A
  workspace's own evaluation is unchanged.
- The adoption guide adds notebook-kit v3.1.1.

### Upgrading

Nothing to change: take the release with `nix run .#tuteur upgrade` (or the weekly upgrade).

## v3.1.0 - 2026-11-27

### Changed

- **The seed keeps its patterns in `.patterns/`**, tuteur's default folder (was graft's `.scions/`): `flake.nix` drops
  `dir = ".scions";`, and the justfile import, `.githooks/pre-commit`, `.pi/settings.json`, `knowledge-base.yaml`
  (imports, `askFirst`), `.markdownlint-cli2.jsonc`, `.gitattributes`, `notebook-kit.yaml`, `AGENTS.md`, `README.md`
  and `docs/conventions.md` name it. The adoption guide adds the kit and knowledge-base-kit with `tuteur add`, no `--dir`.
- **The seed's `AGENTS.md` links `.patterns/README.md`**, the index tuteur writes of what each pinned pattern ships
  and which of its docs to read: "Conventions are the pinned patterns (…): notebook-kit, which extends
  knowledge-base-kit, extended in turn by local conventions, which take precedence."
- The kit's own knowledge-base-kit pin moves to `.patterns/` too (its flake drops `dir`), at v3.0.1; the adoption
  guide adds knowledge-base-kit v3.0.1.
- The kit's tools still find the patterns folder by the marker in its `README.md`, whatever its name (`.patterns/`,
  `.scions/`, or either under a flake in a subdirectory); tests now cover each.

### Upgrading

Optional: a workspace on `.scions/` keeps working unchanged, since nothing in the kit names the folder. To move to
`.patterns/`:

1. `git mv .scions .patterns` (or `git mv nix/workspace/.scions nix/workspace/.patterns` for a flake in a
   subdirectory).
2. In `flake.nix` (or `nix/workspace/flake.nix`), delete `dir = ".scions";`: `.patterns` is tuteur's default.
3. Replace `.scions` with `.patterns` in the files the seed names it in: `justfile` (the `import?`),
   `.githooks/pre-commit`, `.pi/settings.json`, `knowledge-base.yaml` (imports and `askFirst`),
   `.markdownlint-cli2.jsonc`, `.gitattributes`, `notebook-kit.yaml`, `AGENTS.md`, `README.md`,
   `docs/conventions.md`, and any other workspace file:
   `grep -rn '\.scions' --exclude-dir=.git --exclude-dir=.patterns --exclude-dir=notebook .`.
   Optionally link `.patterns/README.md` from `AGENTS.md`, as the seed now does.
4. `just sync` (tuteur rewrites the patterns README and its workflows), then `just check`.
5. Done when the grep above lists nothing (or only records you leave as written) and `just check` passes. Commit the
   move, `.gitmodules`, `flake.nix` and the edits together.

## v3.0.1 - 2026-11-27

### Changed

- **tuteur v0.3.0** in the seed's `flake.nix`, the kit's own flake and the adoption guide (was v0.2.1). tuteur 0.3.0
  drops graft's names; the kit already uses tuteur's. The seed keeps its patterns in `.scions/` (`dir = ".scions";`),
  which tuteur 0.3.0 reads as before.
- **The kit's own pin of knowledge-base-kit is v3.0.0** (was v2.2.2, which ships only `graft.nix`, which tuteur 0.3.0
  doesn't read). Workspaces already pin v3.0.0 beside the kit.

### Upgrading

- Nothing to do: the weekly job takes this patch. A workspace takes tuteur v0.3.0 by its own Upgrading steps
  (`just upgrade graft@v0.3.0`, or `tuteur@v0.3.0` by your input's name).

## v3.0.0 - 2026-11-27

A breaking version: the provider file is `pattern.nix`, tuteur's name for it from v0.2.1, in place of graft's
`graft.nix`, so a workspace needs tuteur v0.2.1 or later. The `just` menu's tuteur names lose graft's, and the old
ones are still read.

### Changed

- **`graft.nix` is now `pattern.nix`**, and its arguments `scion` and `scions` are `pattern` and `patterns`
  ([provider/3](https://github.com/danielnaab/tuteur/blob/v0.2.1/docs/reference/provider.md)). What a workspace
  gets is unchanged: the same tools, apps, Obsidian plugins and task check.
- **`patterns_run`** is how `tools/kit.just` runs tuteur, default `nix run .#tuteur --` (was `graft_run`, default
  `nix run .#graft --`, an app tuteur 0.3.0 drops). A workspace's `graft_run` or `GRAFT_RUN` is still read when it
  sets no `patterns_run` or `PATTERNS_RUN`.
- **`just patterns-check`** is the tuteur check that `just check` runs (was `graft-check`, kept as an alias).
- The seed's `flake.nix`, the kit's own flake and the adoption guide pin tuteur v0.2.1; the guide adds the kit and
  knowledge-base-kit with `--dir` (graft's `--scions` goes in tuteur 0.3.0), at notebook-kit v3.0.0 and
  knowledge-base-kit v3.0.0.

### Upgrading

1. Take tuteur v0.2.1 or later first, in its own commit if you like: `just upgrade` takes it (a patch), or the
   weekly job does. tuteur v0.2.0 and graft read only `tuteur.nix` or `graft.nix`: with this version they would
   leave the kit's tools out.
2. Take this version by name: `just upgrade notebook-kit@v3.0.0`.
3. In the workspace `justfile`, rename `graft_run` to `patterns_run`, and point it at tuteur's app name if it named
   graft's: `nix run path:DIR#graft --` becomes `nix run path:DIR#tuteur --`; `graft` on `PATH` becomes `tuteur`.
   Search: `grep -n 'graft_run\|GRAFT_RUN\|graft-check' justfile .envrc AGENTS.md docs/`. Optional now (the old
   names still work), and needed before tuteur 0.3.0 for a value that names graft's app.
4. Replace `graft-check` with `patterns-check` where the workspace calls it (scripts, CI, docs). Optional: the alias
   stays.
5. Done when `just check` passes and `just --show patterns-check` runs tuteur.

## v2.4.0 - 2026-11-27

### Added

- **`USING.md`:** the kit's guide for workspaces that pin it: what it ships, which doc to read for which task,
  and what the workspace owns. tuteur's patterns README links it (tuteur v0.2.0); a workspace's `AGENTS.md`
  can link that README instead of a pointer into each pattern.

### Upgrading

Nothing to change: `USING.md` is new and nothing reads it but tuteur v0.2.0's patterns README. Once the workspace is
on tuteur v0.2.0, its `AGENTS.md` can link `.patterns/README.md` (or the workspace's patterns folder's README) and
drop pointers into each pattern that the README's list now covers. Done when `just check` passes.

## v2.3.0 - 2026-11-24

Named notes are named by their titles. Obsidian's `[[` autocomplete, quick switcher and link text use the filename
and `aliases`, never `title`, so a wiki page named `pat-lee.md` autocompletes and links as "pat-lee", and a page
renamed in Obsidian leaves its `title` and `# heading` behind. A wiki page is now `wiki/people/Pat Lee.md`, with no
`title` or heading repeating the filename; records and task records keep their dated slugs.

### Added

- **`just names`** (the tool `nb-names`): reports named notes not named by their `title`, or repeating the name in
  `title` or a first `#` heading; `--fix` renames each to its title (the nearest filename when the title holds
  characters a filename can't: `Q3: plan?` becomes `Q3 - plan.md`, keeping `title`), rewriting every link to them
  in one pass, and drops the copies. A link to a note not written yet whose filename is its text slugged
  (`[Pat Lee](pat-lee.md)`, as a migration from wikilinks writes them) is pointed at `Pat%20Lee.md`, so a click
  in Obsidian creates a title-named note. It checks the bundle's `wiki/` unless given paths; a note whose new name is
  taken is reported and left alone; `--rename-only` only renames, for a commit of pure renames;
  `--strict` exits 1 on findings. Link text is not changed.
- `vault.Link.text`: an inline link's text.
- `move.move_many`: several moves in one pass over the repository (`just move` uses it for one), and a rename that
  only changes letter case works on a case-insensitive file system.

### Changed

- **Naming** ([layout](docs/layout.md#naming)): named notes (people, topics, organizations, projects) are named by
  their titles, with spaces and capitals; a `title` is kept only when the filename can't hold the name. Dated
  notes keep descriptive dated slugs and their `title`. An empty note made from an Obsidian link gets its
  frontmatter when next touched. The notes table, links section and conformance table say so.
- **Obsidian** ([obsidian](docs/obsidian.md)): `[[` autocomplete finds notes by filename and `aliases`; the doc had
  said `title`. It covers creating a note from `[[A New Topic]]` and renaming notes in Obsidian.
- **The wiki template** has no `title` and no `# {{title}}` heading: it is inserted into a note already named by
  its title. The seeded templates README, the seed's `AGENTS.md` and the `notebook-wrap` skill say how to name a
  wiki page.

### Upgrading

`just upgrade notebook-kit@v2.3.0`, with Obsidian closed. Then:

1. Copy the kit's `templates/wiki.md` over `notebook/templates/wiki.md` unless the workspace changed it
   (`just check-templates` says which); a changed copy drops its `title: "{{title}}"` line and `# {{title}}`
   heading by hand. Optional, seeded files: the templates README's wiki line and the `AGENTS.md` wiki bullet,
   from `seed/common/`.
2. Run `just names` and read the report. Tools or agents that find wiki notes by a slugged path (a person at
   `wiki/people/<slug>.md`, for instance) must look them up by name first: take their releases that do
   (meeting-kit v0.5.0), or keep their folders out of the run.
3. `just names --fix --rename-only [PATHS]`, then `just index`, and commit the renames on their own; then
   `just names --fix [PATHS]` and `just index` repoint the unwritten links and drop the repeated titles and
   headings, in a second commit. Git then
   records pure renames, which `git log --follow` traces. On a case-insensitive file system (macOS), a rename
   that only changes letter case (`litellm.md` -> `LiteLLM.md`) isn't staged by `git add -A`: stage it with
   `git rm --cached OLD` and `git add NEW`.
4. Search the workspace outside the vault (docs, scripts, other repositories' URLs) for the old paths `just names`
   printed; links there are not rewritten. Obsidian bookmarks to renamed notes need re-adding.
5. Done when `just names --strict` and `just check` pass.

## v2.2.0 - 2026-11-22

For [tuteur](https://github.com/danielnaab/tuteur) 0.1.0, graft's successor. The kit works under both: a workspace
on graft v2.18.0 to v2.22.0 takes this release as it is.

### Changed

- **tuteur 0.1.0:** the kit's own flake and the seed's `flake.nix` pin `github:danielnaab/tuteur/v0.1.0` (was
  graft v2.18.0). The input keeps its name, `graft`, which every tuteur 0.x reads. The seed's text, the README and
  the adoption guide name tuteur; the adoption guide adds the kit with `tuteur add` and links tuteur's
  [move from graft](https://github.com/danielnaab/tuteur/blob/v0.1.0/docs/guides/move-from-graft.md) guide.
- **knowledge-base-kit v2.2.2** in the kit's own scions and the adoption guide (it skips a folder carrying
  tuteur's marker).

### Fixed

- **The scions directory is found by tuteur's marker too:** `tuteur sync` rewrites the scions README with
  `<!-- managed by tuteur: … -->`, and the pre-commit hook, `nb-pre-commit` and `check-obsidian`'s scions lookup
  (`kit_settings.scions_dirs`) knew only graft's. After a move to tuteur, they linted and checked the scions'
  Markdown. Both markers are read.

### Upgrading

On graft v2.x: `graft upgrade notebook-kit@v2.2.0`. Nothing else changes. To move the workspace to tuteur, follow
tuteur's [move from graft](https://github.com/danielnaab/tuteur/blob/v0.1.0/docs/guides/move-from-graft.md) guide
after taking this release, so the hook already reads tuteur's marker when `sync` writes it.

1. Optional, seeded files: in `AGENTS.md`, `nix run .#graft -- try` becomes `nix run .#tuteur -- try` once the
   workspace is on tuteur (graft's name works through tuteur 0.1.x).
2. Done when `just check` passes.

## v2.1.0 - 2026-11-18

For graft v2.18.0's wrapped kit commands: the kit declares pot's kit 1.2, so a workspace on graft v2.18.0 or later
runs each tool under its own sandbox policy.

### Added

- **`kit` in `graft.nix` (kit 1.2):** a command for each tool (`check-kb`, `check-tasks`, `check-templates`,
  `check-obsidian` read the workspace; `nb-index`, `nb-move`, `nb-convert`, `upgrade-obsidian` write it), and
  `nb-pre-commit`, the pre-commit hook command (`hook = "pre-commit"`): markdownlint on the staged Markdown, then
  `check-kb`, each by its store path. None requests anything, so a workspace grants nothing for them.
- **`recipes`:** graft v2.18.0 generates `<scions>/kits.just` from them (`check-kb`, `check-tasks`,
  `check-templates`, `check-obsidian`, `index`, `move`, `upgrade-obsidian`, `convert`).
- **`nb-pre-commit`** in the tools.

### Changed

- **graft v2.18.0:** the kit's own flake, the seed's `flake.nix` and the adoption guide pin graft v2.18.0 (was
  v2.13.1), so a new workspace runs the kit's tools through pot's wrappers.

### Upgrading

A workspace on graft older than v2.17.0 can't read kit 1.2: take graft v2.18.0 first (`nix flake update graft`), and
the root that runs pot on v2.17.0 or later. Then:

1. `graft upgrade notebook-kit@v2.1.0`, then `graft sync`, which writes `<scions>/kits.just` when your justfile
   imports it.
2. In the justfile, import `<scions>/kits.just` after `tools/kit.just` (just keeps the first of two recipes with
   one name, so `kit.just`'s aggregate `check`, `upgrade` and the rest stay; both run the same tools through
   `kit_run`), and remove any recipe of your own with a name `kits.just` uses (`graft check` names a clash). Define
   `tools` as the tools package's root (`kits.just` runs `{{tools}}/bin/<command>`) and point `kit_run` at
   `{{tools}}/bin/{}`, the wrapped tools.
3. Replace `.githooks/pre-commit`'s body with an exec of the wrapper: `exec "<tools>/bin/nb-pre-commit" "$@"`.
4. Done when `graft check` passes, `just check-kb` runs, and a commit runs `nb-pre-commit`.

## v2.0.1 - 2026-11-14

### Fixed

- Pins graft v2.13.1 (the kit's flake, the seed's `flake.nix`, and the adoption guide): graft v2.13.0 can't be a
  flake input. The kit's `flake.lock` had still locked graft v2.12.0 and a knowledge-base-kit input; it now
  locks graft v2.13.1 only.

## v2.0.0 - 2026-11-13

For [graft](https://github.com/danielnaab/graft) v2.13.0, which grafts each repository as a git submodule at a
release tag and lets it wire itself into the workspace's flake. The kit's Nix arguments become a settings file.

### Changed

- **`graft.nix` replaces `nix/workspace.nix`** (removed). A workspace that grafts the kit (and knowledge-base-kit,
  which it requires) gets, with no code in its `flake.nix`: the tools in `packages.<system>.tools` and the dev
  shell, an app per tool, `packages.<system>.obsidian-plugins`, and the task check, now
  `checks.<system>.notebook-kit-tasks`.
- **Settings move to `notebook-kit.yaml`** at the workspace's top, read when a tool runs
  ([workspace settings](docs/adoption.md#workspace-settings)): `obsidian` (was the `obsidian` argument),
  `tasks: false` (was `withTasks = false`). The task check runs when the flake's source has a `notebook-kit.yaml`,
  so a flake in a subdirectory gets none (as with `flakeDir` before). `extraPackages` is gone: graft's
  `perSystem` adds the workspace's own tools. `flakeDir` and `systems` are gone: graft derives both.
- **Tools renamed** so they cannot shadow other commands on `PATH`: `index` → `nb-index`, `move` → `nb-move`,
  `convert` → `nb-convert` (apps and `bin/` alike). The `just` recipes keep their names (`just index`, `just move`,
  `just convert`).
- **The kit is found by graft's marker README**, not at a fixed `.scions/`: the pre-commit hook leaves out the
  scions directory wherever it is, and `upgrade-obsidian` reads the old seed from the kit's submodule at the release
  the base ref records (and still from a copied scion, for the upgrade from v1.x).
- **The identity snippet's header** names `notebook-kit.yaml`. `upgrade-obsidian` re-renders `vault-identity.css`
  once and still recognizes the old header.
- **The dev shell** is graft's default: the tools package (every kit tool, `just`, `markdownlint-cli2`). It no
  longer adds git, ripgrep and Python.
- **Seed:** `flake.nix` names no provider (`inputs.self.submodules = true`, graft v2.13.0, `dir = ".scions"`);
  `justfile` imports the menu with `import?`, so a fresh clone lists its own recipes before its scions are filled;
  a seeded `notebook-kit.yaml`; the hook wrapper says to run `git submodule update --init` when the kit is missing;
  AGENTS.md's scions rule.
- The kit's own `.scions/knowledge-base-kit` is a git submodule (v2.2.0), and its flake takes its tools from
  `graft.nix`.

### Upgrading

This release needs graft v2.13.0 and knowledge-base-kit grafted beside the kit. Do it in the same change as graft's
own v2.13.0 **Upgrading** steps (graft's CHANGELOG.md), which turn the copied scions into git submodules. Coming
from a release before v1.4.0, apply the Upgrading steps of every release you skip as well (below), oldest first.

1. On a branch, follow graft v2.13.0's Upgrading steps. Graft the kit at this release and the checker beside it,
   into the scions directory your justfile imports from (`.scions` at the top; for a flake in a subdirectory,
   under it, e.g. `--scions nix/agent-tools/.scions`):
   `nix run github:danielnaab/graft/v2.13.0 -- add --scions .scions https://github.com/danielnaab/knowledge-base-kit@v2.2.0`
   and `… add https://github.com/danielnaab/notebook-kit@v2.0.0`.
2. In `flake.nix`, delete the `knowledge-base-kit` and `notebook-kit` inputs and the
   `import "${inputs.notebook-kit}/nix/workspace.nix" { … }` call; delete `outputs = workspace` (or the `workspace //`
   in it). Move each argument it had:
   - `obsidian = { settings."app.json".openBehavior = "file"; identity = { label = "A"; accent = { light = "#155fc8"; dark = "#6ea8f5"; }; stripe = [ "#155fc8" "#cf4a02" ]; }; };`
     becomes, in `notebook-kit.yaml` at the repository's top:

     ```yaml
     obsidian:
       settings:
         app.json:
           openBehavior: file
       identity:
         label: A
         accent: { light: "#155fc8", dark: "#6ea8f5" }
         stripe: ["#155fc8", "#cf4a02"]
     ```

   - `withTasks = false;` becomes `tasks: false` in `notebook-kit.yaml`.
   - `extraPackages = pkgs: [ pkgs.uv bun ];` becomes mkFlake's
     `perSystem = { pkgs, ... }: { tools = { inherit (pkgs) uv; bun = …; }; };` (one name per package).
   - `flakeDir` and `systems`: delete them.
3. Create `notebook-kit.yaml` if step 2 did not (copy `.scions/notebook-kit/seed/common/notebook-kit.yaml`): without
   it the flake has no task check. Add `notebook-kit.yaml` to `knowledge-base.yaml`'s `askFirst` list if you keep one.
4. In the `justfile`, make the import optional and point it at the scion: `import? ".scions/notebook-kit/tools/kit.just"`
   (or `import? "nix/agent-tools/.scions/notebook-kit/tools/kit.just"`). `import?` keeps `just` working while the
   scion is empty only if no recipe of the workspace lists an imported recipe as a dependency: with
   `check-local: meeting-check` (or any kit recipe), `just` rejects the whole file ("unknown dependency"). Call it
   from the body instead:

   ```just
   check-local: typecheck   # the workspace's own recipes may stay dependencies
       @{{just_executable()}} --justfile {{quote(justfile())}} meeting-check
   ```
5. If anything runs the kit's tools by name outside `just` (`nix run .#index`, `.local/tools/bin/move`, scripts,
   agent instructions): `index` → `nb-index`, `move` → `nb-move`, `convert` → `nb-convert`. `just index`,
   `just move` and `just convert` are unchanged; a `kit_run` template (`"{}"`, `".local/tools/bin/{}"`) needs no change.
6. Point `.githooks/pre-commit`, `.pi/settings.json` (`skills`), `knowledge-base.yaml` (each `imports[].path`) and
   links at the kit's scion if its path changed;
   the seed's wrapper (`.scions/notebook-kit/seed/common/.githooks/pre-commit`) also says what to do when the
   scion is empty. In `knowledge-base.yaml`, move the scions directory from `rules.writes.deny` to the front of
   `askFirst` (`.scions/**`, or e.g. `nix/agent-tools/.scions/**`): a scion is a real clone now, and an edit there
   is a provider fix a person approves. Replace AGENTS.md's "Never edit `.scions/`; it is graft output" with the
   seed's scions rule (ask before editing a scion), and change any agent-tool rule that denies edits there to ask
   (Claude Code: `permissions.ask`).
7. If your dev shell relied on git, ripgrep or Python from the kit, add them with `perSystem`
   (`devShells.default = pkgs.mkShell { packages = [ … ]; }`, plus the tools package if you want it there).
8. With Obsidian closed: `just upgrade-obsidian`. A workspace with an `identity` gets `vault-identity.css`
   re-rendered (its header now names `notebook-kit.yaml`); commit it.
9. Verify: `just check`, `nix flake check` (`nix flake check path:DIR` for a flake in a subdirectory),
   `nix build .#tools` lists `nb-index`. Commit the scions, `flake.nix`, `flake.lock`, `notebook-kit.yaml` and
   the rest together.

## v1.4.0 - 2026-11-13

### Added

- `harness_sessions` frontmatter on session records: a list of `{ harness, id, host }` naming each agent-harness
  session (one agent conversation and its transcript) that worked on the record, so a later, deeper review can find
  the original transcript. One record may span several harness sessions; each appends itself. The id comes from the
  harness (Claude Code: `$CLAUDE_CODE_SESSION_ID`, which is also the transcript's filename); when a harness exposes
  none, the entry is omitted. Documented in [layout](docs/layout.md#notes) and
  [workflow](docs/workflow.md#sessions-and-closure); `notebook-wrap` records it; the session template carries an
  empty list.

### Upgrading

1. `just upgrade notebook-kit@v1.4.0`.
2. Add `harness_sessions: []` after `description` in the workspace's `session.md` template (and the comment from
   the kit's `templates/session.md`, if the workspace keeps the template comments). `just check-templates` then
   lists `session.md` as same, unless the workspace has adapted it.
3. Existing session records need no change. Optionally, while a harness session is still known (for example the
   session that is open now), add it to the record it worked on.
4. If the workspace's agents can look sessions up by id (a transcript store or search server), say so in its own
   conventions; the kit names no service.

## v1.3.1 - 2026-11-13

### Changed

- The kit and its seed pin graft v2.12.0 (was v2.11.0). New workspaces start on it.

### Upgrading

- A workspace on an earlier graft: run `just upgrade graft`, then commit `nix/agent-tools/flake.nix`,
  `nix/agent-tools/flake.lock`, `.scions/README.md` (its commands are now quoted for zsh) and the two refreshed
  `.forgejo/workflows/graft-*.yaml`. The weekly upgrade onto graft v2.12.0 opens no pull request, because graft's
  workflows change: read graft's CHANGELOG Upgrading section first. Done when `just check` passes.

## v1.3.0 - 2026-11-12

### Changed

- The seed's Obsidian settings put new notes in `wiki/` (`app.json`: `newFileLocation: folder`,
  `newFileFolderPath: wiki`). Obsidian's default was the vault's top folder, so a note made from the file menu or by
  clicking a link to a note that does not exist yet landed beside `index.md`, outside the kit's layout. Daily notes
  keep their own folder (`daily-notes.json`).

### Upgrading

1. `just upgrade notebook-kit@v1.3.0`.
2. Quit Obsidian, then `just upgrade-obsidian --dry-run`: it should list `app.json` with the two new keys and
   nothing else. Run `just upgrade-obsidian`.
3. `just check-obsidian --strict` lists `app.json` as same (or as declared, if the workspace declares its own
   `newFileFolderPath`).
4. Move any notes Obsidian already made at the vault's top into `wiki/` with `just move`, which rewrites links to
   them. This lists the candidates:
   `git ls-files notebook | grep -E '^notebook/[^/]+\.md$' | grep -v '^notebook/index.md$'`
5. Reopen the vault; Settings → Files and links → "Default location for new notes" reads "In the folder specified
   below", `wiki`.

## v1.2.0 - 2026-11-12

### Added

- `## Notes` before Activity in the daily template, reserved for human-input narrative. Activity remains
  agent-maintained; section ownership does not restrict the owner's ability to edit any part of a note.
- Daily-note ownership and contextual-review guidance in the workflow and start/wrap skills. Agents preserve
  human wording and edits, distinguish actors and proposals, and suggest canonical updates from relevant Notes
  without treating tentative thoughts as tasks or authorization. No background review or new automation.
- A seed-workspace regression test for the empty Notes section and daily heading order.

### Upgrading

1. `just upgrade notebook-kit@v1.2.0`. No tools, Obsidian settings, or plugin pins change.
2. Add `## Notes` before `## Activity` in `notebook/templates/daily.md`, preserving any local template content.
   For an uncustomized template, copy `.scions/notebook-kit/templates/daily.md` over the workspace copy.
3. Update the daily-note description in `notebook/templates/README.md` if the workspace keeps the seeded description.
   Point local ownership/review guidance at the kit's [daily-note rules](docs/workflow.md#daily-notes) instead of copying them.
4. Use Notes in new daily notes. The current day's note may gain the empty heading while preserving all entries;
   leave historical notes unchanged and do not infer or relabel their authorship.
5. Run `just check` and `just check-templates --strict`. The daily template should match the kit unless
   deliberately customized. Commit the pin, lock, generated scions, template, and applicable consumer changes together.

## v1.1.1 - 2026-11-12

### Changed

- The seed pins graft v2.11.0 and knowledge-base-kit v2.1.0, as the kit itself now does. graft v2.11.0 keeps a
  workspace's own `branches:` line in graft-check.yaml and rewrites its docs; knowledge-base-kit v2.1.0 revises
  its style, linking and lifecycle policies. No change to the kit's tools.

### Upgrading

1. `just upgrade`. A workspace seeded earlier keeps its own pins; `just upgrade` (or the weekly upgrade PR)
   moves graft and knowledge-base-kit within their major versions.

## v1.1.0 - 2026-11-11

### Added

- Optional `obsidian.identity.label`: a non-clickable badge before the desktop status-bar items, visible with
  collapsed sidebars. Labels are escaped, limited to one printable line, and truncated rather than covering controls.
- `obsidian.identity.accent` accepts `{ light = "#3366cc"; dark = "#99bbff"; }` as well as the existing single
  CSS color. The rendered snippet switches accent HSL/base/hover variables with Obsidian's theme, including system
  changes. Hover darkens in light mode and lightens in dark mode; contrasting control text is selected automatically.
  The stripe and badge use the light color consistently, which is also the static appearance fallback.
- Regression tests for compatibility, declaration validation/escaping, theme states and sample contrast,
  dry-run/idempotence, drift detection, and changing/removing the label or variants.

### Upgrading

1. `just upgrade notebook-kit@v1.1.0`. Existing single-color declarations and the seeded settings are unchanged;
   no plugin pins move. A single-color identity without a label renders exactly the same CSS as before.
2. Optionally add `label = "Workspace A";` and/or replace the accent string with
   `accent = { light = "#3366cc"; dark = "#99bbff"; };` in the flake's `obsidian.identity` declaration. Both variants
   must be six-digit hex colors; keep an explicit `stripe` if its colors should differ from the light accent.
3. Quit Obsidian, then `just upgrade-obsidian --dry-run` and `just upgrade-obsidian`. Do not hand-edit the generated
   snippet; removing a label or switching back to one accent regenerates it, and removing identity removes it.
4. `just check` and `just check-obsidian --strict`, then reopen the vault and inspect both light and dark modes,
   with sidebars collapsed, including links/hover/focus/controls and actual background contrast. The badge needs
   the desktop status bar visible; CSS text is not a semantic screen-reader label. Custom themes may override it.
5. Commit the flake, lock, scions and settings/snippet together. Nothing changes in workspaces that declare no identity.

## v1.0.0 - 2026-11-11

**Renamed:** notebook-conventions is now **notebook-kit**: something a workspace takes on and keeps upgrading
(tools, skills, structure, and the rules they enforce). It also takes the conventions and the checker from one
repo, [knowledge-base-kit](https://github.com/danielnaab/knowledge-base-kit) v2.0.0 (formerly meta-knowledge-base
and knowledge-base-integrity). The tools and layout are otherwise unchanged; the major version marks the input
rename every workspace has to make.

### Changed

- Every reference to the kit's own name and scion path: `.scions/notebook-kit/`, the `notebook-kit` flake input,
  `import ".scions/notebook-kit/tools/kit.just"`, skill paths, hooks, docs, and the seed.
- `nix/workspace.nix` reads the checker from the `knowledge-base-kit` input (`${inputs.knowledge-base-kit}/src`);
  the `knowledge-base-integrity` input is gone. One input per repo: a second one for the same repo (a `git+https`
  one, say) shares Nix's fetch cache with the first, and one of them gets the wrong tree.
- The seed's `knowledge-base.yaml`: `apiVersion: kb/v1`, imports `.scions/knowledge-base-kit`,
  `precedence: domain-over-imports`. Links to the conventions point at knowledge-base-kit v2.0.0.
- `upgrade-obsidian` also finds the previous seed under `.scions/notebook-conventions/`, so the upgrade that renames
  the scion still merges Obsidian settings against the right base.

### Upgrading

From v0.6.0 or v0.7.0 (take v0.7.0's step too if coming from v0.6.0). In the workspace's flake (`flake.nix`, or the
one in a subdirectory such as `nix/workspace/` or `nix/agent-tools/`):

1. Inputs: replace `notebook-conventions` with
   `notebook-kit = { url = "github:danielnaab/notebook-kit/v1.0.0"; flake = false; };`, and replace both
   `meta-knowledge-base` and `knowledge-base-integrity` with
   `knowledge-base-kit = { url = "github:danielnaab/knowledge-base-kit/v2.0.0"; flake = false; };`.
2. In `outputs`: `import "${inputs.notebook-kit}/nix/workspace.nix"`, and delete `scions = [ ... ]` (every
   `flake = false` input is now a scion), or drop the two old names from it if it lists others to leave out.
3. Re-graft with Nix directly, since the justfile still imports the old path: `nix run .#graft`, or
   `nix run path:$PWD/nix/<dir>#graft` for a flake in a subdirectory. `.scions/notebook-conventions/` and
   `.scions/meta-knowledge-base/` become `.scions/notebook-kit/` and `.scions/knowledge-base-kit/`.
4. `justfile`: `import ".scions/notebook-kit/tools/kit.just"`.
5. Replace `notebook-conventions` with `notebook-kit`, and `.scions/meta-knowledge-base/` with
   `.scions/knowledge-base-kit/`, in the workspace's own files: AGENTS.md, README, docs, `.pi/settings.json` and
   `.githooks/pre-commit` (a missed hook path breaks every commit). This lists them, hidden files included:
   `rg -l --hidden 'notebook-conventions|meta-knowledge-base' --glob '!.scions' --glob '!.git' --glob '!notebook/**'`.
   Leave dated records and logs as written; only links break, and the check in step 7 finds any.
6. `knowledge-base.yaml`: `apiVersion: kb/v1`; the import paths from step 5; `precedence: domain-over-imports`.
7. `just upgrade-obsidian` (it re-renders `vault-identity.css`, whose header now names notebook-kit), then
   `just check`. Commit the flake, `flake.lock`, `.scions/` and the edits together.

## v0.7.0 - 2026-11-11

The daily note template carries no guidance comments, so they stop showing in every note and in the app. The rules
for each section live in the [workflow](docs/workflow.md#daily-notes), where agents read them.

### Changed

- `templates/daily.md`: the HTML comments under `## Activity`, `## Lookups` and `## Agent sessions` are removed;
  the sections themselves are unchanged.

### Upgrading

1. `just upgrade notebook-conventions@v0.7.0`.
2. In `notebook/templates/daily.md`, delete the three `<!-- ... -->` comment blocks, or copy the file from
   `.scions/notebook-conventions/templates/daily.md`. Existing daily notes are records; leave them alone.
   Done when `just check-templates` reports `daily.md` as the same as the kit's copy.

## v0.6.0 - 2026-11-10

A workspace declares its deliberate Obsidian deviations in its flake, so workspaces share the seeded settings
and differ only where they say so, including a visual identity that tells vaults apart.

### Added

- `obsidian` argument to `nix/workspace.nix`: `settings` (settings file -> keys overlaid on the seed) and
  `identity` (`accent`, and `stripe`, the colors of a band across the top of the window)
  ([declared deviations](docs/obsidian.md#declared-deviations)). It reaches `check-obsidian` and
  `upgrade-obsidian` as `$OBSIDIAN_WORKSPACE`.
- `upgrade-obsidian` applies the declarations after the merge (`declare` lines), and renders the
  `vault-identity` CSS snippet from `identity`, or removes it when `identity` is gone.

### Changed

- `check-obsidian` compares the vault with the seed plus the declarations, and checks the identity snippet. A file
  that matches is `same (declared: ...)`; `--strict` now fails only on undeclared drift.

### Upgrading

1. `just upgrade notebook-conventions@v0.6.0`. Nothing changes until the workspace declares something.
2. Run `just check-obsidian`. For each `changed` file, decide: a deliberate choice goes into `obsidian.settings`
   in the flake's `nix/workspace.nix` call (copy the vault's value); anything else is drift to undo by copying
   the seed's value from `.scions/notebook-conventions/seed/common/notebook/.obsidian/`.
3. Optionally add `obsidian.identity = { accent = "<color>"; };` to tell this vault apart from others.
4. Rebuild the tools (`kit_run`), quit Obsidian, run `just upgrade-obsidian`, and commit the flake and
   `notebook/.obsidian/`, including `snippets/vault-identity.css` if an identity is declared. Done when
   `just check-obsidian --strict` exits 0.

## v0.5.0 - 2026-11-09

The seed carries Obsidian's appearance settings, so every workspace gets the same look through `just upgrade`.

### Added

- `seed/common/notebook/.obsidian/appearance.json`: base theme follows the system, default CSS theme and fonts,
  base font size 20, no translucency, ribbon shown ([shared settings](docs/obsidian.md#shared-settings)).

### Upgrading

1. `just upgrade notebook-conventions@v0.5.0`, with Obsidian closed. Its `upgrade-obsidian` step creates
   `notebook/.obsidian/appearance.json`, or, where Obsidian already wrote one, adds the kit's keys and keeps the
   vault's own values, listing each as `kept   appearance.json: local value for <key>`.
   With Obsidian open, quit it and run `just upgrade-obsidian`.
2. A kept value is a local choice. To take the kit's instead, copy it from
   `.scions/notebook-conventions/seed/common/notebook/.obsidian/appearance.json`.
3. Commit `notebook/.obsidian/appearance.json` with the upgrade. Done when `just check-obsidian` lists
   `appearance.json` as same, or changed only in keys the workspace chose to keep.

## v0.4.0 - 2026-11-09

The kit installs its pinned Obsidian community plugins, so a release that adds a plugin or moves a pin reaches
every workspace through `just upgrade`, with the settings, instead of by hand in each vault.

### Added

- `packages.<system>.obsidian-plugins` in `nix/workspace.nix`: each pinned release asset from
  `docs/obsidian-plugins.json`, downloaded and checked against its SHA-256, as `<id>/<asset>`.
- `upgrade-obsidian` installs the pinned plugins the vault's `community-plugins.json` lists, after merging the
  settings: a plugin missing or not matching its pin gets `main.js`, `manifest.json`, and `styles.css`; its
  `data.json` is left alone. It checks each asset against the pin before copying. `--no-plugins` merges settings
  only. Run without the kit's Nix wiring, it lists the plugins to install and installs none.

### Changed

- `just upgrade` runs `just upgrade-obsidian` after graft, in a fresh `just` so a workspace whose `kit_run` names
  a built tools path gets the new pin's tools. If Obsidian is open it does not run, and `just upgrade` says so.
- A workspace opts out of a kit plugin by removing it from `community-plugins.json`; later upgrades keep the
  removal and install nothing for it.
- [Obsidian](docs/obsidian.md#community-plugins) and [adoption](docs/adoption.md): installing the plugins is
  `just upgrade-obsidian`, on each clone and each upgrade; the hand-download steps are gone. Obsidian's
  one-time trust prompt per vault and device is unchanged.

### Upgrading

1. `just upgrade notebook-conventions@v0.4.0`, with Obsidian closed. It runs `upgrade-obsidian`, which installs
   the plugins: look for `install   plugin <id> <version>` lines. With Obsidian open, quit it and run
   `just upgrade-obsidian`.
2. A workspace whose `kit_run` runs the tools some other way than the kit's Nix wiring (the default `nix run`,
   or the `tools` package from `nix/workspace.nix`) sees `by hand: plugin ...` lines instead; point `kit_run` at
   the kit's tools.
3. A workspace whose boundaries rule out a kit plugin: remove its id from
   `notebook/.obsidian/community-plugins.json` before step 1.
4. Done when `just check-obsidian` shows each enabled plugin as `matches the pinned release`. Open the vault and
   accept Obsidian's prompt to trust its plugins. Plugin code stays ignored by git; there is nothing new to
   commit for it. On each other clone, run `just upgrade-obsidian` once after pulling.

## v0.3.1 - 2026-11-09

Fixes found while upgrading a workspace to v0.3.0.

### Fixed

- `upgrade-obsidian` works out its plan first and refuses to run while Obsidian is open only if it would write
  something (a merge, a created file, a `.gitignore` line). With nothing to write it reports and exits 0.
  `--dry-run` and `--allow-running` are unchanged.
- The store probe in [adoption](docs/adoption.md#a-workspace-whose-content-must-not-enter-the-nix-store) runs
  `xargs -0 -r`: without `-r`, when no store path was new, `grep -r` searched the current directory and reported
  the workspace's own note.
- The probe's control is `nix flake prefetch --json "git+file://$PWD?dir=nix/workspace"`. The old control,
  `nix flake metadata`, does not copy the source on Nix with lazy trees, so it proved nothing.

### Changed

- The probe is run in a throwaway workspace with synthetic content, never a copy of real notes, since the control
  copies the repository into the store; `nix store delete` removes the copy. `nix flake prefetch --json
  path:nix/workspace` is documented as a direct check: its store path holds only `flake.nix` and `flake.lock`.
- Adoption: a `git+file:` or plain-path reference *can* copy the whole repository (on lazy-tree Nix, only when
  the source is needed); the advice to name the flake as `path:nix/workspace` is unchanged.
- Seed `flake.nix` pins notebook-conventions v0.3.1.

### Upgrading

From v0.3.0. Nothing in the workspace's own files changes: `just upgrade notebook-conventions@v0.3.1`, then
`just check`, and commit the flake's `flake.nix` and `flake.lock` with `.scions/`. To tell it is done,
`grep -rn 'notebook-conventions/v0.3.1' flake.nix nix/workspace/flake.nix 2>/dev/null` names the new pin. If the
workspace keeps a note or script with the old probe (`xargs -0 grep`, or `nix flake metadata` as the control),
change it as the adoption guide now says, and run the control only in a throwaway workspace.

## v0.3.0 - 2026-11-07

A `just` operations menu, read in place from the scion: `just` lists every operation a workspace has, grouped,
and recipes pass flags through without Nix's `--`.

### Added

- `tools/kit.just`, imported by the workspace's `justfile`. Groups: `check` (`check`, `check-kb`, `check-tasks`,
  `check-templates`, `check-obsidian`), `notes` (`index`, `move`), `deps` (`outdated`, `changelog`, `upgrade`,
  `migrate`, `sync`), and `migrations` (`upgrade-obsidian`, `convert`). `just check` runs check-kb, check-tasks,
  `index --check`, and check-obsidian, then the workspace's `check-local`. `just upgrade` prints the next steps.
  `just changelog` needs a graft that has the `changelog` command.
- Two variables decide how recipes run tools: `kit_run` (default `nix run .#{} --`, `{}` is the tool) and
  `graft_run` (default `nix run .#graft --`). A workspace sets them in its `justfile`, or per shell with `KIT_RUN`
  and `GRAFT_RUN` ([override how tools run](docs/adoption.md#override-how-tools-run)).
- `packages.<system>.tools` in `nix/workspace.nix`: every kit tool, `just`, and `markdownlint-cli2` in one
  `bin/`, for workspaces that run the tools without evaluating their own flake
  ([run the tools without the root flake](docs/adoption.md#run-the-tools-without-the-root-flake)).
- Seed: `justfile`, which imports the menu, lists it as the default recipe, and shows where overrides and local
  recipes go.
- `just graft-check`: graft's `check` (`.scions/` as git would commit it, and graft's workflows, against the pins).
  `just check` runs it first. Needs graft v2.7.0 or later, as `just changelog` does.
- A workspace whose content must not enter the Nix store: its one flake in a subdirectory (`nix/workspace`), run
  as a `path:` flake, with graft v2.7.0's `flakeDir`
  ([adoption](docs/adoption.md#a-workspace-whose-content-must-not-enter-the-nix-store)). `nix/workspace.nix`
  takes the same `flakeDir`; when it is not `.`, there is no task check, whose source would hold no notes, and
  `just check` is the check.

### Changed

- The dev shell has `just` and the kit's tools on `PATH` (the `tools` package).
- The pre-commit hook runs `just check-kb` when the workspace has a `justfile` and `just` is on `PATH`, so it
  follows the workspace's `kit_run`; otherwise `nix run .#check-kb` as before. It falls back to Nix
  (`nix develop`, `nix run .#check-kb`) only when `flake.nix` is at the top, and otherwise says to put the tools on
  `PATH`.
- "Run the tools without the root flake" no longer suggests a second tools flake: one flake in a subdirectory
  serves graft and the tools.
- `nix/workspace.nix`'s `extraPackages` go into the `tools` package as well as the dev shell, so a workspace's
  own tools come from the same flake.
- Docs, skills, the seed, and tool messages name `just` recipes (`just index`, `just move OLD NEW`,
  `just check`) instead of `nix run .#…` forms, which still work underneath.
- Seed `knowledge-base.yaml`: `justfile` is ask-first.

### Upgrading

From v0.2.2. Work on a branch with a clean tree.

1. Upgrade graft to v2.7.0 or later first (`nix run .#graft upgrade graft@v2.7.0`, then its Upgrading steps):
   `just check` runs `graft check` and `just changelog` runs `graft changelog`, which earlier graft lacks. Then
   `nix run .#graft upgrade notebook-conventions@v0.3.0` (the last time in this form).
2. Copy the seed's justfile: `cp -n .scions/notebook-conventions/seed/common/justfile justfile` and
   `git add justfile`. If the workspace already has a `justfile`, add the seed's two `set` lines, its `import`,
   and its `default` recipe at the top instead, and rename any local recipe whose name collides with a kit
   recipe unless it is meant to replace it.
3. Get `just`: with direnv, reload the dev shell (`direnv reload`), which now has it; otherwise install it, or use
   `nix shell nixpkgs#just`.
4. If the workspace does not run the tools through its root flake, set `kit_run` (and `graft_run` if graft runs
   another way) in the `justfile`, below the import. A hand-kept bin directory of kit tools can be replaced by
   the `tools` package from a flake that imports the kit's wiring.
5. If the workspace has its own checks (scripts, a lint step), define `check-local` in the `justfile` to run them
   from `just check`.
6. Replace `nix run .#` forms in the workspace's own files (not `.scions/`):
   `grep -rn 'nix run \.#' --exclude-dir=.scions --exclude-dir=.git .`. `nix run .#TOOL -- ARGS` becomes
   `just TOOL ARGS`; `nix run .#graft outdated|upgrade|migrate` becomes `just outdated|upgrade|migrate`;
   `nix run .#graft` becomes `just sync`. In `AGENTS.md`, compare with the seed's, which says to run `just` to list
   operations and to verify with `just check`. Keep the first `nix run .#graft` in bootstrap instructions: the
   menu lives in `.scions/`.
7. In `knowledge-base.yaml` (ask first), add `justfile` to `rules.writes.askFirst`.
8. Optional: to keep the workspace's content out of the Nix store, move to the subdirectory layout
   ([adoption](docs/adoption.md#a-workspace-whose-content-must-not-enter-the-nix-store)): `git mv flake.nix
   flake.lock nix/workspace/`; add `flakeDir = "nix/workspace";` to the `mkFlake` call and to the
   `nix/workspace.nix` import's arguments; set `kit_run` and `graft_run` in the `justfile` to
   `nix run path:nix/workspace#…`; change `.envrc` to `use flake path:nix/workspace`; `nix flake lock
   "path:$PWD/nix/workspace"`, `just sync`, and commit. A workspace that built its tools from a second flake
   (for example `nix/tools/`) deletes it and points whatever ran those tools at the one flake. Replace
   `nix run .#`, `nix develop`, and `nix flake check` in the workspace's own files with `just` recipes or
   `path:nix/workspace` forms.

Done when `just` lists the `check`, `deps`, `migrations`, and `notes` groups, `just check` passes (it now
includes `graft-check`), and a commit that stages Markdown runs the hook.

## v0.2.2 - 2026-11-07

### Added

- `nix run .#upgrade-obsidian` applies a release's seeded Obsidian settings to the vault. For each seeded file it
  merges the old seed (in the scion at `--base`, default `HEAD`), the new seed, and the vault's copy: kit changes
  apply where the vault kept the old value, and local changes are kept and reported. It creates missing files and
  adds the seed's `.gitignore` exceptions for plugin settings. It does not install plugins; `--dry-run` writes
  nothing. It refuses to write while Obsidian is running.
- `check-obsidian` and `upgrade-obsidian` report a `.obsidian/` at the repository root. Obsidian creates one,
  with default settings, when it still opens the vault from before the v0.2 move. That is why a vault there has no
  community plugins and none of the shortcuts ([Obsidian](docs/obsidian.md#moving-the-vault)).

### Changed

- `convert` says to remove the old root vault from Obsidian's list, not only to open `notebook/`.

### Upgrading

From v0.2.1, nothing changes in the workspace's files.

1. `nix run .#graft upgrade notebook-conventions@v0.2.2`.
2. If the workspace has not applied v0.2.1's Obsidian settings yet, quit Obsidian and run
   `nix run .#upgrade-obsidian` instead of v0.2.1's steps 2 and 3. Read its `kept` and `by hand:` lines.
3. If either tool reports a `.obsidian/` at the repository root, open `notebook/` as the vault, remove the old
   vault from Obsidian's list, and delete that folder.

Done when `nix run .#check-obsidian` reports no stale folder and every `changed` file is a deliberate local choice.

## v0.2.1 - 2026-11-07

The seed carries the full set of shared Obsidian preferences, and a check reports where a vault has drifted
from them.

### Added

- **Shortcuts** (`notebook/.obsidian/hotkeys.json`): `Mod-P` opens Quick Switcher++ file mode and `Mod-Shift-P` its
  command mode, with no shortcut left on the stock command palette. `Mod-Shift-F` opens vault-wide Search, and the
  stock quick switcher keeps `Mod-O`.
- **Plugins:** Advanced Tables (`table-editor-obsidian`) and Quick Switcher++ (`darlal-switcher-plus`) join
  Calendar and Linter in `community-plugins.json`. Advanced Tables' `data.json` is seeded, and `.gitignore`
  tracks both plugins' `data.json`.
- **Plugin pins:** [`docs/obsidian-plugins.json`](docs/obsidian-plugins.json) records the reviewed release of
  each of the four plugins: version, source commit, minimum Obsidian version, and release-asset SHA-256 hashes.
  The workspace reads it in place.
- **Layout preset** (`notebook/.obsidian/layout-preset.json`): Calendar above Search in the right sidebar, with no
  open files. Apply it by hand with the vault closed ([Obsidian](docs/obsidian.md#layout-preset)).
- `nix run .#check-obsidian` compares the vault's shared settings with the seed's (as JSON, so Obsidian's
  reformatting is not drift) and shows each pinned plugin's installed state. `--strict` exits 1 on changed or
  missing settings.

### Upgrading

From v0.2.0; the steps change seeded files only.

1. `nix run .#graft upgrade notebook-conventions@v0.2.1`.
2. `nix run .#check-obsidian` lists the seeded settings as same, changed, or missing. For each `missing` file,
   copy it from `.scions/notebook-conventions/seed/common/notebook/.obsidian/`. For `changed` files, merge the
   kit's entries if the workspace wants them: `community-plugins.json` gains the two plugins, and
   `hotkeys.json` is new. Close Obsidian first, because it overwrites these files while running.
3. In `.gitignore`, add the exceptions for `table-editor-obsidian` and `darlal-switcher-plus` beside the existing
   Calendar and Linter lines, as in `seed/common/.gitignore`. `git status` should then show
   `notebook/.obsidian/plugins/table-editor-obsidian/data.json` and none of the plugin code.
4. If local docs list the shortcuts, plugins, or layout, link to the kit's
   [Obsidian](docs/obsidian.md) page instead. Keep the workspace's own plugin approvals and boundaries.
5. Install the plugins the workspace's boundaries allow, in the Obsidian UI or from the pinned releases.

Done when `nix run .#check-obsidian` lists no `missing` files and every `changed` file is a deliberate local
choice, and `nix run .#check-kb` and `nix flake check` pass.

## v0.2.0 - 2026-11-06

`notebook/` becomes the Obsidian vault and an [OKF v0.2](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)
bundle, organized by lifecycle. Breaking: notes move, and the checks require a `type` on every note.

### Changed

- **Layout** ([layout](docs/layout.md)): `raw/` (sources as captured), `records/` (dated notes written once:
  `records/daily/`, `records/sessions/`), `tasks/`, `wiki/`, and `templates/`. Sessions are single files,
  `records/sessions/YYYY-MM/YYYY-MM-DD-<slug>.md`, with a sibling folder only for artifacts.
- **Vault:** Obsidian opens `notebook/`; `.obsidian/` moves into it. Code, docs, and `.scions/` stay outside.
- **Notes** carry OKF frontmatter: a required `type`; `title`, `description`, and `aliases` recommended;
  `sources`, `generated`, `verified`, and `stale_after` where they apply. Templates carry their note's `type`.
- **Indexes:** folder `README.md` files inside the vault become generated OKF `index.md` listings; the vault root's
  declares `okf_version: "0.2"`. Kit guidance that lived in them is in the kit docs.
- **Tasks:** `tasks/index.md` is generated, sectioned by status; records need `type: Task` and a `description`.
  `check-tasks` fails when the index is stale instead of checking a hand-kept one.
- **Links** stay inside the vault; links out of it are URLs or backticked paths. Missing notes are reported as
  unwritten and do not fail; a link to a note that exists under the same name elsewhere fails.
- **Write rules:** `rules.writes.writeOnce` marks `records/**` and `raw/**`.
- **Seed flake:** `flake.nix` imports `nix/workspace.nix` from the pinned kit input instead of `.scions/`, so the
  dev shell and checks exist before the first graft; `.envrc` is a plain `use flake`.
- **Pins:** meta-knowledge-base v1.1.0 (raw and historical layers, structured provenance) and
  knowledge-base-integrity v0.4.0 (OKF checks). The deviation for dated notes without `status` is retired.

### Added

- `nix run .#index` generates the `index.md` listings (`--check` reports stale ones).
- `nix run .#move -- OLD NEW` moves a note or folder and rewrites relative links to and from it.
- `nix run .#convert` converts a v0.1 workspace (see Upgrading).
- `notebook/.okfignore` (`.gitignore` syntax) keeps `templates/` out of the bundle, per option B of
  [OKF issue #58](https://github.com/GoogleCloudPlatform/open-knowledge-format/issues/58).

### Removed

- `docs/proposal-okf-vault.md`: adopted by this release.

### Upgrading

Work on a branch with a clean tree.

1. In `flake.nix`, set `notebook-conventions` to `v0.2.0`, `meta-knowledge-base` to `v1.1.0`, and
   `knowledge-base-integrity` to `v0.4.0`; run `nix run .#graft`.
2. In `flake.nix`, replace the `outputs` with the seed's (`seed/common/flake.nix`): the wiring import reads
   `"${inputs.notebook-conventions}/nix/workspace.nix"`. If `.envrc` is the seeded watcher, make it `use flake`.
3. Run `nix run .#convert`. It moves `notebook/daily` and `notebook/sessions` under `notebook/records/`, flattens
   session folders, turns the seeded folder READMEs into generated indexes, renames existing `index.md` notes to
   `map.md` (OKF reserves the name), adds `type` by folder, moves `.obsidian/` into `notebook/` and updates its
   daily-note and template paths and the `.gitignore` patterns, writes `notebook/.okfignore`, and replaces
   unchanged templates. Links follow every move. It lists what is left as `by hand:` lines. Running it again
   changes nothing; if it is interrupted, restore with `git checkout -- . && git clean -fd` and run it again.
4. Do the `by hand:` lines: a `description` on each task; a `type` on notes in folders it does not know; prose from
   a replaced README that should live on (in `docs/` or a wiki page); local template changes merged with the new
   frontmatter.
5. In `knowledge-base.yaml` (ask first; the OKF checks need it), take `paths`, `sources`, and `rules` from the seed's
   `seed/common/knowledge-base.yaml`: `rules.checks.okf`, the `records/` and `raw/` source classes, and
   `writeOnce`. Keep local additions.
6. In `README.md`, `AGENTS.md`, and `docs/`, point at `notebook/index.md` and `notebook/tasks/index.md`; the
   convert step rewrote links, so search for text: `grep -rn 'notebook/\(daily\|sessions\)\|tasks/README' --exclude-dir=.scions .`.
   Compare with the seed's `README.md` and `AGENTS.md`, and drop the dated-notes deviation from
   `docs/conventions.md`.
7. Fix links that leave the vault (`nix run .#check-kb` lists them as `escapes-bundle`): make them URLs or
   backticked paths.
8. Reopen the vault in Obsidian at `notebook/`.

Done when `nix run .#check-kb`, `nix run .#check-tasks`, `nix run .#index -- --check`, and `nix flake check` pass.

## v0.1.4 - 2026-11-06

### Fixed

- The pre-commit hook linted staged files under `.scions/`. It passes staged paths to `markdownlint-cli2` by name,
  which bypasses the `.scions/**` ignore, so any commit that staged the scion failed on the kit's seed files,
  whose links resolve only inside a workspace. That includes a workspace's first commit and every graft upgrade.
  The hook now leaves `.scions/` out.
- The seed pins this release.

### Upgrading

Nothing to change by hand: the hook runs from the scion, so `nix run .#graft upgrade` applies the fix. Done when a
commit that stages `.scions/` passes the hook. If a commit was made with `--no-verify` to get past this, nothing
needs redoing.

## v0.1.3 - 2026-11-06

### Changed

- graft v2.6.0: the seed's `flake.nix` uses `mkFlake`, and the docs name its subcommands
  (`nix run .#graft upgrade`). `nix run .#graft` now stages `.scions/`, so the adoption guide drops `git add .scions`.
- The seed pins this kit at the release it ships in. It had stayed at `v0.1.0`.

### Fixed

- The seed's `.envrc` failed in a new workspace: the dev shell comes from the kit, which isn't there before the
  first `nix run .#graft`. It now says what to run instead. It also watches the kit's wiring, so a graft or an
  upgrade reloads the shell; `use flake` watches only `flake.nix` and `flake.lock`.

### Upgrading

Needs graft v2.6.0. In `flake.nix`, move graft to `v2.6.0`, then replace the `outputs` that call `mkGraft` with the
ones in `seed/common/flake.nix`, keeping any local changes. `graft upgrade` can't make this change. Copy
`seed/common/.envrc` over the workspace's `.envrc` if it is the seeded `use flake`. Then `nix run .#graft`, and
`nix flake check`.

## v0.1.2 - 2026-11-06

### Added

- A [CC0 1.0 Universal](LICENSE) license. It is exported with the scion.

### Upgrading

Nothing to change. A workspace that redistributes this kit's content should keep the `LICENSE` file with it.

## v0.1.1 - 2026-11-06

### Fixed

- The pre-commit hook could not run from the scion: graft does not keep the executable bit on files in `.scions/`,
  so git ignored `core.hooksPath` set to the kit's `tools/hooks`. The seed now has an executable wrapper,
  `.githooks/pre-commit`, that runs the kit's hook with `sh`.

### Upgrading

If you enabled the hook with `core.hooksPath .scions/notebook-conventions/tools/hooks` (v0.1.0), it never ran:

1. Copy the wrapper, keeping its executable bit:
   `cp -n .scions/notebook-conventions/seed/common/.githooks/pre-commit .githooks/pre-commit` after
   `mkdir -p .githooks`, then `chmod +x .githooks/pre-commit` and track it with `git add`.
2. `git config core.hooksPath .githooks`.
3. Update any local text that tells people to set the old path.
4. Done when `git commit` on a staged Markdown file runs `markdownlint-cli2` and `nix run .#check-kb`.

## v0.1.0 - 2026-11-06

First release, extracted from a working workspace.

### Added

- Conventions in `docs/`: layout, work-memory workflow (logging levels, checkpoints, lookup signals), task workflow,
  meta-KB conformance, Obsidian and Markdown formatting, adoption and upgrade.
- Canonical note templates, and the generic agent skills `notebook-start` and `notebook-wrap`.
- Tools: `check-tasks` (task folder configurable with `rules.checks.tasks.path`), `check-kb` (runs
  knowledge-base-integrity), `check-templates` (template drift), and a pre-commit hook.
- `nix/workspace.nix`: dev shell, check apps, and the task check for a workspace flake.
- `seed/`: starter files for a new workspace, with a generic boundaries skeleton.
- Tests, including a workspace built from `seed/` with every check run on it, and a hygiene scan that keeps the
  public kit generic.

### Upgrading

Nothing to upgrade from. To start a workspace, follow [the adoption guide](docs/adoption.md). A workspace that
already follows these conventions by hand should replace its copies of the shared docs, templates, skills, and
check scripts with references to the scion, keep its own boundaries and conformance table in a local
`docs/conventions.md`, and point its flake at `nix/workspace.nix`.
