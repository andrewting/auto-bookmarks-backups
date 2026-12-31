import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

import lz4.block

ARCHIVE = Path(r"C:\Users\andrew\OneDrive") / "bookmarks-archive"
NAME_RE = re.compile(r"bookmarks-(\d{4}-\d{2}-\d{2})_")


def find_backup(target):
    """Return (file_date, path) of the latest backup dated on or before target, or None."""
    candidates = []
    for f in ARCHIVE.glob("bookmarks-*.jsonlz4"):
        m = NAME_RE.match(f.name)
        if not m:
            continue
        file_date = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        if file_date <= target:
            # if a day somehow has several files, the newest by modified time wins
            candidates.append((file_date, f.stat().st_mtime, f))
    if not candidates:
        return None
    file_date, _, path = max(candidates)
    return file_date, path


def read_backup(path):
    raw = Path(path).read_bytes()
    return json.loads(lz4.block.decompress(raw[8:]))  # skip the 8-byte "mozLz40\0" header


def count_bookmarks(node):
    """Count actual bookmarks (not folders or separators) in the tree."""
    n = 1 if node.get("type") == "text/x-moz-place" else 0
    return n + sum(count_bookmarks(c) for c in node.get("children", []))


# %%

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load the Firefox bookmarks backup for a date.")
    parser.add_argument(
        "date",
        nargs="?",
        type=date.fromisoformat,   # expects YYYY-MM-DD
        default=date.today(),
        help="target date (YYYY-MM-DD); uses the latest backup on or before it. Default: today.",
    )
    args = parser.parse_args()

    result = find_backup(args.date)
    if result is None:
        raise SystemExit(f"No backup found on or before {args.date} in {ARCHIVE}")

    file_date, path = result
    note = "" if file_date == args.date else f" (no exact match for {args.date})"
    print(f"Using {path.name}, dated {file_date}{note}")

    data = read_backup(path)
    print(f"Bookmarks: {count_bookmarks(data)}")
