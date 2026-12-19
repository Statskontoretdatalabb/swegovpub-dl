"""Command line interface for publication discovery."""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .discovery import discover
from .models import Publication
from .sources import SOURCES, available


def _keep_diagnostic(record: logging.LogRecord) -> bool:
    return not (
        record.levelno == logging.WARNING
        and record.getMessage()
        == "AiohttpDownloadHandler is experimental and is not recommended for production use."
    )


def serialize(records: list[Publication], *, pretty: bool, minimal: bool = False) -> str:
    rows = [r.to_dict(minimal=minimal) for r in records]
    if pretty:
        return json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def write_snapshot(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        candidate = Path(directory) / "snapshot.jsonl"
        candidate.write_bytes(data.encode("utf-8"))
        candidate.replace(path)


async def check(source: str | None, collection: str | None, warn_on_timeout: list[str]) -> int:
    failures = 0
    successes = 0
    for name in [source] if source else SOURCES:
        for part in [collection] if collection else SOURCES[name]:
            try:
                records = await discover(name, part)
            except Exception as exc:  # noqa: BLE001 - check the remaining collections
                if isinstance(exc, TimeoutError) and f"{name}/{part}" in warn_on_timeout:
                    print(f"::warning::{name}/{part}: {exc}", file=sys.stderr)
                    continue
                print(f"{name}/{part}: {exc}", file=sys.stderr)
                failures += 1
            else:
                successes += 1
                print(f"{name}/{part}: {len(records)} publications")
    return int(bool(failures) or not successes)


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover publication metadata and PDF links.")
    parser.add_argument("source", nargs="?", choices=sorted(SOURCES))
    parser.add_argument("--collection", help="Select a single collection within a source")
    parser.add_argument("--minimal", action="store_true", help="Use the Git catalogue fields")
    parser.add_argument(
        "--warn-on-timeout",
        action="append",
        default=[],
        metavar="SOURCE/COLLECTION",
        help="During --check, warn on a known timeout if another collection succeeds",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list-sources", action="store_true", help="List sources and collections")
    mode.add_argument("--check", action="store_true", help="Run live checks for one or all sources")
    mode.add_argument("-o", "--output", type=Path, help="Replace a .json or .jsonl file on success")
    args = parser.parse_args()
    if args.warn_on_timeout and not args.check:
        parser.error("--warn-on-timeout requires --check")
    if args.list_sources:
        for name, parts in sorted(SOURCES.items()):
            names = [key if key in parts else f"{key} (opt-in)" for key in available(name)]
            print(f"{name}: {', '.join(names)}")
        return 0
    if not args.source and (not args.check or args.collection):
        parser.error("choose a source or pass --check or --list-sources")
    if args.collection and args.collection not in available(args.source):
        parser.error(f"unknown collection, choose from {', '.join(available(args.source))}")
    if args.output and args.output.suffix not in {".json", ".jsonl"}:
        parser.error("output must end in .json or .jsonl")
    logger = logging.getLogger("scrapy.core.downloader.handlers._base_streaming")
    logger.addFilter(_keep_diagnostic)
    try:
        if args.check:
            return asyncio.run(check(args.source, args.collection, args.warn_on_timeout))
        records = asyncio.run(discover(args.source, args.collection))
        data = serialize(
            records,
            pretty=bool(args.output and args.output.suffix == ".json"),
            minimal=args.minimal,
        )
        if args.output:
            write_snapshot(args.output, data)
        else:
            sys.stdout.write(data)
    except (OSError, ValueError) as exc:
        print(f"Discovery failed: {exc}", file=sys.stderr)
        return 1
    finally:
        logger.removeFilter(_keep_diagnostic)
    return 0
