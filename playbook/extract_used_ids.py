#!/usr/bin/env python3
"""Collect already-used tweet IDs from AuraVibe queue files so a new run
does not reply to, quote, or like the same post twice.

Looks at tweet_id fields and at 19-digit IDs inside intent URLs and
x.com/status/ links. Writes a one-id-per-line file.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ID_RE = re.compile(r"(?:tweet_id=|in_reply_to=|/status/)(\d{15,25})")
FIELD_KEYS = ("tweet_id", "id", "quoted_id", "parent_id")


def walk(obj, found: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FIELD_KEYS and v is not None:
                found.add(str(v))
            if isinstance(v, str):
                found.update(ID_RE.findall(v))
            else:
                walk(v, found)
    elif isinstance(obj, list):
        for item in obj:
            walk(item, found)
    elif isinstance(obj, str):
        found.update(ID_RE.findall(obj))


def collect(paths: list[Path]) -> set[str]:
    found: set[str] = set()
    for path in paths:
        if path.suffix == ".json":
            try:
                walk(json.loads(path.read_text()), found)
            except json.JSONDecodeError:
                found.update(ID_RE.findall(path.read_text()))
        else:
            found.update(ID_RE.findall(path.read_text(errors="replace")))
    return found


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="postqueue JSON, report md, TheBuzter links, or directories",
    )
    p.add_argument("-o", "--output", type=Path, default=Path("used_ids.txt"))
    args = p.parse_args()
    files: list[Path] = []
    for item in args.inputs:
        if item.is_dir():
            files.extend(sorted(item.glob("postqueue_*.json")))
            files.extend(sorted(item.glob("livebatch_*.json")))
            files.extend(sorted(item.glob("report_*.md")))
            files.extend(sorted(item.glob("links_*.txt")))
        elif item.exists():
            files.append(item)
        else:
            print(f"skip missing {item}")
    ids = collect(files)
    args.output.write_text("\n".join(sorted(ids)) + ("\n" if ids else ""))
    print(f"wrote {len(ids)} ids from {len(files)} files to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
