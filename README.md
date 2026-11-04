# team8_project_repo

## File Scanner Subsystem

### Overview
The **File Scanner** serves as the data acquisition layer for our File Integrity Monitoring (FIM) System. Its primary role is to inspect designated directories, collect critical filesystem metadata, calculate cryptographic hashes, and export a structured snapshot for downstream analysis such as change detection and alerting.

### Architecture & Module Breakdown
The scanner is designed with a modular separation of concerns across four key components:

1. **`exclude_config.json` (Configuration Layer)**
   * Centralizes target paths and exclusion rules.
   * Allows operators to define ignored directories (e.g., `.git`, `__pycache__`), specific filenames (e.g., `baseline.json`), and dynamic file extensions (e.g., `.tmp`, `.log`).

2. **`exclusions.py` (Filtering Engine)**
   * Evaluates directory names, filenames, and extensions against the loaded configuration.
   * Normalizes paths using `os.path.basename` to ensure accurate matching regardless of path depth.

3. **`hasher.py` (Hashing & Metadata Extraction)**
   * **Cryptographic Hashing:** Computes SHA-256 digests using fixed-size buffered reading (64 KB chunks). This ensures large files can be verified without exhausting system memory.
   * **Filesystem Metadata:** Extracts file size, last-modified timestamp (`mtime`), and permissions (formatted in standard Linux octal notation, e.g., `0o644`).
   * **Fault Tolerance:** Guards against symbolic links and non-regular Linux files (sockets, FIFOs), while gracefully catching permission and I/O errors without halting the scanning process.

4. **`scanner.py` (Orchestrator)**
   * Coordinates directory traversal using Python’s `os.walk`.
   * **In-Place Pruning:** Modifies subdirectory lists during traversal to prevent the scanner from unnecessarily recursing into excluded directory trees, minimizing disk I/O.
   * Compiles validated file records and serializes the snapshot into a formatted JSON baseline.

---

### Data Output Specification

The scanner outputs an unambiguous key-value mapping where each absolute file path maps to its verifiable state:

```json
{
    "/absolute/path/to/target/app.py": {
        "hash": "f97d25a0cb2de73f40c0779f9345f33bf875b3d466aa1bdd620614a9118cbd1d",
        "size_bytes": 1024,
        "last_modified": 1728734400.0,
        "permissions": "0o644"
    }
}
```

This format enables the Change Detection subsystem to perform efficient $O(1)$ lookups to identify added, deleted, or altered files between scans.

---

### How to Run

1. Navigate to the `scanner/` directory:
   ```bash
   cd scanner
   ```
2. Configure target paths and exclusions in `exclude_config.json`.
3. Execute the scanner to generate the baseline snapshot:
   ```bash
   python scanner.py
   ```
