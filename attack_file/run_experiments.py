import json
import os
import queue
import re
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
SCAN_INTERVAL = 1
OBSERVATION_WINDOW = 3
STARTUP_TIMEOUT = 10

ALERT_ROW = re.compile(r"^(ADDED|DELETED|MODIFIED)\s+(.+)$")
ALERT_TOTAL = re.compile(r"^(\d+) change\(s\):")

MONITOR_CODE = """
import sys
from main import initialize_baseline, run_realtime_monitor

target, database, interval = sys.argv[1:]
config = {"target_directories": [target]}
initialize_baseline(config, database)
run_realtime_monitor(config, database, interval=int(interval))
"""


def append_record(path):
    with path.open("ab") as file:
        file.write(b"record=2\n")


def change_mtime(path):
    info = path.stat()
    one_day_ns = 86_400 * 1_000_000_000
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns - one_day_ns))


def edit_with_original_mtime(path):
    info = path.stat()
    path.write_bytes(b"balance=9000\n")
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))


def read_output(stream, output):
    for line in stream:
        output.put((time.monotonic(), line.rstrip("\r\n")))
    output.put((time.monotonic(), None))


def next_line(output, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise queue.Empty
    received_at, line = output.get(timeout=remaining)
    if line is None:
        raise RuntimeError("The FIM process exited unexpectedly.")
    return received_at, line


def run_case(name, action, expected):
    log = []
    reported = []
    elapsed = None
    error = None

    with tempfile.TemporaryDirectory(prefix="fim_experiment_") as workspace:
        workspace = Path(workspace)
        target = workspace / "monitored"
        target.mkdir()
        sample = target / "demo_data.txt"
        sample.write_bytes(b"balance=1000\n")
        sample.chmod(stat.S_IRUSR | stat.S_IWUSR)

        output = queue.Queue()
        with subprocess.Popen(
            [
                sys.executable, "-u", "-c", MONITOR_CODE,
                str(target), str(workspace / "baseline.db"), str(SCAN_INTERVAL),
            ],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        ) as monitor:
            reader = threading.Thread(
                target=read_output, args=(monitor.stdout, output), daemon=True
            )
            reader.start()

            try:
                deadline = time.monotonic() + STARTUP_TIMEOUT
                while True:
                    _, line = next_line(output, deadline)
                    log.append(line)
                    if "Starting realtime monitoring loop" in line:
                        break

                started_at = time.monotonic()
                action(sample)
                deadline = time.monotonic() + OBSERVATION_WINDOW
                first_alert_at = None

                while True:
                    received_at, line = next_line(output, deadline)
                    log.append(line)

                    if line.startswith("[ALERT"):
                        first_alert_at = received_at
                        reported = []

                    row = ALERT_ROW.match(line)
                    if first_alert_at is not None and row:
                        kind, path = row.groups()
                        reported.append(f"{kind} {Path(path).name}")

                    total = ALERT_TOTAL.match(line)
                    if first_alert_at is not None and total:
                        elapsed = round(first_alert_at - started_at, 3)
                        if len(reported) != int(total.group(1)):
                            raise RuntimeError("The alert output was incomplete.")
                        break

            except queue.Empty:
                if "started_at" not in locals():
                    error = "Timed out waiting for FIM to start."
                elif first_alert_at is not None:
                    error = "FIM started an alert but did not finish printing it."
            except (OSError, RuntimeError) as exc:
                error = str(exc)
            finally:
                if monitor.poll() is None:
                    monitor.terminate()
                try:
                    monitor.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    monitor.kill()
                    monitor.wait()
                reader.join(timeout=2)

                # Restore write permission if the permission case changed it.
                if sample.exists():
                    sample.chmod(stat.S_IRUSR | stat.S_IWUSR)

    return {
        "case": name,
        "expected": expected,
        "reported": reported,
        "seconds_to_alert": elapsed,
        "result": "PASS" if error is None and sorted(reported) == sorted(expected)
                  else "FAIL",
        "error": error,
        "fim_output": log,
    }


def main():
    modified = ["MODIFIED demo_data.txt"]
    cases = [
        ("No changes", lambda path: None, []),
        ("Same-size edit", lambda path: path.write_bytes(b"balance=9000\n"), modified),
        ("Append record", append_record, modified),
        ("Clear contents", lambda path: path.write_bytes(b""), modified),
        ("Delete file", lambda path: path.unlink(), ["DELETED demo_data.txt"]),
        (
            "Rename file",
            lambda path: path.rename(path.with_name("renamed.txt")),
            ["DELETED demo_data.txt", "ADDED renamed.txt"],
        ),
        (
            "Create file",
            lambda path: path.with_name("new.txt").write_bytes(b"new file\n"),
            ["ADDED new.txt"],
        ),
        (
            "Set read-only",
            lambda path: path.chmod(stat.S_IRUSR),
            modified,
        ),
        ("Timestamp-only change", change_mtime, []),
        ("Edit with original mtime", edit_with_original_mtime, modified),
        (
            "Copy inside monitored folder",
            lambda path: path.with_name("copy.txt").write_bytes(path.read_bytes()),
            ["ADDED copy.txt"],
        ),
    ]

    print(f"FIM experiment | scan every {SCAN_INTERVAL} s | "
          f"observe each case for up to {OBSERVATION_WINDOW} s\n", flush=True)

    results = []
    for name, action, expected in cases:
        result = run_case(name, action, expected)
        results.append(result)

        actual = ", ".join(result["reported"]) or "no alert observed"
        expected_text = ", ".join(expected) or "no alert"
        seconds = result["seconds_to_alert"]
        timing = f" in {seconds:.3f} s" if seconds is not None else ""

        print(f"{result['result']:4}  {name}", flush=True)
        print(f"      Expected {expected_text} | Observed {actual}{timing}", flush=True)
        if result["error"]:
            print(f"      Error   {result['error']}", flush=True)

    passed = sum(result["result"] == "PASS" for result in results)
    print(f"\n{passed}/{len(results)} cases passed.")

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        prefix="fim_results_",
        suffix=".json",
        dir=Path.cwd(),
        delete=False,
    ) as report:
        json.dump(
            {
                "scan_interval_seconds": SCAN_INTERVAL,
                "observation_window_seconds": OBSERVATION_WINDOW,
                "results": results,
            },
            report,
            indent=2,
        )
        print(f"Full results saved to {report.name}")

    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
