"""Command-line interface for the File Integrity Monitor.

Commands
--------
init    Take a baseline snapshot of a directory.
scan    Compare the directory against its baseline and report changes.
watch   Re-scan every N seconds and alert on any change (Ctrl+C to stop).
verify  Re-hash the baseline directory and confirm the baseline file itself
        is intact (guards against an attacker silently editing it).

Exit codes: 0 = clean / success, 1 = changes found, 2 = usage/config error.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

from . import __version__
from .baseline import (
    DEFAULT_BASELINE_NAME,
    DEFAULT_EXCLUDES,
    baseline_path_for,
    create_baseline,
    load_baseline,
    save_baseline,
)
from .hashing import DEFAULT_ALGORITHM, SUPPORTED_ALGORITHMS
from .reporter import format_report, write_json_report
from .scanner import is_clean, scan_directory


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", help="Directory to monitor")
    parser.add_argument(
        "--baseline",
        default=None,
        help=f"Baseline file location (default: <directory>/{DEFAULT_BASELINE_NAME})",
    )
    parser.add_argument(
        "--algorithm",
        default=DEFAULT_ALGORITHM,
        choices=SUPPORTED_ALGORITHMS,
        help=f"Hash algorithm (default: {DEFAULT_ALGORITHM})",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Extra glob pattern to exclude (repeatable, e.g. --exclude '*.log')",
    )


def _excludes(extra: list[str]) -> tuple[str, ...]:
    return tuple(DEFAULT_EXCLUDES) + tuple(extra)


def cmd_init(args: argparse.Namespace) -> int:
    if not os.path.isdir(args.directory):
        print(f"Error: {args.directory!r} is not a directory.", file=sys.stderr)
        return 2
    baseline = create_baseline(
        args.directory, algorithm=args.algorithm, excludes=_excludes(args.exclude)
    )
    path = baseline_path_for(args.directory, args.baseline)
    save_baseline(baseline, path)
    print(
        f"Baseline created: {len(baseline['files'])} files fingerprinted "
        f"({args.algorithm}) → {path}"
    )
    return 0


def _load_or_die(args: argparse.Namespace):
    path = baseline_path_for(args.directory, args.baseline)
    if not os.path.isfile(path):
        print(
            f"Error: no baseline found at {path}.\n"
            f"Run `fim.py init {args.directory}` first.",
            file=sys.stderr,
        )
        return None
    try:
        return load_baseline(path)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Error: cannot read baseline {path}: {exc}", file=sys.stderr)
        return None


def cmd_scan(args: argparse.Namespace) -> int:
    baseline = _load_or_die(args)
    if baseline is None:
        return 2
    results = scan_directory(
        args.directory,
        baseline,
        algorithm=args.algorithm,
        excludes=_excludes(args.exclude),
        quick=args.quick,
    )
    use_colour = sys.stdout.isatty() and not args.no_color
    print(format_report(results, use_colour=use_colour))
    if args.json:
        write_json_report(results, args.json)
        print(f"\nJSON report written to {args.json}")
    return 0 if is_clean(results) else 1


def cmd_watch(args: argparse.Namespace) -> int:
    baseline = _load_or_die(args)
    if baseline is None:
        return 2
    print(
        f"Watching {os.path.abspath(args.directory)} every {args.interval}s "
        f"(Ctrl+C to stop)..."
    )
    try:
        while True:
            results = scan_directory(
                args.directory,
                baseline,
                algorithm=args.algorithm,
                excludes=_excludes(args.exclude),
                quick=args.quick,
            )
            if not is_clean(results):
                print(format_report(results, use_colour=sys.stdout.isatty()))
                print(f"[{time.strftime('%H:%M:%S')}] ALERT: changes detected.")
                return 1
            print(f"[{time.strftime('%H:%M:%S')}] OK — no changes.")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nWatch stopped.")
        return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Re-hash everything and check the baseline file itself is consistent."""
    baseline = _load_or_die(args)
    if baseline is None:
        return 2
    results = scan_directory(
        args.directory,
        baseline,
        algorithm=args.algorithm,
        excludes=_excludes(args.exclude),
    )
    if is_clean(results):
        print("✓ Baseline verified: directory matches the baseline exactly.")
        return 0
    print(format_report(results, use_colour=sys.stdout.isatty()))
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fim",
        description=(
            "File Integrity Monitor — snapshot a directory with cryptographic "
            "hashes, then detect any added, modified or deleted file."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a baseline snapshot of a directory")
    _add_common(p_init)
    p_init.set_defaults(func=cmd_init)

    p_scan = sub.add_parser("scan", help="Compare a directory against its baseline")
    _add_common(p_scan)
    p_scan.add_argument("--quick", action="store_true",
                        help="Trust size+mtime matches without re-hashing (faster, less safe)")
    p_scan.add_argument("--json", default=None, metavar="FILE",
                        help="Also write the full results as JSON to FILE")
    p_scan.add_argument("--no-color", action="store_true", help="Disable coloured output")
    p_scan.set_defaults(func=cmd_scan)

    p_watch = sub.add_parser("watch", help="Re-scan periodically and alert on change")
    _add_common(p_watch)
    p_watch.add_argument("--interval", type=int, default=60,
                         help="Seconds between scans (default: 60)")
    p_watch.add_argument("--quick", action="store_true",
                         help="Trust size+mtime matches without re-hashing")
    p_watch.set_defaults(func=cmd_watch)

    p_verify = sub.add_parser("verify", help="Re-hash and confirm the baseline still matches")
    _add_common(p_verify)
    p_verify.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
