"""QuickFind command line interface."""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

from .core import build_index, search, stats

DEFAULT_DB = Path.home() / ".quickfind.db"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="quickfind",
                                 description="Local file search in milliseconds.")
    ap.add_argument("--db", default=str(DEFAULT_DB),
                    help="index database path (default: ~/.quickfind.db; "
                         "must come before the subcommand)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("index", help="build an index of a folder")
    p.add_argument("root")
    p.add_argument("--max-bytes", type=int, default=1_000_000,
                   help="only index text content of files up to this size")

    p = sub.add_parser("search", help="search file names / content")
    p.add_argument("query")
    p.add_argument("--regex", action="store_true")
    p.add_argument("--content", action="store_true", help="also search text content")
    p.add_argument("--limit", type=int, default=50,
                   help="max hits to print (total count is unaffected)")
    p.add_argument("--json", action="store_true")

    sub.add_parser("stats", help="show index statistics")
    args = ap.parse_args(argv)

    try:
        return _run(args)
    except (ValueError, re.error, OSError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _run(args) -> int:
    if args.cmd == "index":
        result = build_index(args.root, args.db, args.max_bytes)
        print(f"Indexed {result['files']} files "
              f"({result['text_files']} with text) in {result['seconds']}s")
        return 0
    if args.cmd == "stats":
        s = stats(args.db)
        print(f"{s['files']} files, {s['text_files']} with text, "
              f"{s['total_bytes']} bytes total")
        return 0
    result = search(args.db, args.query, regex=args.regex,
                    content=args.content, limit=args.limit)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    for hit in result["hits"]:
        print(hit["path"])
        if hit["snippet"]:
            print(f"    {hit['snippet']}")
    print(f"{result['total']} hit(s) in {result['elapsed_ms']} ms",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
