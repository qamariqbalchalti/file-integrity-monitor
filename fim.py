#!/usr/bin/env python3
"""Entry point for the File Integrity Monitor.

Usage:
    python fim.py init  /path/to/dir
    python fim.py scan  /path/to/dir
    python fim.py watch /path/to/dir --interval 30
    python fim.py verify /path/to/dir

See README.md for the full guide.
"""

import sys

from fim.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
