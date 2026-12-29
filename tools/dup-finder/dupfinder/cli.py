"""python -m dupfinder DIR [DIR...] [--delete [--apply]] [--move-to DIR] [--json]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import (KEEP_POLICIES, apply_removal, find_duplicates, human,
                   iter_files, plan_removal)


def parse_size(text: str) -> int:
    t = text.strip().upper()
    for suffix, mult in (("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10), ("B", 1)):
        if t.endswith(suffix):
            return int(float(t[: -len(suffix)]) * mult)
    return int(t)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dupfinder", description="Find and safely remove duplicate files.")
    p.add_argument("paths", nargs="+", type=Path, help="directories (or files) to scan")
    p.add_argument("--min-size", default="1", help="ignore smaller files, e.g. 10KB (default 1 byte)")
    p.add_argument("--hidden", action="store_true", help="include hidden files/dirs")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB", help="skip names matching GLOB (repeatable)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--delete", action="store_true", help="remove duplicates (dry-run unless --apply)")
    p.add_argument("--keep", choices=KEEP_POLICIES, default="oldest", help="which copy survives (default oldest)")
    p.add_argument("--move-to", type=Path, help="move duplicates here instead of deleting")
    p.add_argument("--apply", action="store_true", help="really do it; without this --delete only previews")
    return p


def main(argv: list[str] | None = None, out=None) -> int:
    out = out or sys.stdout
    a = build_parser().parse_args(argv)
    for p in a.paths:
        if not p.exists():
            print(f"error: {p} does not exist", file=sys.stderr)
            return 2
    try:
        min_size = parse_size(a.min_size)
    except ValueError:
        print(f"error: bad --min-size {a.min_size!r}", file=sys.stderr)
        return 2
    files = list(iter_files(a.paths, min_size, a.hidden, a.exclude))
    groups = find_duplicates(files)
    wasted = sum(g.wasted for g in groups)
    plan = plan_removal(groups, a.keep) if (a.delete or a.move_to) else []

    if a.json:
        data = {"scanned": len(files), "wasted_bytes": wasted,
                "groups": [{"size": g.size, "sha256": g.digest, "files": [str(f) for f in g.files]} for g in groups]}
        if plan:
            data["plan"] = [{"remove": str(v), "keep": str(k)} for v, k in plan]
        print(json.dumps(data, indent=2, ensure_ascii=False), file=out)
    else:
        for i, g in enumerate(groups, 1):
            print(f"[{i}] {len(g.files)} copies × {human(g.size)} (wasted {human(g.wasted)})", file=out)
            for f in g.files:
                print(f"    {f}", file=out)
        print(f"Scanned {len(files)} files: {len(groups)} duplicate groups, {human(wasted)} reclaimable.", file=out)

    if plan:
        verb = "move" if a.move_to else "delete"
        if not a.apply:
            if not a.json:
                for v, k in plan:
                    print(f"would {verb}: {v}  (keeping {k})", file=out)
                print(f"Dry run: {len(plan)} files. Re-run with --apply to {verb} them.", file=out)
            return 0
        freed = apply_removal(plan, a.move_to)
        if not a.json:
            print(f"{verb.capitalize()}d {len(plan)} files, freed {human(freed)}.", file=out)
    return 0
