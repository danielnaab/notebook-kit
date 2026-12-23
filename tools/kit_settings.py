"""The workspace's settings for the kit's tools, and where graft put the kit.

A workspace keeps its notebook-kit settings in `notebook-kit.yaml` at its top (docs/adoption.md#workspace-settings),
read when a tool runs. Every key is optional, and an absent file means the defaults:

    tasks: false          # the workspace keeps no task records: check-tasks (and the flake's task check) skip, and
                          # just index writes no tasks.facts.json (it removes one)
    people: wiki/people   # the vault folder of people notes, which fix-links resolves [[@Name]] against
    obsidian:             # deliberate deviations from the kit's seeded Obsidian settings (docs/obsidian.md)
      settings: {...}
      identity: {...}

tuteur (and graft v2.13.0 and later before it) pins the kit as a git submodule in the patterns folder, the folder whose
README.md carries tuteur's or graft's marker, whatever its name: `.patterns/` (tuteur's default, the seed's from kit
v3.1.0) or `.scions/` (graft's, kept by older workspaces) at the top, or under a flake in a subdirectory
(`nix/workspace/.patterns/`).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

try:
    import yaml
except ImportError:  # fix-links runs with the standard library only: it reads settings itself, checked here
    yaml = None

SETTINGS_FILE = "notebook-kit.yaml"
KEYS = ("tasks", "people", "obsidian")
DEFAULT_PEOPLE = "wiki/people"
# The first line of the scions README that graft writes (graft's lib/common.sh MARKER), and tuteur, its successor.
GRAFT_MARKERS = (
    "<!-- managed by graft: https://github.com/danielnaab/graft -->",
    "<!-- managed by tuteur: https://github.com/danielnaab/tuteur -->",
)


def load(root: Path) -> dict:
    """The workspace's settings, {} without a settings file; ValueError (naming the file) when malformed."""
    path = Path(root) / SETTINGS_FILE
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as error:
        raise ValueError(f"{SETTINGS_FILE}: not YAML: {error}") from error
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{SETTINGS_FILE}: expected a mapping of {', '.join(KEYS)}")
    unknown = sorted(str(k) for k in data if k not in KEYS)
    if unknown:
        raise ValueError(f"{SETTINGS_FILE}: unknown keys {', '.join(unknown)}; expected {', '.join(KEYS)}")
    if "tasks" in data and not isinstance(data["tasks"], bool):
        raise ValueError(f"{SETTINGS_FILE}: tasks must be true or false")
    if "people" in data and people_folder(data["people"]) is None:
        raise ValueError(f"{SETTINGS_FILE}: people must be a folder in the vault, such as {DEFAULT_PEOPLE}")
    if data.get("obsidian") is not None and not isinstance(data["obsidian"], dict):
        raise ValueError(f"{SETTINGS_FILE}: obsidian must be a mapping of settings and identity")
    return data


def people_folder(value) -> str | None:
    """A `people` setting as a vault-relative folder ("wiki/people"), or None when it is not one."""
    if not isinstance(value, str):
        return None
    folder = value.strip().strip("/")
    parts = folder.split("/")
    if not folder or any(part in ("", ".", "..") for part in parts):
        return None
    return folder


def scions_dirs(root: Path) -> list[str]:
    """Repository-relative patterns folders: folders whose README.md (as staged) carries graft's or tuteur's marker.

    Found by the marker, not by name, so `.patterns/`, `.scions/` and either under a subdirectory flake all count.
    git grep does not descend into submodules, so a pattern's own patterns folder is never one of them.
    """
    proc = subprocess.run(["git", "-C", str(root), "grep", "--cached", "-l", "-z", "-F",
                           *(arg for marker in GRAFT_MARKERS for arg in ("-e", marker)), "--",
                           "README.md", "*/README.md"], capture_output=True, text=True)
    if proc.returncode != 0:
        return []
    return sorted({str(Path(line).parent) for line in proc.stdout.split("\0") if line})
