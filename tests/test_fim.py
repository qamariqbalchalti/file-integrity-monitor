"""Tests for the File Integrity Monitor.

Run from the project root with:
    python -m unittest discover -s tests -v
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fim.baseline import create_baseline, load_baseline, save_baseline
from fim.hashing import SUPPORTED_ALGORITHMS, file_fingerprint, hash_file
from fim.scanner import is_clean, scan_directory


class TestHashing(unittest.TestCase):
    def test_hash_is_stable(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("hello world")
            path = f.name
        try:
            self.assertEqual(hash_file(path), hash_file(path))
            self.assertEqual(len(hash_file(path)), 64)  # sha256 hex length
        finally:
            os.unlink(path)

    def test_hash_changes_with_content(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("version one")
            path = f.name
        try:
            first = hash_file(path)
            with open(path, "w") as f:
                f.write("version two")
            self.assertNotEqual(first, hash_file(path))
        finally:
            os.unlink(path)

    def test_unsupported_algorithm_rejected(self):
        with self.assertRaises(ValueError):
            hash_file(__file__, algorithm="not-a-hash")

    def test_all_supported_algorithms(self):
        for algo in SUPPORTED_ALGORITHMS:
            digest = hash_file(__file__, algorithm=algo)
            self.assertTrue(digest)


class TestBaselineAndScan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(os.path.join(self.tmp, "a.txt"), "w") as f:
            f.write("alpha")
        with open(os.path.join(self.tmp, "b.txt"), "w") as f:
            f.write("beta")
        os.mkdir(os.path.join(self.tmp, "sub"))
        with open(os.path.join(self.tmp, "sub", "c.txt"), "w") as f:
            f.write("gamma")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_clean_scan_after_init(self):
        baseline = create_baseline(self.tmp)
        results = scan_directory(self.tmp, baseline)
        self.assertTrue(is_clean(results))
        self.assertEqual(results["counts"]["unchanged"], 3)

    def test_modified_file_detected(self):
        baseline = create_baseline(self.tmp)
        with open(os.path.join(self.tmp, "a.txt"), "w") as f:
            f.write("alpha — edited")
        results = scan_directory(self.tmp, baseline)
        self.assertFalse(is_clean(results))
        self.assertEqual(results["modified"], ["a.txt"])

    def test_added_and_deleted_detected(self):
        baseline = create_baseline(self.tmp)
        os.unlink(os.path.join(self.tmp, "b.txt"))
        with open(os.path.join(self.tmp, "new.txt"), "w") as f:
            f.write("brand new")
        results = scan_directory(self.tmp, baseline)
        self.assertEqual(results["deleted"], ["b.txt"])
        self.assertEqual(results["added"], ["new.txt"])

    def test_baseline_round_trip(self):
        baseline = create_baseline(self.tmp)
        path = os.path.join(self.tmp, "baseline.json")
        save_baseline(baseline, path)
        loaded = load_baseline(path)
        self.assertEqual(loaded["files"], baseline["files"])
        self.assertEqual(loaded["directory"], baseline["directory"])

    def test_excluded_patterns_skipped(self):
        with open(os.path.join(self.tmp, "debug.log"), "w") as f:
            f.write("noise")
        baseline = create_baseline(self.tmp, excludes=("*.log",))
        self.assertNotIn("debug.log", baseline["files"])

    def test_fingerprint_records_size(self):
        fp = file_fingerprint(os.path.join(self.tmp, "a.txt"))
        self.assertEqual(fp["size"], 5)
        self.assertEqual(fp["algorithm"], "sha256")


class TestCLI(unittest.TestCase):
    def test_cli_init_scan_exit_codes(self):
        import subprocess

        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        target = tempfile.mkdtemp()
        try:
            with open(os.path.join(target, "x.txt"), "w") as f:
                f.write("data")
            init = subprocess.run(
                [sys.executable, "fim.py", "init", target],
                cwd=project_root, capture_output=True, text=True,
            )
            self.assertEqual(init.returncode, 0, init.stderr)
            clean = subprocess.run(
                [sys.executable, "fim.py", "scan", target],
                cwd=project_root, capture_output=True, text=True,
            )
            self.assertEqual(clean.returncode, 0, clean.stdout)
            with open(os.path.join(target, "x.txt"), "a") as f:
                f.write("tampered")
            dirty = subprocess.run(
                [sys.executable, "fim.py", "scan", target],
                cwd=project_root, capture_output=True, text=True,
            )
            self.assertEqual(dirty.returncode, 1)
            self.assertIn("x.txt", dirty.stdout)
        finally:
            shutil.rmtree(target, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
