# Team 8 – File Integrity Monitoring (FIM) System

A lightweight File Integrity Monitor written in Python. It records a trusted **baseline** of the files in one or more folders (SHA-256 hash, size, permissions), stores it in a SQLite database, then rescans on a fixed interval and raises a **security alert** whenever a file is added, deleted or modified.

The project also includes a safe, menu-driven **attack simulator** for live demonstrations and an automated **experiment harness** that measures what the monitor detects and how quickly.

---

## Table of contents

1. [Features](#features)
2. [How it works](#how-it-works)
3. [Project structure](#project-structure)
4. [Requirements](#requirements)
5. [Configuration](#configuration)
6. [Usage](#usage)
7. [Alerts and risk levels](#alerts-and-risk-levels)
8. [Database schema](#database-schema)
9. [Attack simulator](#attack-simulator)
10. [Automated experiments](#automated-experiments)
11. [Detection coverage](#detection-coverage)
12. [Known limitations](#known-limitations)
13. [Module reference](#module-reference)

---

## Features

- **SHA-256 content hashing** read in 64 KB chunks, so large files don't need to fit in memory.
- **Metadata tracking** of file size and Unix-style permission bits.
- **Tamper-resistant comparison**: timestamps are deliberately ignored, so an attacker who edits a file and then restores its original modification time is still caught by the hash.
- **Recursive scanning** of any number of target directories.
- **Configurable exclusions** by directory name, file name, or file extension/suffix.
- **SQLite persistence** for both the baseline and a history of every alert raised.
- **Risk classification** (HIGH / LOW) for each event.
- **Realtime polling loop** with a configurable interval.
- **Attack simulator** covering 10 tampering scenarios.
- **Experiment harness** that runs 11 test cases in isolated temporary folders and saves a JSON report.

---

## How it works

```
        ┌──────────────────────┐
        │ exclude_config.json  │  targets + exclusions
        └──────────┬───────────┘
                   ▼
   ┌───────────────────────────────┐
   │ scanner.scan_directories()    │  os.walk → skip excluded dirs/files
   │   └─ hasher.get_file_record() │  SHA-256, size, mtime, permissions
   └──────────┬────────────────────┘
              │ { "/abs/path": {hash, size_bytes, ...}, ... }
              ▼
   ┌────────────────────────┐        first run / --init-baseline
   │ db.save_baseline_to_db │ ◄───────────────────────────────
   └──────────┬─────────────┘
              ▼
   ┌───────────────────────────────────────────┐
   │ main.run_realtime_monitor (every N secs)  │
   │   1. scan again                           │
   │   2. Compare.compare_scans(baseline, now) │
   │   3. classify risk, print alert           │
   │   4. db.save_alert()                      │
   └───────────────────────────────────────────┘
```

1. **Baseline** – The first scan records every non-excluded regular file under each target directory. Symbolic links are skipped. The result is saved to the `baseline` table.
2. **Monitor** – Every `--interval` seconds the folders are scanned again and compared with the baseline:
   - a path present now but not in the baseline → **ADDED**
   - a path in the baseline but missing now → **DELETED**
   - a path in both whose fields differ → **MODIFIED** (the changed fields are listed)
3. **Comparison rules** – `Compare.py` compares every field in the record *except* `last_modified`, `last_modified_ns` and `inode`. Those change for harmless reasons (a file being touched or rewritten with identical content), so they are not treated as security events. Because the comparison uses the union of all field names, any new field added to the scanner record later is compared automatically.
4. **Alerting** – Each change is printed as a security alert block and written to the `alerts` table.

---

## Project structure

```
team8_project_repo/
├── main.py                    # Entry point: CLI, baseline creation, realtime loop
├── Compare.py                 # Baseline vs. current scan comparison and text report
├── fim.db                     # SQLite database (created automatically)
├── scanner/
│   ├── __init__.py            # Makes scanner/ a package
│   ├── scanner.py             # Recursive directory walk
│   ├── hasher.py              # SHA-256 hashing and per-file metadata record
│   ├── exclusions.py          # Config loading and skip rules
│   ├── db.py                  # SQLite baseline and alert storage
│   └── exclude_config.json    # Targets and exclusions
└── attack_file/
    ├── attack_demo.py         # Interactive attack simulator
    ├── demo_data.txt          # Sample "sensitive" file being protected
    └── run_experiments.py     # Automated detection test harness
```

> `run_experiments.py` finds the repo as `Path(__file__).parent.parent`, so it must stay inside `attack_file/`, one level below the folder containing `main.py`.

---

## Requirements

- **Python 3.8+** (the hasher uses the `:=` walrus operator)
- No third-party packages – only the standard library (`hashlib`, `sqlite3`, `os`, `argparse`, `json`, `pathlib`, `subprocess`, …)
- Works on **Windows, Linux and macOS**. The simulator's read-only option (7) is Windows-specific.

---

## Configuration

All settings live in `scanner/exclude_config.json`:

```json
{
    "target_directories": [
        "team8_project_repo/attack_file"
    ],
    "excluded_directories": [".git", "__pycache__", ".venv"],
    "excluded_files": ["baseline.json", "baseline.db", "fim.db"],
    "excluded_extensions": [".tmp", ".swp", ".log", ".db", "-wal", "-journal"]
}
```

| Key | Meaning |
|---|---|
| `target_directories` | Folders to monitor recursively. |
| `excluded_directories` | Directory **names** (not paths) pruned anywhere in the tree. |
| `excluded_files` | Exact file **names** to ignore anywhere in the tree. |
| `excluded_extensions` | Any file whose name **ends with** one of these strings is ignored. Because it's a suffix match, it also catches SQLite side files such as `fim.db-wal` and `fim.db-journal`. |

> **Important – relative paths:** relative entries in `target_directories` are resolved against the **current working directory**, not the repo. Because the commands in [Usage](#usage) are run **inside** `team8_project_repo/`, the target should be written relative to that folder, i.e. `"attack_file"` rather than `"team8_project_repo/attack_file"`. If a target folder doesn't exist, `os.walk` silently returns nothing and you'll get an empty baseline with no error. Use absolute paths to avoid this.

The config path itself is fixed at `scanner/exclude_config.json` relative to `main.py`. If it is missing, the program prints an error and exits with code 1.

---

## Usage

Run all commands **inside the `team8_project_repo` folder**:

```bash
cd team8_project_repo
```

### Start monitoring (creates a baseline automatically if none exists)

```bash
python main.py
```

### Force a fresh baseline (then exit)

```bash
python main.py --init-baseline
```

Use this after making intentional, legitimate changes to the monitored files.

### Change the scan interval

```bash
python main.py --interval 2
```

### Test all the files automatically

Another way to test the whole system is to go to the `attack_file` folder from inside `team8_project_repo` and run the experiments script:

```bash
cd attack_file
python run_experiments.py
```

This runs all 11 attack scenarios automatically and reports which ones the FIM detected. See [Automated experiments](#automated-experiments) for details.

### Command-line options

| Option | Default | Description |
|---|---|---|
| `--init-baseline` | off | Rescan and write the baseline to the database, then exit. |
| `--interval N` | `5` | Seconds between scans in monitoring mode. |

Press **Ctrl+C** to stop monitoring.

---

## Alerts and risk levels

When changes are found, a header is printed followed by one block per change:

```
[ALERT - 2026-11-19 18-49:12 Integrity Violation Detected!]

========== SECURITY ALERT ==========
Timestamp: 2026-11-19 18-49:12
Risk Level: HIGH
EVENT: MODIFIED
File: /home/user/team8_project_repo/attack_file/demo_data.txt
=================================
```

| Event | Risk | Rationale |
|---|---|---|
| `MODIFIED` | **HIGH** | Content or permissions of a trusted file changed. |
| `DELETED` | **HIGH** | A trusted file disappeared (deleted, renamed away, or became unreadable). |
| `ADDED` | **LOW** | A new, unknown file appeared. |

Every alert is also stored in the `alerts` table of the database.

---

## Database schema

The database is a single SQLite file, `fim.db`, created in the repo folder.

### `baseline`

| Column | Type | Notes |
|---|---|---|
| `file_path` | TEXT, primary key | Absolute path |
| `sha256_hash` | TEXT | Hex digest |
| `size_bytes` | INTEGER | |
| `permissions` | TEXT | e.g. `0o644` |
| `last_modified` | REAL | Stored as a readable `YYYY-MM-DD HH:MM:SS` string; informational only |
| `recorded_at` | TIMESTAMP | Defaults to insertion time |

### `alerts` (created on first alert)

| Column | Type |
|---|---|
| `id` | INTEGER, autoincrement primary key |
| `timestamp` | TEXT |
| `risk` | TEXT |
| `event` | TEXT |
| `filepath` | TEXT |

Inspect it with:

```bash
sqlite3 fim.db "SELECT * FROM alerts ORDER BY id DESC LIMIT 20;"
```

---

## Attack simulator

`attack_file/attack_demo.py` is an interactive menu that performs harmless tampering on `demo_data.txt` (and a few named demo files in the same folder) so you can watch the monitor react live. It only touches its own demo files and bypasses no privileges.

```bash
# Terminal 1 – start the monitor (inside team8_project_repo)
cd team8_project_repo
python main.py --interval 2

# Terminal 2 – run the simulator (inside team8_project_repo)
cd team8_project_repo
python attack_file/attack_demo.py
```

| # | Action | What it simulates | Expected FIM result |
|---|---|---|---|
| 0 | Reset demo files | Restore `balance=1000`, remove extra demo files | Clears earlier alerts if files match the baseline again |
| 1 | Modify balance | `1000 → 9000`, **same file size** | MODIFIED (hash) |
| 2 | Append fake transaction | Injected record | MODIFIED (hash, size) |
| 3 | Clear file content | File emptied but still exists | MODIFIED (hash, size) |
| 4 | Delete target file | File removed | DELETED |
| 5 | Rename target file | `demo_data.txt → demo_data_renamed.txt` | DELETED + ADDED |
| 6 | Create unexpected file | `demo_added.txt` appears | ADDED |
| 7 | Toggle read-only (Windows) | Attribute change, content unchanged | MODIFIED (permissions) |
| 8 | Change timestamp only | mtime moved back one day | **No alert** (by design) |
| 9 | Modify + restore timestamp | Anti-forensics: edit then hide the mtime | MODIFIED (hash still differs) |
| 10 | Copy data locally | Duplicate into `demo_copied.txt` | ADDED |
| 11 | Show status | Prints size, mtime, SHA-256 and content | – |
| Q | Quit | | |

Option 9 is the key demonstration: a monitor that relies on timestamps would miss it, but content hashing does not.

---

## Automated experiments

`run_experiments.py` runs 11 scenarios end to end. For each case it:

1. creates a fresh temporary folder containing `demo_data.txt`,
2. launches the FIM in a subprocess with a **1 s** scan interval and its own temporary database,
3. waits for the monitoring loop to start, then performs the action,
4. watches the output for up to **3 s**, records which changes were reported and how long the first alert took,
5. marks the case PASS if the reported changes exactly match the expected ones.

```bash
cd team8_project_repo/attack_file
python run_experiments.py
```

Results are printed as a table and saved in full (including the FIM's raw output) to `fim_results_<random>.json` in the current directory (`attack_file/`). The exit code is `0` only if every case passes.

> **Required change before running.** The harness parses the compact report produced by `Compare.format_changes()` (lines such as `MODIFIED  /path/file` and `1 change(s): 1 modified`). `main.py` imports that function but does not currently print it, so 9 of the 11 cases fail with *"FIM started an alert but did not finish printing it."* Add one line in `run_realtime_monitor`, directly after the `[ALERT …]` header:
>
> ```python
> print(f"\n[ALERT - {timestamp} Integrity Violation Detected!]")
> print(format_changes(changes))   # add this line
> ```
>
> With that line added, all **11/11** cases pass.

---

## Detection coverage

| Scenario | Detected? | How |
|---|---|---|
| Same-size content edit | ✅ | SHA-256 |
| Appended data | ✅ | SHA-256, size |
| File emptied | ✅ | SHA-256, size |
| File deleted | ✅ | Path missing |
| File renamed | ✅ | DELETED old path + ADDED new path |
| New file created | ✅ | New path |
| Permissions / read-only changed | ✅ | Permission bits |
| Edit with original mtime restored | ✅ | SHA-256 |
| Local copy of data | ✅ | New path |
| Timestamp-only change | ➖ Ignored by design | `last_modified` excluded |
| Symbolic links | ❌ | Skipped by the scanner |
| Change that is reverted between two scans | ❌ | Polling only sees state at scan time |

---

## Known limitations

- **Polling, not event-driven.** A change made and reverted within one interval is invisible. Detection latency is up to `--interval` seconds.
- **Alerts repeat every scan.** The baseline isn't updated after an alert, so the same change is reported (and saved to `alerts`) on every interval until the file is restored or `--init-baseline` is run.
- **Re-baselining doesn't remove stale rows.** `--init-baseline` uses `INSERT OR REPLACE`, so files that were deleted before re-baselining stay in the `baseline` table and keep raising DELETED alerts. Delete the database file (or clear the table) for a truly fresh baseline.
- **Unreadable files look deleted.** If a file can't be opened (permissions, lock), it prints `Unable to access` and is left out of the scan, which then reports it as DELETED.
- **The baseline is not itself protected.** Anyone who can write `fim.db` can alter the trusted hashes. In production, store it on read-only or separate media, or sign it.
- **Windows permissions.** `permissions` reflects only the read-only attribute on Windows, not NTFS ACLs.
- **Paths in the config are relative to the working directory**, and missing target folders fail silently (see [Configuration](#configuration)).
- **No owner/group tracking.** `uid`, `gid`, file type and link targets aren't recorded yet; `Compare.py` will compare them automatically once `hasher.py` adds them.
- **Minor:** the alert timestamp format is `%Y-%m-%d %H-%M:%S` (a dash between hour and minute instead of a colon).

---

## Module reference

### `main.py`
- `initialize_baseline(config, db_path)` – create the tables, scan, save, and return the baseline dict.
- `run_realtime_monitor(config, db_path, interval=5)` – load (or create) the baseline, then poll, compare, print and store alerts until Ctrl+C.
- `main()` – parse CLI arguments and load the config.

### `Compare.py`
- `compare_scans(baseline, current)` → list of `{"kind", "path", "details"}`; `details` is a list of `(field, old, new)` tuples for MODIFIED.
- `format_changes(changes)` → readable multi-line report with a summary count. Long values like hashes are shortened to 12 characters plus `...`.
- `IGNORED_FIELDS` – fields excluded from comparison.

### `scanner/scanner.py`
- `scan_directories(config)` → `{absolute_path: record}` for every non-excluded file.
- `save_results(results, output_file)` – write a scan to JSON (legacy / debugging).

### `scanner/hasher.py`
- `hash_file(path)` → SHA-256 hex digest (64 KB chunks).
- `get_file_record(path)` → `{"hash", "size_bytes", "last_modified", "permissions"}`, or `None` for symlinks, non-files or unreadable files.

### `scanner/exclusions.py`
- `load_config(path)` → dict from JSON.
- `should_skip_directory(name, config)` / `should_skip_file(name, config)` → bool.

### `scanner/db.py`
- `init_db(db_path)` – create the `baseline` table if needed.
- `save_baseline_to_db(records, db_path)` – upsert all records.
- `load_baseline_from_db(db_path)` → baseline dict in the same shape as a scan.
- `save_alert(db_path, timestamp, risk, event, filepath)` – create the `alerts` table if needed and insert one row.
