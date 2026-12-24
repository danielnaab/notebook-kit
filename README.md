# notebook-kit

Conventions, tools, agent skills, and a starter seed for Markdown work-memory workspaces: a Git repository of
notes that people browse in Obsidian and agents maintain. The notes folder is the Obsidian vault and an
[OKF](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) v0.2 bundle. It extracts what proved useful in practice and is
meant to be shared by several workspaces that evolve together.

A workspace pins this repository as a [tuteur](https://github.com/danielnaab/tuteur) pattern, reads most of it in
place, and copies a small `seed/` once.

## What is here

| Path | Purpose |
| --- | --- |
| [USING.md](USING.md) | The guide for a workspace's agents: what the kit ships and which doc to read when. |
| [docs/](docs/README.md) | The conventions: layout, workflow, tasks, conformance, Obsidian, adoption; pinned Obsidian plugins. |
| [templates/](templates/) | Canonical daily, session, wiki, and task-record note templates. |
| [skills/](skills/) | Generic agent skills `notebook-start`, `notebook-triage` (working the task queue), and `notebook-wrap`. |
| [tools/](tools/) | `check-tasks`, `check-kb`, `check-templates`, `check-obsidian`, `upgrade-obsidian`, `index`, `move`, `names`, `fix-links`, `queue`, `convert` (the tools `nb-index`, `nb-move`, `nb-names`, `nb-fix-links`, `nb-queue`, `nb-convert`), a pre-commit hook, and the `just` menu `kit.just`. |
| [pattern.nix](pattern.nix) | What a workspace that pins the kit gets in its flake ([tuteur](https://github.com/danielnaab/tuteur) v0.2.1 or later): the tools and an app for each, the pinned Obsidian plugins, the task check. Its settings are in `notebook-kit.yaml`. |
| [seed/](seed/common/) | Files a workspace copies once and then owns. |
| [LICENSE](LICENSE) | CC0 1.0 Universal. |
| [tests/](tests/) | Tool tests and a test that builds a workspace from the seed and runs every check. |

## Use it

See the [adoption guide](docs/adoption.md): copy the seed, fill the placeholders, write the boundaries, add the
kit, and check. In a workspace, `just` lists every operation, grouped: checks, note moves and indexes, and
dependency upgrades ([run operations with just](docs/adoption.md#run-operations-with-just)). Upgrade with
`just upgrade`, read the changelog's **Upgrading** steps, and let `just migrate` brief an agent.

## Principles

- **Generic and public.** No context from any one workspace. Boundaries (data, accounts, services) belong to each
  workspace and are never defined here.
- **Reference over copy.** What a workspace can read in place stays in the pattern, so fixes arrive with an upgrade.
- **Small seed.** Seeded files are owned by the workspace; changes reach them through the changelog, not a merge tool.
- **Evidence-driven.** Structure is added for observed, repeated pain, following the
  [knowledge-base-kit](https://github.com/danielnaab/knowledge-base-kit/tree/v2.0.0).

## Develop

```sh
nix flake check          # tests, including a workspace built from seed/ and the hygiene scan
nix run .#check-kb       # links, status, and Sources in this repository
```

Requires Nix with flakes. See [AGENTS.md](AGENTS.md) for the rules for changing this repository.

## License

[CC0 1.0 Universal](LICENSE): public-domain dedication; use, copy, and adapt freely, with no attribution required.
The license file is exported with the pattern, so every workspace that pins the kit carries it.

## Sources

- [tuteur](https://github.com/danielnaab/tuteur)
- [knowledge-base-kit](https://github.com/danielnaab/knowledge-base-kit): the conventions and the checker
