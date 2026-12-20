#!/usr/bin/env python3
"""Generate a public archive manifest from files committed to this repository."""
from pathlib import Path
from datetime import datetime, timezone
import json
import os

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "archives.json"
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "danlil230/Mini-Apps")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")

EXTENSIONS = {
    ".zip", ".7z", ".rar", ".tar", ".gz", ".tgz",
    ".bz2", ".xz", ".apk", ".xapk", ".aab"
}
EXCLUDED_DIRS = {".git", ".github", "__pycache__", "node_modules"}
EXCLUDED_FILES = {"archives.json"}
MAX_ENTRIES = 2000

def is_archive(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(ext) for ext in EXTENSIONS)

def main() -> None:
    items = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if rel.name in EXCLUDED_FILES or not is_archive(path):
            continue
        # Avoid indexing symlinks or files outside the repository root.
        if path.is_symlink():
            continue
        stat = path.stat()
        items.append({
            "name": path.name,
            "path": rel.as_posix(),
            "size": stat.st_size,
            "category": path.suffix.lstrip(".").upper() or "ARCHIVE"
        })

    items.sort(key=lambda x: (x["path"].lower(), x["name"].lower()))
    if len(items) > MAX_ENTRIES:
        raise SystemExit(f"Too many archive entries ({len(items)}); limit is {MAX_ENTRIES}.")

    manifest = {
        "version": 1,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repository": REPOSITORY,
        "branch": BRANCH,
        "archives": items
    }
    OUTPUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Indexed {len(items)} archive(s) into {OUTPUT.name}")

if __name__ == "__main__":
    main()
