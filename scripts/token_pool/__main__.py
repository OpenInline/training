"""Offline inventory and dataset checks for local, already reviewed inputs."""
import argparse
import json
import sqlite3
from pathlib import Path

from .catalog import changes, index
from .database import build_sqlite, load_sqlite
from .dataset import build, exposure, status, verify
from .example import demo


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    example = commands.add_parser("demo", help="create and verify a synthetic example in a new directory")
    example.add_argument("out", type=Path)
    scan = commands.add_parser("index", help="inventory local files, without granting permission")
    scan.add_argument("--prior", type=Path, help="reuse matching token counts from a prior inventory")
    for field in ("root", "sources", "out"):
        scan.add_argument(field, type=Path)
    load = commands.add_parser("load-sqlite", help="create an indexed metadata snapshot for repeated draws")
    for field in ("root", "pool", "decisions", "cache"):
        load.add_argument(field, type=Path)
    load.add_argument("--seed", type=int, default=17, help="precompute this draw order (default 17)")
    review = commands.add_parser("status", help="summarize current decisions without reading source text")
    review.add_argument("pool", type=Path)
    review.add_argument("decisions", type=Path)
    diff = commands.add_parser("diff", help="compare two inventories")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    for name, help_text in [("build", "plan and write a fresh dataset"),
                            ("verify", "reconstruct and check every output"),
                            ("exposure", "verify first, then count supplied events")]:
        cmd = commands.add_parser(name, help=help_text)
        for field in ("root", "pool", "decisions", "recipe", "dataset"):
            cmd.add_argument(field, type=Path)
        if name == "build":
            cmd.add_argument("--sqlite", type=Path, metavar="CACHE", help="select via load-sqlite metadata")
        if name == "exposure":
            cmd.add_argument("events", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "demo":
            result = demo(args.out)
        elif args.action == "load-sqlite":
            result = load_sqlite(args.root, args.pool, args.decisions, args.cache, seed=args.seed)
        elif args.action == "status":
            result = status(args.pool, args.decisions)
        elif args.action == "diff":
            result = changes(args.before, args.after)
        elif args.action == "index":
            result = index(args.root, args.sources, args.out, prior=args.prior)
        else:
            inputs = (args.root, args.pool, args.decisions, args.recipe, args.dataset)
            if args.action == "build":
                result = build_sqlite(*inputs, cache=args.sqlite) if args.sqlite else build(*inputs)
            else:
                result, rows = verify(*inputs)
                if args.action == "exposure":
                    result = exposure(result, rows, args.events)
    except FileExistsError:
        parser.error("output exists, choose a fresh directory")
    except (OSError, sqlite3.Error, OverflowError, KeyError, TypeError, UnicodeError, json.JSONDecodeError):
        parser.error("unreadable input, invalid schema or unavailable output")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
