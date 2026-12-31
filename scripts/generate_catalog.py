from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
import json
import os

ROOT = Path(__file__).resolve().parents[1]
REPO = os.environ.get("GITHUB_REPOSITORY", "danlil230/Mini-Apps")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
EXTENSIONS = (".tar.gz", ".tgz", ".zip", ".7z", ".rar", ".tar", ".gz", ".bz2", ".xz", ".apk", ".xapk", ".jar", ".iso", ".pdf")
IGNORED = {".git", ".github", "node_modules", "_site", "preview", "__pycache__"}

def main():
    archives = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(ROOT)
        if any(part in IGNORED for part in rel.parts):
            continue
        lower = path.name.lower()
        extension = next((ext for ext in EXTENSIONS if lower.endswith(ext)), None)
        if not extension:
            continue
        encoded_path = "/".join(quote(part, safe="") for part in rel.parts)
        archives.append({
            "name": path.name,
            "path": rel.as_posix(),
            "extension": extension.lstrip("."),
            "size": path.stat().st_size,
            "download_url": f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{encoded_path}"
        })
    archives.sort(key=lambda item: (item["name"].casefold(), item["path"].casefold()))
    data = {
        "version": 3,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repository": REPO,
        "branch": BRANCH,
        "archives": archives
    }
    (ROOT / "archives.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    readme = ROOT / "README.md"
    guide = {"markdown": readme.read_text(encoding="utf-8") if readme.exists() else "# DanyaHub Archive"}
    (ROOT / "instructions.json").write_text(json.dumps(guide, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Catalog generated: {len(archives)} file(s)")

if __name__ == "__main__":
    main()
