from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[1]
for name in ("index.html","style.css","app.js","archives.json","instructions.json","CNAME"):
 if not (R/name).is_file(): raise SystemExit("Missing required file: "+name)
html=(R/"index.html").read_text(encoding="utf-8")
for marker in ('id="home"','id="archives"','id="instructions"','id="bootScreen"','id="fileGrid"','id="platformFilter"','id="themeSelect"'):
 if marker not in html: raise SystemExit("Missing HTML marker: "+marker)
css=(R/"style.css").read_text(encoding="utf-8")
if "[hidden]" not in css: raise SystemExit("Missing hidden attribute safeguard")
data=json.loads((R/"archives.json").read_text(encoding="utf-8"))
if data.get("schema_version")!=4 or not isinstance(data.get("archives"),list): raise SystemExit("Invalid catalog schema")
for a in data["archives"]:
 for k in ("name","path","extension","platform","download_url","sha256"):
  if not a.get(k): raise SystemExit("Archive entry missing "+k)
 if not re.fullmatch(r"[a-f0-9]{64}",a["sha256"],re.I): raise SystemExit("Invalid SHA-256: "+a["name"])
 if not a["download_url"].startswith("https://"): raise SystemExit("Invalid download URL: "+a["name"])
guide=json.loads((R/"instructions.json").read_text(encoding="utf-8"))
if not isinstance(guide.get("markdown"),str) or not guide["markdown"].strip(): raise SystemExit("Invalid instructions")
print(f"Validation passed: {len(data['archives'])} archives and site assets OK")
