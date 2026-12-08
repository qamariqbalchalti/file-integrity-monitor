"""Scanning: compare a live directory against its baseline.

Result categories
-----------------
- ``added``    — file exists now, was not in the baseline.
- ``modified`` — file exists in both, but hash (or size/mtime) changed.
- ``deleted``  — file was in the baseline, is gone now.
- ``unchanged``— file matches the baseline.
- ``unreadable``— file could not be hashed this time (permissions, etc.).
"""

from __future__ import annotations

import os

from .baseline import DEFAULT_EXCLUDES, create_baseline
from .hashing import DEFAULT_ALGORITHM


def scan_directory(
    directory: str,
    baseline: dict,
    algorithm: str | None = None,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
    quick: bool = False,
) -> dict:
    """Compare *directory* with *baseline* and return a results dict.

    With ``quick=True`` a file whose size and mtime match the baseline is
    trusted without re-hashing (fast for huge trees). With ``quick=False``
    (default) every file is fully re-hashed — the safe option.
    """
    algorithm = algorithm or baseline.get("algorithm", DEFAULT_ALGORITHM)
    current = create_baseline(directory, algorithm=algorithm, excludes=excludes)
    old_files = baseline["files"]
    new_files = current["files"]

    added, modified, deleted, unchanged, unreadable = [], [], [], [], []
    for rel_path, old in old_files.items():
        if rel_path not in new_files:
            deleted.append(rel_path)
            continue
        new = new_files[rel_path]
        if new.get("error") or old.get("error"):
            unreadable.append(rel_path)
            continue
        if quick and new["size"] == old["size"] and new["mtime"] == old["mtime"]:
            unchanged.append(rel_path)
        elif new["hash"] == old["hash"]:
            unchanged.append(rel_path)
        else:
            modified.append(rel_path)

    for rel_path in new_files:
        if rel_path not in old_files:
            added.append(rel_path)

    return {
        "directory": os.path.abspath(directory),
        "scanned_at": current["created_at"],
        "algorithm": algorithm,
        "counts": {
            "added": len(added),
            "modified": len(modified),
            "deleted": len(deleted),
            "unchanged": len(unchanged),
            "unreadable": len(unreadable),
            "total": len(new_files),
        },
        "added": sorted(added),
        "modified": sorted(modified),
        "deleted": sorted(deleted),
        "unchanged": sorted(unchanged),
        "unreadable": sorted(unreadable),
    }


def is_clean(results: dict) -> bool:
    """True when nothing changed and nothing is unreadable."""
    counts = results["counts"]
    return counts["added"] == 0 and counts["modified"] == 0 and counts["deleted"] == 0
