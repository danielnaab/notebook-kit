---
status: draft
---

# tasks/1: a workspace's task records, for other programs

What notebook-kit writes to `tasks.facts.json` in a workspace's tasks folder: every task record's metadata, and
the few values a reader needs worked out (`active`, `surface_on`, `blockers_open`). A program that shows tasks
across repositories (a dashboard, an agent) reads this document instead of parsing frontmatter, so the record format,
the status vocabulary and the folder layout stay the kit's.

| | |
|---|---|
| Version | 1: the `contract` field, `"tasks/1"` |
| Producer | notebook-kit's index generator (`just index`), from the release that adds it |
| Reader | any program that shows a workspace's tasks without knowing the kit's format |
| Owner | notebook-kit |
| Schema | [tasks-1.schema.json](tasks-1.schema.json) (JSON Schema 2020-12) |
| Fixtures | [fixtures/tasks-1/](fixtures/tasks-1/): `active.json`, `empty.json`, `skipped.json` |

## Where

`<tasks folder>/tasks.facts.json`: `notebook/tasks/tasks.facts.json` unless `knowledge-base.yaml` sets
`rules.checks.tasks.path`. It is generated and committed beside the tasks index, and `check-tasks` fails when it is
missing or stale. A workspace without task records has none. The name ends in `.facts.json` so that readers can find
it by name alone, with no configuration.

## Shape

```json
{
  "contract": "tasks/1",
  "producer": { "tool": "notebook-kit", "version": "X.Y.Z" },
  "tasks_path": "notebook/tasks",
  "tasks": [ TASK, ... ],
  "skipped": [ { "path": "...", "reason": "..." } ]
}
```

- **`contract`**: always `"tasks/1"`. **`producer`**: the tool and its version; informational, never trusted. The
  version is the one that last wrote the content: a file that differs only in `producer.version` is current, so a new kit
  release alone does not rewrite it.
- **`tasks_path`**: the tasks folder, relative to the repository's top, with `/` separators and no trailing slash.
- **`tasks`**: one entry per task record, sorted by `path`.
- **`skipped`**: records whose frontmatter could not be read at all (missing, not a mapping, duplicate keys), sorted
  by `path`, with a short reason. A record that reads but fails other checks is still in `tasks`, as far as its
  values are valid; `check-tasks` reports the rest.
- The document has no timestamp and names no commit: its subject is the commit that holds it, and regenerating an
  unchanged workspace gives the same bytes (sorted keys, two-space indent, a trailing newline).

### A task

| field | type | from |
|---|---|---|
| `id` | string | the record's identifier, as `blocked_by` uses it: its path from the repository's top (`notebook/tasks/2026-01/write-guide.md`, or `.../name/README.md` for a task folder) |
| `path` | string | the same as `id` in tasks/1 |
| `title` | string | frontmatter `title` when it is a non-blank string, else the body's first `# ` heading outside code and HTML comments, else the file name without `.md` |
| `description` | string or null | frontmatter |
| `status` | string or null | frontmatter `status` when it is one of the kit's statuses, else null |
| `owner`, `project` | string or null | frontmatter |
| `priority` | `"high"`, `"normal"`, `"low"` or null | frontmatter |
| `contexts` | list of strings | frontmatter, `[]` when absent |
| `created`, `updated`, `due`, `review_on`, `completed` | `YYYY-MM-DD` or null | frontmatter; null when absent or not a valid date |
| `blocked_by` | list of strings | frontmatter: the valid strings of its list (a lone string is one item), `[]` when absent or none is valid |
| `active` | boolean | `status` is `ready`, `in-progress`, `waiting` or `later` |
| `surface_on` | `YYYY-MM-DD` or null | for an active task, the earlier of `review_on` and `due`; null when it has neither, or is not active |
| `blockers_open` | list of strings | the `blocked_by` identifiers that name no task, or a task that is not `completed` or `canceled`; `[]` for a task that is not active |

Every field is always present. A reader decides "has this task's date arrived" by comparing `surface_on` with its own
today; the document never says, because the answer changes without a commit.

## Compatibility

Adding a field (to the document or to a task) is compatible, and readers ignore fields they do not know. Renaming or
removing a field, or changing a field's meaning, needs `tasks/2`. A new status in the kit changes `active`'s
definition, so it is a `tasks/2` change unless the status is mapped onto the existing meaning.

## Sources

- [Task workflow](../docs/tasks.md): the record format, statuses and `blocked_by`
- [check-tasks](../tools/check-tasks.py): the identifiers and validation this mirrors
