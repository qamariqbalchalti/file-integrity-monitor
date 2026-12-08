"""File hashing helpers.

Files are read in chunks so even very large files (ISOs, disk images,
database files) can be hashed without loading them into memory.
"""

from __future__ import annotations

import hashlib
import os

SUPPORTED_ALGORITHMS = ("sha256", "sha512", "sha1", "md5")
DEFAULT_ALGORITHM = "sha256"
CHUNK_SIZE = 1024 * 1024  # 1 MiB


def hash_file(path: str, algorithm: str = DEFAULT_ALGORITHM) -> str:
    """Return the hex digest of *path* using *algorithm*.

    Raises:
        ValueError: if the algorithm is not supported.
        OSError: if the file cannot be read.
    """
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise ValueError(
            f"Unsupported algorithm {algorithm!r}. "
            f"Choose one of: {', '.join(SUPPORTED_ALGORITHMS)}"
        )
    hasher = hashlib.new(algorithm)
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def file_fingerprint(path: str, algorithm: str = DEFAULT_ALGORITHM) -> dict:
    """Return a small fingerprint dict for one file.

    Besides the hash it records size and modification time, so a scan
    can cheaply skip re-hashing files whose size and mtime are unchanged
    (with a full hash re-check available via ``verify``).
    """
    stat = os.stat(path)
    return {
        "hash": hash_file(path, algorithm),
        "size": stat.st_size,
        "mtime": stat.st_mtime,
        "algorithm": algorithm,
    }
