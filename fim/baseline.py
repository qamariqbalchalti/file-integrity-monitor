"""Baseline handling: create, save and load snapshots of a directory.

A baseline is a JSON document mapping each file's path (relative to the
monitored directory) to its fingerprint (hash, size, mtime). It also
records metadata: when it was taken, which directory it covers and which
hash algorithm was used.
"""

from __future__ import annotations

import fnmatch
import json
import os
from datetime import datetime, timezone

from .hashing import DEFAULT_ALGORITHM, file_fingerprint

DEFAULT_BASELINE_NAME = ".fim-baseline.json"
DEFAULT_EXCLUDES = (".fim-baseline.json", "*.tmp", "*.swp", "__pycache__")


def _is_excluded(rel_path: str, excludes: tuple[str, ...]) -> bool:
    """True if *rel_path* matches any glob in *excludes* (or is inside an excluded dir)."""
    parts = rel_path.split(os.sep)
    for pattern in excludes:
        if fnmatch.fnmatch(rel_path, pattern) or fnmatch.fnmatch(
            os.path.basename(rel_path), pattern
        ):
            return True
        # Exclude whole directories, e.g. ".git" excludes ".git/config".
        if any(fnmatch.fnmatch(part, pattern) for part in parts[:-1]):
            return True
    return False


def create_baseline(
    directory: str,
    algorithm: str = DEFAULT_ALGORITHM,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
) -> dict:
    """Walk *directory* and fingerprint every file. Returns the baseline dict."""
    directory = os.path.abspath(directory)
    files: dict[str, dict] = {}
    for root, dirnames, filenames in os.walk(directory):
        # Skip hidden directories such as .git (unless the user monitors them
        # explicitly by pointing at them directly).
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            full_path = os.path.join(root, name)
            rel_path = os.path.relpath(full_path, directory)
            if _is_excluded(rel_path, excludes):
                continue
            if os.path.islink(full_path):
                continue  # symlinks are not fingerprinted by default
            try:
                files[rel_path] = file_fingerprint(full_path, algorithm)
            except OSError:
                # Unreadable file (permissions, vanishing temp file, ...):
                # record it as unreadable instead of crashing the whole run.
                files[rel_path] = {"hash": None, "size": None, "mtime": None,
                                   "algorithm": algorithm, "error": "unreadable"}
    return {
        "fim_version": "1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "directory": directory,
        "algorithm": algorithm,
        "excludes": list(excludes),
        "files": files,
    }


def save_baseline(baseline: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(baseline, handle, indent=2, sort_keys=True)


def load_baseline(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as handle:
        baseline = json.load(handle)
    if "files" not in baseline or "directory" not in baseline:
        raise ValueError(f"{path!r} does not look like a FIM baseline file.")
    return baseline


def baseline_path_for(directory: str, explicit: str | None = None) -> str:
    """Where the baseline for *directory* lives (explicit path wins)."""
    if explicit:
        return os.path.abspath(explicit)
    return os.path.join(os.path.abspath(directory), DEFAULT_BASELINE_NAME)
