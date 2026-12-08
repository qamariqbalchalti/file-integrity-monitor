"""Quick demo: build a throwaway directory, take a baseline, tamper with
a file, and show the scan catching it.

Run from the project root:
    python examples/demo.py
"""

import os
import shutil
import subprocess
import sys
import tempfile

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    result = subprocess.run(
        [sys.executable, "fim.py", *args],
        cwd=PROJECT_ROOT, capture_output=True, text=True,
    )
    print(f"$ fim.py {' '.join(args)}  (exit {result.returncode})")
    print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result


def main():
    demo_dir = tempfile.mkdtemp(prefix="fim-demo-")
    print(f"Demo directory: {demo_dir}\n")
    try:
        with open(os.path.join(demo_dir, "config.ini"), "w") as f:
            f.write("[server]\nport = 8080\n")
        with open(os.path.join(demo_dir, "notes.txt"), "w") as f:
            f.write("do not touch\n")

        run("init", demo_dir)
        run("scan", demo_dir)

        print("--- An attacker edits config.ini and deletes notes.txt ---\n")
        with open(os.path.join(demo_dir, "config.ini"), "w") as f:
            f.write("[server]\nport = 8080\nbackdoor = true\n")
        os.unlink(os.path.join(demo_dir, "notes.txt"))
        with open(os.path.join(demo_dir, "malware.sh"), "w") as f:
            f.write("#!/bin/sh\necho pwned\n")

        result = run("scan", demo_dir)
        assert result.returncode == 1, "scan should exit 1 when changes are found"
        print("Demo complete: the tampering was detected. ✅")
    finally:
        shutil.rmtree(demo_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
