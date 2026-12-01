#!/usr/bin/env python3
"""Run knowledge-base-kit's link validator and KB linter on this repository.

The tools come from the pinned flake input (KBI_SRC points at its src/); scopes and rules
come from knowledge-base.yaml (rules.checks). Exit 0 clean, 1 findings, 2 configuration error (on stderr).

--findings prints only the findings that fail the run, one per line and sorted, each the same for the same files
(`link_validator: wikilink: notebook/x.md: [[Name]]`): no summaries, no notices. A caller can run it before and
after a change and compare the lines.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOOLS = ("link_validator", "kb_linter")


def one_line(text: str) -> str:
    return re.sub(r"\s*[\r\n]+\s*", " ", str(text)).strip()


def run_tool(module: str, src: str, root: Path, notices: bool = True) -> tuple[int, list[str], str]:
    """Exit code, violation lines (and likely-typo notices), and the summary as JSON."""
    env = {**os.environ, "PYTHONPATH": src, "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run(
        [sys.executable, "-m", module, str(root)], capture_output=True, text=True, env=env
    )
    if proc.returncode == 2:
        return 2, [], proc.stderr.strip() or f"{module}: configuration error"
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return 2, [], f"{module}: unexpected output: {proc.stderr.strip() or proc.stdout[:200]}"
    lines = []
    for v in report["violations"]:
        detail = v.get("target") or v.get("message", "")
        lines.append(one_line(f"{module}: {v['rule']}: {v['file']}: {detail}"))
    # Unwritten notes are counted in the summary only; a likely typo is worth a look, so it is listed.
    for v in report.get("notices", []) if notices else []:
        if v["rule"] == "likely-typo":
            lines.append(f"{module}: notice: likely-typo: {v['file']}: {v['target']} ({v['message']})")
    return proc.returncode, lines, json.dumps(report["summary"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", type=Path)
    parser.add_argument("--src", default=os.environ.get("KBI_SRC"), help="knowledge-base-kit src/")
    parser.add_argument("--findings", action="store_true", help="print only the failing findings, one per line")
    args = parser.parse_args()
    if not args.src:
        print("check-kb: set KBI_SRC or pass --src (run it with `just check-kb`)", file=sys.stderr)
        return 2

    status, findings = 0, []
    for module in TOOLS:
        code, lines, summary = run_tool(module, args.src, args.root, notices=not args.findings)
        if code == 2:
            print(f"check-kb: {summary}", file=sys.stderr)
            return 2
        status = max(status, code)
        if args.findings:
            findings += lines
            continue
        print(f"{module}: {summary}")
        for line in lines:
            print(f"  {line}")
    for line in sorted(findings):
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
