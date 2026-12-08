# 🛡️ File Integrity Monitor (FIM)

A lightweight, Tripwire-style **file integrity monitor** written in pure Python (standard library only, zero dependencies).

Take a cryptographic snapshot — a *baseline* — of any directory, then scan it later to find out instantly whether **any file was added, modified or deleted**. The same idea powers real tools used by SOC analysts and system administrators (Tripwire, AIDE, OSSEC/Wazuh) to catch intruders, ransomware and accidental changes to critical files.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

---

## Why this matters for cyber security

Attackers almost always change files: they drop a webshell, edit a config, replace a binary, or delete logs to cover their tracks. A file integrity monitor is one of the cheapest, most reliable ways to catch that:

- **Intrusion detection** — a new file in `/etc` or your web root that nobody created is a red flag.
- **Ransomware early warning** — mass file modifications show up in a single scan.
- **Change control** — prove that a production server's files are exactly what they should be.
- **Forensics** — a baseline taken *before* an incident tells you precisely what changed.

This project was built while studying cyber security — it is a practical, portfolio-ready implementation of a real blue-team tool.

## How it works

1. **`init`** walks a directory and records every file's SHA-256 hash (plus size and modification time) into a JSON baseline file.
2. **`scan`** re-hashes the directory and compares it against the baseline, reporting files as **added**, **modified**, **deleted** or **unchanged**.
3. **`watch`** re-scans on a schedule and alerts the moment something changes.
4. **`verify`** re-hashes everything and confirms the directory still matches the baseline exactly.

Files are hashed in 1 MiB chunks, so even multi-gigabyte files are handled without loading them into memory.

## Requirements

- Python **3.9+** (uses only the standard library — nothing to install)

## Quick start

```bash
# 1. Take a baseline snapshot of a directory you want to protect
python fim.py init /etc/myapp

# 2. Scan it any time later — exit code 0 means clean, 1 means changes found
python fim.py scan /etc/myapp

# 3. Watch it continuously (checks every 60 seconds by default)
python fim.py watch /etc/myapp --interval 30
```

## Usage

```
fim.py init   <directory> [--algorithm sha256|sha512|sha1|md5] [--baseline FILE] [--exclude PATTERN]
fim.py scan   <directory> [--quick] [--json report.json] [--no-color]
fim.py watch  <directory> [--interval SECONDS] [--quick]
fim.py verify <directory>
```

### Examples

```bash
# Baseline your web root with SHA-512
python fim.py init /var/www/html --algorithm sha512

# Fast scan (trusts files whose size + mtime are unchanged)
python fim.py scan /var/www/html --quick

# Full scan + machine-readable JSON report for your SIEM / scripts
python fim.py scan /var/www/html --json scan-report.json
echo $?   # 0 = clean, 1 = changes detected

# Keep the baseline somewhere else (so it can't be tampered with together
# with the files it protects) and exclude log files from monitoring
python fim.py init /var/www/html \
    --baseline /root/baselines/webroot.json \
    --exclude '*.log'
python fim.py scan /var/www/html --baseline /root/baselines/webroot.json
```

### Example output

```
File Integrity Scan — /var/www/html
Scanned at: 2026-12-07T16:20:00+00:00  |  Algorithm: sha256

  Unchanged:  42
  Added:      1
  Modified:   1
  Deleted:    1
  Unreadable: 0
  Total files scanned: 44

ADDED (1):
  A  shell.php

MODIFIED (1):
  M  config.php

DELETED (1):
  D  index.html

⚠ Changes detected! Investigate before trusting these files.
```

## Exit codes

| Code | Meaning |
|------|---------|
| `0`  | Clean — no changes (or command succeeded) |
| `1`  | Changes detected |
| `2`  | Usage / configuration error (e.g. no baseline yet) |

## Running the tests

```bash
python -m unittest discover -s tests -v
```

## Try the demo

```bash
python examples/demo.py
```

It creates a throwaway directory, takes a baseline, tampers with a file, and shows the scan catching it.

## Project structure

```
file-integrity-monitor/
├── fim.py              # CLI entry point
├── fim/
│   ├── __init__.py
│   ├── cli.py          # argparse interface (init / scan / watch / verify)
│   ├── baseline.py     # create, save and load baseline snapshots
│   ├── scanner.py      # compare a directory against its baseline
│   ├── hashing.py      # chunked file hashing (sha256 / sha512 / sha1 / md5)
│   └── reporter.py     # terminal + JSON reports
├── tests/
│   └── test_fim.py     # unit tests incl. end-to-end CLI exit codes
└── examples/
    └── demo.py         # self-contained tamper-detection demo
```

## Good practice

- **Store the baseline somewhere safe.** A baseline kept inside the directory it protects can be edited by the same attacker who edits the files. Keep a copy offline or on read-only media.
- **Take the baseline from a known-clean state** — ideally right after installation, before the system is exposed.
- **Re-baseline deliberately** after legitimate changes (updates, deployments), and record *why* in version control.
- **Run scans on a schedule** (e.g. a cron job) and alert on a non-zero exit code.

## ⚠️ Ethical use

This tool is for **defensive security only**: monitoring systems and files **you own or are authorised to administer**. It must not be used to profile, tamper with, or surveil systems belonging to others. If you are learning, practise on your own machine or a virtual machine you control.

## License

MIT — see [LICENSE](LICENSE).

---

Built by **Qamar Iqbal** — Cyber Security student, COMSATS University Islamabad.
