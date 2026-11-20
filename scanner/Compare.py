"""Compare a saved baseline against a fresh scan and report what changed.

Both inputs are dictionaries shaped like the scanner's output:
    { "/abs/path/to/file": { "hash": ..., "size_bytes": ..., ... }, ... }
"""

# Fields that change for harmless reasons (a file being touched or rewritten
# with identical content), so they do not count as a security change.
IGNORED_FIELDS = {"last_modified", "last_modified_ns", "inode"}


def compare_scans(baseline, current):
    """Return a list of changes, each a dict with kind, path, and details.

    kind is ADDED, DELETED, or MODIFIED. For MODIFIED, details is a list of
    (field, old_value, new_value) tuples.
    """
    changes = []

    # In the new scan but not in the baseline: new files.
    for path in sorted(current.keys() - baseline.keys()):
        changes.append({"kind": "ADDED", "path": path, "details": []})

    # In the baseline but not in the new scan: removed files.
    for path in sorted(baseline.keys() - current.keys()):
        changes.append({"kind": "DELETED", "path": path, "details": []})

    # In both: compare field by field. Using the union of field names means
    # new fields added to the record later (uid, gid, type, link_target...)
    # are compared automatically, with no change needed here.
    for path in sorted(baseline.keys() & current.keys()):
        old, new = baseline[path], current[path]
        fields = sorted((set(old) | set(new)) - IGNORED_FIELDS)
        diffs = [(f, old.get(f), new.get(f)) for f in fields
                 if old.get(f) != new.get(f)]
        if diffs:
            changes.append({"kind": "MODIFIED", "path": path, "details": diffs})

    return changes


def _short(value):
    """Shorten long values (like hashes) so the report stays readable."""
    text = str(value)
    return text if len(text) <= 16 else text[:12] + "..."


def format_changes(changes):
    """Turn the list of changes into printable text."""
    if not changes:
        return "No changes detected."

    lines = []
    for change in changes:
        lines.append(f"{change['kind']:9} {change['path']}")
        for field, old, new in change["details"]:
            lines.append(f"            {field}: {_short(old)} -> {_short(new)}")

    counts = {}
    for change in changes:
        counts[change["kind"]] = counts.get(change["kind"], 0) + 1
    summary = ", ".join(f"{n} {kind.lower()}" for kind, n in sorted(counts.items()))
    lines.append("")
    lines.append(f"{len(changes)} change(s): {summary}")
    return "\n".join(lines)
