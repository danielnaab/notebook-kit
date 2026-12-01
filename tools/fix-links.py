#!/usr/bin/env python3
"""Rewrite Obsidian wikilinks in vault notes as relative Markdown links, the vault's convention.

    python3 fix-links.py [--root REPO] [--dry-run] FILE...

Runs with the Python standard library alone (no PyYAML, no Nix), so a sync script can call it after pulling
notes typed in Obsidian. FILEs are repository-relative (or absolute inside --root); files outside the vault
(knowledge-base.yaml `rules.checks.okf.bundle`, default `notebook/`), in a hidden folder, or excluded by the
vault's `.okfignore` are skipped without a word.

- `[[Target]]`, `[[Target|Alias]]`, `[[Target#Heading]]`, `[[Target#Heading|Alias]]` become `[Alias or Target](href)`.
  Embeds (`![[...]]`), and wikilinks in code, HTML comments or frontmatter, are left alone.
- Target is a note's filename without `.md`: an exact match first, else one that differs only in case. Several
  matches leave the link and report it ambiguous; none links the note not written yet, `<vault>/wiki/Target.md`.
- `[[@Name]]` is a person: resolved against the people folder (notebook-kit.yaml `people`, default `wiki/people`)
  first, then the whole vault; with no match it links `<vault>/<people>/Name.md`, not written yet.
- The href is relative to the note and percent-encoded as the kit's other tools write links; `#Heading` follows,
  encoded, which knowledge-base-kit's checker matches as Obsidian heading text.

Prints one line per link: `FILE: [[old]] -> [text](href)` when rewritten (or, with --dry-run, would be) and
`FILE: [[old]] left: REASON` when not. Exit 0 when it ran, 2 on a usage or settings error. Running it again
changes nothing.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_settings  # noqa: E402  (people_folder and the names need no YAML)
import vault  # noqa: E402  (its link helpers need no YAML)

FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", re.S | re.M)
UNWRITTEN = "wiki"  # where a note not written yet goes, as Obsidian creates it (docs/obsidian.md)
WIKILINK = re.compile(r"(!?)\[\[([^\]\n]+)\]\](?!\()")  # knowledge-base-kit's link validator's pattern


# --- settings, read without PyYAML when it is missing -----------------------------------------------------


def yaml_value(path: Path, keys: tuple[str, ...]):
    """The value at keys in a YAML file, or None. Without PyYAML, block mappings of plain scalars only."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # noqa: PLC0415
    except ImportError:
        return _scan_yaml(text, keys)
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ValueError(f"{path.name}: not YAML: {error}") from error
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _scan_yaml(text: str, keys: tuple[str, ...]):
    stack: list[tuple[int, str | None]] = []  # (indent, key); None for a sequence item, which never matches
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped in ("---", "..."):
            continue
        indent = len(line) - len(line.lstrip(" "))
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if stripped.startswith("-"):
            stack.append((indent, None))
            continue
        match = re.match(r"""^("[^"]*"|'[^']*'|[^:#'"][^:#]*?)\s*:(?:\s+(.*))?$""", stripped)
        if not match:
            continue
        key = match.group(1).strip("\"'")
        value = re.sub(r"\s+#.*$", "", match.group(2) or "").strip()
        path = tuple(k for _, k in stack) + (key,)
        if not value:
            stack.append((indent, key))
        elif path == keys:
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                return value[1:-1]
            return {"true": True, "false": False, "null": None, "~": None}.get(value, value)
    return None


def folder_setting(value, name: str, default: str) -> str:
    if value is None:
        return default
    folder = kit_settings.people_folder(value)
    if folder is None:
        raise ValueError(f"{name} must be a folder path, such as {default}")
    return folder


# --- the vault ---------------------------------------------------------------------------------------------


def read_ignore(path: Path) -> list[tuple[str, bool]]:
    """.okfignore as (pattern, directories only); negations are not followed (they only ever skip more)."""
    if not path.is_file():
        return []
    patterns = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "!")):
            patterns.append((line.strip("/"), line.endswith("/")))
    return patterns


class Vault:
    def __init__(self, root: Path, folder: str, people: str):
        self.root, self.folder, self.people = root, folder, people
        self.ignore = read_ignore(root / folder / ".okfignore")
        self.notes: list[str] = []  # vault-relative, with .md
        self.files: dict[str, list[str]] = {}  # other files by name (attachments)
        base = root / folder
        for directory, dirs, files in os.walk(base):
            rel_dir = Path(directory).relative_to(base).as_posix()
            rel_dir = "" if rel_dir == "." else rel_dir + "/"
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not self.ignored(rel_dir + d, True))
            for name in sorted(files):
                rel = rel_dir + name
                if name.startswith(".") or self.ignored(rel, False):
                    continue
                if name.endswith(".md"):
                    self.notes.append(rel)
                else:
                    self.files.setdefault(name, []).append(rel)

    def ignored(self, rel: str, is_dir: bool) -> bool:
        parts = rel.split("/")
        for depth in range(1, len(parts) + 1):
            path, directory = "/".join(parts[:depth]), depth < len(parts) or is_dir
            for pattern, dir_only in self.ignore:
                if dir_only and not directory:
                    continue
                if fnmatch.fnmatchcase(path if "/" in pattern else parts[depth - 1], pattern):
                    return True
        return False

    def contains(self, rel: str) -> bool:
        """A repository-relative file the tool may rewrite: in the vault, not hidden, not ignored."""
        if not rel.startswith(self.folder + "/"):
            return False
        inner = rel[len(self.folder) + 1:]
        return not any(p.startswith(".") for p in inner.split("/")) and not self.ignored(inner, False)

    def match(self, name: str, within: str = "") -> list[str]:
        """Notes whose filename (without .md), or path for a name with a slash, is name: exact, else any case."""
        def key(note):
            stem = note[:-3]
            return stem if "/" in name else stem.rsplit("/", 1)[-1]

        def hit(note, wanted, fold):
            k = key(note).casefold() if fold else key(note)
            return k == wanted or ("/" in name and k.endswith("/" + wanted))

        pool = [n for n in self.notes if not within or n.startswith(within + "/")]
        for fold in (False, True):
            wanted = name.casefold() if fold else name
            found = [n for n in pool if hit(n, wanted, fold)]
            if found:
                return found
        return []


# --- rewriting ---------------------------------------------------------------------------------------------


def resolve(v: Vault, target: str) -> tuple[str | None, str]:
    """(vault-relative path, or None to leave the link; the reason it is left)."""
    target = target.strip()
    if target.startswith("@"):
        name = target[1:].strip()
        if not name:
            return None, "empty person name"
        found = v.match(name, v.people) or v.match(name)
        default = f"{v.people}/{name}.md"
    else:
        name = target[:-3] if target.lower().endswith(".md") else target
        if not name:
            return None, "empty target"
        attachments = v.files.get(target.rsplit("/", 1)[-1], [])
        if "/" in target:
            attachments = [a for a in attachments if a == target or a.endswith("/" + target)]
        if len(attachments) > 1:
            return None, f"ambiguous: {', '.join(attachments)}"
        if attachments:
            return attachments[0], ""
        found = v.match(name)
        default = f"{name}.md" if "/" in name else f"{UNWRITTEN}/{name}.md"
    if len(found) > 1:
        return None, f"ambiguous: {', '.join(found)}"
    if found:
        return found[0], ""
    if name.startswith("/") or any(p in ("", ".", "..") for p in default.split("/")):
        return None, "not a path in the vault"
    return default, ""


def rewrite(v: Vault, rel: str, text: str, report) -> str:
    """The text with each wikilink replaced; report(old, new_or_None, reason) for each one seen."""
    hidden = vault.masked(text)
    front = FRONTMATTER.match(text)
    file_dir = posixpath.dirname(rel)
    out, last = [], 0
    for m in WIKILINK.finditer(hidden):
        old = text[m.start():m.end()]
        if m.group(1):
            report(old, None, "embed")
            continue
        if front and m.start() < front.end():
            report(old, None, "in frontmatter")
            continue
        inner = text[m.start(2):m.end(2)]
        target, bar, alias = inner.partition("|")
        target = target[:-1] if bar and target.endswith("\\") else target  # [[A\|b]] in a table
        target, hash_, heading = target.partition("#")
        heading = heading.strip()
        if not target.strip():
            if not heading:
                report(old, None, "empty target")
                continue
            href = "#" + quote(heading, safe=vault.DESTINATION_SAFE)
        else:
            found, reason = resolve(v, target)
            if found is None:
                report(old, None, reason)
                continue
            path = posixpath.relpath(f"{v.folder}/{found}", file_dir)
            suffix = "#" + quote(heading, safe=vault.DESTINATION_SAFE) if heading else ""
            href = vault.format_destination(path, suffix, False)
        label = alias.strip() if bar and alias.strip() else (
            target.strip().lstrip("@").strip().rsplit("/", 1)[-1] or heading)
        if label.lower().endswith(".md"):
            label = label[:-3]
        new = f"[{label.replace('[', '(').replace(']', ')')}]({href})"
        report(old, new, "")
        out += [text[last:m.start()], new]
        last = m.end()
    return "".join(out) + text[last:]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", type=Path, help="the repository's top (default: .)")
    parser.add_argument("--dry-run", action="store_true", help="print the rewrites without writing")
    parser.add_argument("files", nargs="*", help="Markdown files, repository-relative or absolute inside --root")
    args = parser.parse_args(argv)
    root = Path(os.path.abspath(args.root))
    if not root.is_dir():
        print(f"fix-links: --root {args.root}: not a directory", file=sys.stderr)
        return 2
    try:
        folder = folder_setting(yaml_value(root / "knowledge-base.yaml", ("rules", "checks", "okf", "bundle")),
                                "knowledge-base.yaml: rules.checks.okf.bundle", vault.DEFAULT_BUNDLE)
        people = folder_setting(yaml_value(root / kit_settings.SETTINGS_FILE, ("people",)),
                                f"{kit_settings.SETTINGS_FILE}: people", kit_settings.DEFAULT_PEOPLE)
    except ValueError as error:
        print(f"fix-links: {error}", file=sys.stderr)
        return 2
    v = Vault(root, folder, people)

    seen = set()
    for name in args.files:
        path = Path(os.path.abspath(root / name))
        rel = os.path.relpath(path, root)
        if rel.startswith("..") or rel in seen:
            continue
        seen.add(rel)
        rel = Path(rel).as_posix()
        if not rel.endswith(".md") or not v.contains(rel) or not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            print(f"{rel}: skipped: not UTF-8")
            continue

        def report(old, new, reason, rel=rel):
            print(f"{rel}: {old} -> {new}" if new else f"{rel}: {old} left: {reason}")

        new_text = rewrite(v, rel, text, report)
        if new_text != text and not args.dry_run:
            path.write_bytes(new_text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
