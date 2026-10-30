from pathlib import Path
from datetime import datetime
import hashlib
import os
import stat


BASE_DIR = Path(__file__).resolve().parent
TARGET = BASE_DIR / "demo_data.txt"
RENAMED = BASE_DIR / "demo_data_renamed.txt"
ADDED = BASE_DIR / "demo_added.txt"
COPIED = BASE_DIR / "demo_copied.txt"

INITIAL_DATA = (
    "username=demo_user\n"
    "balance=1000\n"
    "role=user\n"
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def show_file(path):
    print(f"\nFile: {path}")

    if not path.exists():
        print("Status: MISSING")
        return

    info = path.stat()

    print(f"Size: {info.st_size} bytes")
    print(
        "Modified:",
        datetime.fromtimestamp(info.st_mtime).isoformat(
            sep=" ", timespec="microseconds"
        ),
    )
    print(f"SHA-256: {sha256(path)}")

    if os.name == "nt":
        readonly = bool(
            info.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
        )
        print(f"Windows read-only attribute: {readonly}")

    print("Content:")
    print(path.read_text(encoding="utf-8-sig"), end="")
    print()


def require_target():
    if not TARGET.is_file():
        print("Target file is missing. Choose 0 to reset.")
        return False
    return True


def make_writable(path):
    if path.exists():
        path.chmod(path.stat().st_mode | stat.S_IWRITE)


def reset_demo():
    # Remove only the specific files reserved for this demonstration.
    for path in (RENAMED, ADDED, COPIED):
        if path.exists():
            make_writable(path)
            path.unlink()

    make_writable(TARGET)
    TARGET.write_bytes(INITIAL_DATA.encode("utf-8"))

    print("Demo reset: balance=1000, role=user.")
    print("Resetting may also trigger your FIM.")
    show_file(TARGET)


def modify_balance():
    if not require_target():
        return

    original = TARGET.read_bytes()

    if b"balance=1000" not in original:
        print("Expected balance=1000 not found. Reset first.")
        return

    modified = original.replace(b"balance=1000", b"balance=9000", 1)

    print(f"Before: {len(original)} bytes")
    TARGET.write_bytes(modified)
    print(f"After:  {len(modified)} bytes")
    print("Balance changed from 1000 to 9000.")
    print("File size stayed the same; content hash changed.")


def append_record():
    if not require_target():
        return

    with TARGET.open("ab") as file:
        file.write(b"\ntransaction=FAKE_TRANSFER,amount=5000\n")

    print("A fake transaction record was appended.")


def clear_file():
    if not require_target():
        return

    TARGET.write_bytes(b"")
    print("File content cleared. The file still exists.")


def delete_file():
    if not require_target():
        return

    TARGET.unlink()
    print("Target file deleted.")


def rename_file():
    if not require_target():
        return

    if RENAMED.exists():
        print("Renamed file already exists. Reset first.")
        return

    TARGET.rename(RENAMED)
    print(f"Renamed to: {RENAMED.name}")


def add_file():
    if ADDED.exists():
        print("Demo added file already exists. Reset first.")
        return

    with ADDED.open("xb") as file:
        file.write(
            b"Harmless classroom demonstration file.\n"
            b"Simulates an unexpected file appearing.\n"
        )

    print(f"New file created: {ADDED.name}")


def toggle_readonly():
    if not require_target():
        return

    if os.name != "nt":
        print("This option is designed for Windows.")
        return

    info = TARGET.stat()
    readonly = bool(
        info.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY
    )

    if readonly:
        TARGET.chmod(info.st_mode | stat.S_IWRITE)
        print("Windows read-only attribute removed.")
    else:
        TARGET.chmod(info.st_mode & ~stat.S_IWRITE)
        print("Windows read-only attribute enabled.")

    print("This changes a file attribute, not account ACL permissions.")
    print("The content hash should stay unchanged.")


def change_timestamp():
    if not require_target():
        return

    info = TARGET.stat()

    # Move the last-modified timestamp back by one day.
    os.utime(
        TARGET,
        ns=(
            info.st_atime_ns,
            info.st_mtime_ns - 24 * 60 * 60 * 1_000_000_000,
        ),
    )

    print("Last-modified time moved back by one day.")
    print("File content and content hash are unchanged.")


def tamper_restore_timestamp():
    if not require_target():
        return

    info = TARGET.stat()
    original = TARGET.read_bytes()

    if b"balance=1000" not in original:
        print("Expected balance=1000 not found. Reset first.")
        return

    before_hash = hashlib.sha256(original).hexdigest()
    modified = original.replace(b"balance=1000", b"balance=9000", 1)

    TARGET.write_bytes(modified)

    # Restore the previous access and last-modified timestamps.
    os.utime(
        TARGET,
        ns=(info.st_atime_ns, info.st_mtime_ns),
    )

    after_info = TARGET.stat()

    print("Balance changed from 1000 to 9000.")
    print("Previous last-modified time restored.")
    print(f"Same size: {len(original) == len(modified)}")
    print(
        "Same last-modified time:",
        info.st_mtime_ns == after_info.st_mtime_ns,
    )
    print(f"Before SHA-256: {before_hash}")
    print(f"After SHA-256:  {sha256(TARGET)}")
    print("Content hashing can detect this persistent change.")
    print("Other filesystem metadata or events may still reveal it.")


def copy_data():
    if not require_target():
        return

    if COPIED.exists():
        print("Demo copied file already exists. Reset first.")
        return

    data = TARGET.read_bytes()

    with COPIED.open("xb") as file:
        file.write(data)

    print(f"Data copied locally to: {COPIED.name}")
    print("No data was sent over the network.")
    print("Source content hash is unchanged.")
    print("Directory monitoring may detect the new copy.")


def show_status():
    for path in (TARGET, RENAMED, ADDED, COPIED):
        show_file(path)


def main():
    actions = {
        "0": reset_demo,
        "1": modify_balance,
        "2": append_record,
        "3": clear_file,
        "4": delete_file,
        "5": rename_file,
        "6": add_file,
        "7": toggle_readonly,
        "8": change_timestamp,
        "9": tamper_restore_timestamp,
        "10": copy_data,
        "11": show_status,
    }

    print("=== File Integrity Attack Simulator ===")
    print(f"Demo folder: {BASE_DIR}")
    print("Only the named demo files are used.")
    print("No privileges are bypassed.")

    while True:
        print("""
0  - Reset demo files
1  - Modify balance (same file size)
2  - Append fake transaction
3  - Clear file content
4  - Delete target file
5  - Rename target file
6  - Create unexpected file
7  - Toggle Windows read-only attribute
8  - Change last-modified timestamp only
9  - Modify balance and restore last-modified timestamp
10 - Copy data to another local demo file
11 - Show file status and SHA-256
Q  - Quit
""")

        choice = input("Select: ").strip().lower()

        if choice == "q":
            break

        action = actions.get(choice)

        if action is None:
            print("Invalid option.")
            continue

        try:
            action()

        except PermissionError:
            print(
                "Permission denied. The file may be read-only, "
                "blocked by its ACL, or locked by another program."
            )
            print(
                "If you enabled read-only using option 7, "
                "use option 7 again to remove it."
            )

        except OSError as error:
            print(f"File operation failed: {error}")

        input("\nPress Enter to return to the menu...")


if __name__ == "__main__":
    main()
