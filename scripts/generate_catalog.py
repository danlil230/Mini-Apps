from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
import hashlib, json, os, re

ROOT = Path(__file__).resolve().parents[1]
REPO = os.environ.get("GITHUB_REPOSITORY", "danlil230/Mini-Apps")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
EXTENSIONS = (".tar.gz", ".tgz", ".zip", ".7z", ".rar", ".tar", ".gz", ".bz2", ".xz", ".apk", ".xapk", ".jar", ".iso", ".pdf")
IGNORED = {".git", ".github", "node_modules", "_site", "preview", "__pycache__", ".venv"}

def platform_for(path):
    value = "/".join(path.parts).lower()
    if any(x in value for x in ("android", "apk", "xapk", "arm64", "armeabi", "aarch64")):
        return "android"
    if any(x in value for x in ("macos", "mac-os", "darwin", "osx", "universal")):
        return "macos"
    if any(x in value for x in ("windows", "win32", "win64", "win-x64", "x64", "win-x86")):
        return "windows"
    if any(x in value for x in ("linux", "ubuntu", "debian", "fedora", "appimage", "x86_64")):
        return "linux"
    return "other"

def version_for(path):
    match = re.search(r"(?<![0-9])v?([0-9]+\\.[0-9]+(?:\\.[0-9]+){0,2})(?![0-9])", "/".join(path.parts), re.I)
    return match.group(1) if match else ""

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    archives = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(ROOT)
        if any(part in IGNORED for part in rel.parts):
            continue
        extension = next((ext for ext in EXTENSIONS if path.name.lower().endswith(ext)), None)
        if not extension:
            continue
        encoded = "/".join(quote(part, safe="") for part in rel.parts)
        archives.append({
            "name": path.name, "path": rel.as_posix(),
            "extension": extension.lstrip("."), "size": path.stat().st_size,
            "platform": platform_for(rel), "version": version_for(rel),
            "sha256": digest(path),
            "download_url": f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{encoded}"
        })
    archives.sort(key=lambda item: (item["name"].casefold(), item["path"].casefold()))
    catalog = {"schema_version": 4, "version": "5.0.0", "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "repository": REPO, "branch": BRANCH, "archives": archives}
    (ROOT / "archives.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    guide = {"markdown": (ROOT / "README.md").read_text(encoding="utf-8")}
    (ROOT / "instructions.json").write_text(json.dumps(guide, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"Catalog generated: {len(archives)} archive(s)")

if __name__ == "__main__":
    main()
