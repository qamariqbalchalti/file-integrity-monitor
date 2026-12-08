"""Reporting: human-readable terminal output and machine-readable JSON."""

from __future__ import annotations

import json

# ANSI colours (disabled automatically when output is not a terminal).
COLORS = {
    "added": "\033[33m",     # yellow
    "modified": "\033[31m",  # red
    "deleted": "\033[35m",   # magenta
    "unchanged": "\033[32m", # green
    "unreadable": "\033[36m",# cyan
    "reset": "\033[0m",
    "bold": "\033[1m",
}


def _colour(name: str, enabled: bool) -> str:
    return COLORS[name] if enabled else ""


def format_report(results: dict, use_colour: bool = True) -> str:
    """Render a scan result as a readable multi-line report string."""
    counts = results["counts"]
    lines = [
        f"{_colour('bold', use_colour)}File Integrity Scan — {results['directory']}{_colour('reset', use_colour)}",
        f"Scanned at: {results['scanned_at']}  |  Algorithm: {results['algorithm']}",
        "",
        f"  Unchanged:  {counts['unchanged']}",
        f"  {_colour('added', use_colour)}Added:      {counts['added']}{_colour('reset', use_colour)}",
        f"  {_colour('modified', use_colour)}Modified:   {counts['modified']}{_colour('reset', use_colour)}",
        f"  {_colour('deleted', use_colour)}Deleted:    {counts['deleted']}{_colour('reset', use_colour)}",
        f"  Unreadable: {counts['unreadable']}",
        f"  Total files scanned: {counts['total']}",
    ]
    for category in ("added", "modified", "deleted", "unreadable"):
        entries = results[category]
        if not entries:
            continue
        lines.append("")
        lines.append(
            f"{_colour(category, use_colour)}{category.upper()} ({len(entries)}):{_colour('reset', use_colour)}"
        )
        for entry in entries:
            lines.append(f"  {category[0].upper()}  {entry}")
    if counts["added"] == counts["modified"] == counts["deleted"] == 0:
        lines.append("")
        lines.append(
            f"{_colour('unchanged', use_colour)}✓ No changes detected — directory matches the baseline.{_colour('reset', use_colour)}"
        )
    else:
        lines.append("")
        lines.append(
            f"{_colour('modified', use_colour)}⚠ Changes detected! Investigate before trusting these files.{_colour('reset', use_colour)}"
        )
    return "\n".join(lines)


def write_json_report(results: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, sort_keys=True)
