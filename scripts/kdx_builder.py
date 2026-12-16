import argparse
import json
import os
import shutil
import tarfile
from datetime import datetime, timezone

SNOW_START = "<!-- KDX_SNOW_START -->"
SNOW_END = "<!-- KDX_SNOW_END -->"
SUBS_START = "<!-- KDX_SUBS_START -->"
SUBS_END = "<!-- KDX_SUBS_END -->"

DEFAULT_EXCLUDES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "build_unpacked",
    "site_dist",
}


def pack_tar_gz(source_dir: str, output_tar: str, excludes: set[str] | None = None) -> str:
    src = os.path.abspath(source_dir)
    out = os.path.abspath(output_tar)
    if not os.path.isdir(src):
        raise FileNotFoundError(f"Папка не найдена: {src}")

    excl = excludes or DEFAULT_EXCLUDES
    os.makedirs(os.path.dirname(out), exist_ok=True)
    root_name = os.path.basename(src.rstrip(os.sep)) or "project"

    with tarfile.open(out, "w:gz") as tar:
        for root, dirs, files in os.walk(src):
            dirs[:] = [d for d in dirs if d not in excl]
            for name in files:
                if name in excl or name.endswith(".pyc"):
                    continue
                full_path = os.path.join(root, name)
                if os.path.abspath(full_path) == out:
                    continue
                rel = os.path.relpath(full_path, src)
                tar.add(full_path, arcname=os.path.join(root_name, rel))

    return out


def unpack_tar_gz(archive_path: str, dest_dir: str) -> str:
    arc = os.path.abspath(archive_path)
    dst = os.path.abspath(dest_dir)
    if not os.path.isfile(arc):
        raise FileNotFoundError(f"Архив не найден: {arc}")

    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)

    with tarfile.open(arc, "r:gz") as tar:
        for member in tar.getmembers():
            member_path = os.path.abspath(os.path.join(dst, member.name))
            if not member_path.startswith(dst + os.sep) and member_path != dst:
                raise ValueError(f"Небезопасный путь в архиве: {member.name}")
        tar.extractall(path=dst)

    return dst


def scan_zip_archives(scan_dir: str, branch: str = "main", repo: str = "danlil230/Mini-Apps") -> list[dict]:
    found = []
    base = os.path.abspath(scan_dir)
    if not os.path.isdir(base):
        return found

    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES]
        for fname in sorted(files):
            if fname.lower().endswith(".zip"):
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, base).replace("\\", "/")
                size_bytes = os.path.getsize(full_path)
                found.append(
                    {
                        "name": fname,
                        "path": rel_path,
                        "size_bytes": size_bytes,
                        "size_human": (
                            f"{round(size_bytes / 1024, 1)} КБ"
                            if size_bytes < 1024 * 1024
                            else f"{round(size_bytes / (1024 * 1024), 2)} МБ"
                        ),
                        "download_url": f"https://raw.githubusercontent.com/{repo}/{branch}/{rel_path}",
                    }
                )
    return found


def make_snow_html(max_flakes: int = 85) -> str:
    return f"""{SNOW_START}
<canvas id="kdx-snow" style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:5;opacity:0.78;"></canvas>
<script>
(function() {{
  const c = document.getElementById("kdx-snow");
  if (!c || c.dataset.ready) return;
  c.dataset.ready = "1";
  const ctx = c.getContext("2d");
  let w = (c.width = window.innerWidth);
  let h = (c.height = window.innerHeight);
  window.KDX_SNOW_ON = true;

  const flakes = Array.from({{ length: {int(max_flakes)} }}, () => ({{
    x: Math.random() * w,
    y: Math.random() * h,
    r: Math.random() * 2.5 + 1.2,
    vy: Math.random() * 1.1 + 0.5,
    vx: (Math.random() - 0.5) * 0.7,
    a: Math.random() * 0.6 + 0.3
  }}));

  window.addEventListener("resize", () => {{
    w = c.width = window.innerWidth;
    h = c.height = window.innerHeight;
  }});

  window.toggleKdxSnow = function(enabled) {{
    window.KDX_SNOW_ON = Boolean(enabled);
    c.style.display = window.KDX_SNOW_ON ? "block" : "none";
    try {{ localStorage.setItem("kdx_snow_enabled", window.KDX_SNOW_ON ? "1" : "0"); }} catch (e) {{}}
  }};

  function loop() {{
    if (window.KDX_SNOW_ON) {{
      ctx.clearRect(0, 0, w, h);
      for (const f of flakes) {{
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255,255,255," + f.a + ")";
        ctx.fill();
        f.y += f.vy;
        f.x += f.vx + Math.sin(f.y * 0.02) * 0.25;
        if (f.y > h + 10) {{ f.y = -10; f.x = Math.random() * w; }}
        if (f.x > w + 10) f.x = -10;
        if (f.x < -10) f.x = w + 10;
      }}
    }}
    requestAnimationFrame(loop);
  }}
  loop();
}})();
</script>
{SNOW_END}"""


def make_subs_html(subs: list[dict]) -> str:
    data_json = json.dumps(subs, ensure_ascii=False)
    return f"""{SUBS_START}
<section id="kdx-subs-box" style="margin:18px 0;padding:20px;border:1px solid #05d9e8;border-radius:16px;background:#0f162c;color:#fff;">
  <h3 style="margin:0 0 12px;color:#05d9e8;">⚡ Встроенные подписки и конфиги</h3>
  <div id="kdx-subs-items" style="display:flex;flex-direction:column;gap:10px;"></div>
</section>
<script>
(function() {{
  const list = {data_json};
  const wrap = document.getElementById("kdx-subs-items");
  if (!wrap) return;
  wrap.innerHTML = "";
  list.forEach((item) => {{
    const row = document.createElement("div");
    row.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:12px 14px;border-radius:12px;background:#070913;border:1px solid rgba(255,255,255,0.08);";
    const left = document.createElement("div");
    left.innerHTML = "<strong>" + item.name + "</strong><div style='font-size:12px;color:#9aa8c7;'>" + (item.note || "Вставьте в клиент") + "</div>";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Скопировать";
    btn.style.cssText = "padding:8px 14px;border:none;border-radius:9px;cursor:pointer;font-weight:700;background:#ff2a6d;color:#fff;";
    btn.onclick = () => {{
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(item.url).then(() => alert("Скопировано: " + item.name));
      }} else {{
        prompt("Скопируйте ссылку подписки:", item.url);
      }}
    }};
    row.appendChild(left);
    row.appendChild(btn);
    wrap.appendChild(row);
  }});
}})();
</script>
{SUBS_END}"""


def inject_block(html: str, start: str, end: str, block: str) -> str:
    if start in html and end in html:
        i = html.index(start)
        j = html.index(end) + len(end)
        return html[:i] + block + html[j:]
    if "</body>" in html:
        return html.replace("</body>", f"{block}\n</body>", 1)
    return html + "\n" + block


def edit_file(target_path: str, config_path: str = "builtin_subs.json") -> str:
    if not os.path.isfile(target_path):
        raise FileNotFoundError(f"Файл для правки не найден: {target_path}")

    cfg = {}
    if os.path.isfile(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)

    snow_cfg = cfg.get("snow", {})
    snow_enabled = bool(snow_cfg.get("enabled", True))
    max_flakes = int(snow_cfg.get("max_flakes", 85))

    subs = cfg.get("subscriptions") or cfg.get("default_subscriptions") or [
        {
            "name": "CODE VPN — Основная",
            "note": "Скопируй и вставь в клиент",
            "url": "https://pozor.bond/sub/ryz156w0996b",
        }
    ]

    with open(target_path, "r", encoding="utf-8") as f:
        content = f.read()

    if snow_enabled:
        content = inject_block(content, SNOW_START, SNOW_END, make_snow_html(max_flakes))
    content = inject_block(content, SUBS_START, SUBS_END, make_subs_html(subs))

    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)

    return target_path


def generate_site_bundle(
    config_path: str,
    output_html: str,
    output_json: str,
    scan_dir: str = ".",
    repo: str = "danlil230/Mini-Apps",
    branch: str = "main",
) -> tuple[str, str]:
    cfg = {}
    if os.path.isfile(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)

    snow_cfg = cfg.get("snow", {})
    snow_enabled = bool(snow_cfg.get("enabled", True))
    max_flakes = int(snow_cfg.get("max_flakes", 85))

    subs = cfg.get("subscriptions") or cfg.get("default_subscriptions") or [
        {
            "name": "CODE VPN — Основная",
            "note": "Скопируй и вставь в клиент",
            "url": "https://pozor.bond/sub/ryz156w0996b",
        }
    ]

    zip_archives = scan_zip_archives(scan_dir, branch=branch, repo=repo)

    site_manifest = {
        "site": "DanyaHub",
        "domain": "danyahub.site",
        "repo": repo,
        "branch": branch,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "zip_status": "in_development",
        "certificate_valid_until": "2027-02",
        "license_valid_until": "2027",
        "telegram_url": "https://t.me/+c-jXwsei3IRlYjgy",
        "snow_enabled_by_default": snow_enabled,
        "zip_archives": zip_archives,
        "subscriptions": subs,
    }

    json_abs = os.path.abspath(output_json)
    os.makedirs(os.path.dirname(json_abs), exist_ok=True)
    with open(json_abs, "w", encoding="utf-8") as f:
        json.dump(site_manifest, f, ensure_ascii=False, indent=2)

    snow_part = make_snow_html(max_flakes) if snow_enabled else ""
    subs_part = make_subs_html(subs)
    manifest_json_name = os.path.basename(json_abs)

    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DanyaHub — Свой домен • Панель управления</title>
  <style>
    :root {{
      --bg: #070913;
      --card: #0f162c;
      --text: #f4f7ff;
      --muted: #9aa8c7;
      --cyan: #05d9e8;
      --pink: #ff2a6d;
      --lime: #39ff14;
      --gold: #ffd166;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0 16px 48px;
      background:
        radial-gradient(circle at 12% 8%, rgba(5, 217, 232, 0.16), transparent 36%),
        radial-gradient(circle at 88% 12%, rgba(255, 42, 109, 0.16), transparent 38%),
        var(--bg);
      color: var(--text);
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      min-height: 100vh;
    }}
    .wrap {{
      max-width: 900px;
      margin: 0 auto;
      position: relative;
      z-index: 10;
    }}
    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 14px 16px;
      margin: 14px 0 18px;
      border-radius: 16px;
      background: rgba(15, 22, 44, 0.92);
      border: 1px solid rgba(5, 217, 232, 0.28);
      backdrop-filter: blur(8px);
    }}
    .burger-btn {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 9px 14px;
      border-radius: 11px;
      border: 1px solid rgba(5, 217, 232, 0.45);
      background: #0b1021;
      color: #fff;
      font-weight: 700;
      font-size: 14px;
      cursor: pointer;
    }}
    .burger-btn:hover {{
      border-color: var(--pink);
    }}
    .burger-lines {{
      display: inline-flex;
      flex-direction: column;
      gap: 4px;
      width: 18px;
    }}
    .burger-lines span {{
      display: block;
      height: 2px;
      width: 100%;
      border-radius: 2px;
      background: linear-gradient(90deg, var(--cyan), var(--pink));
    }}
    .snow-switch-wrap {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 600;
      color: #dce6ff;
    }}
    .switch {{
      position: relative;
      display: inline-block;
      width: 48px;
      height: 26px;
    }}
    .switch input {{
      opacity: 0;
      width: 0;
      height: 0;
    }}
    .slider {{
      position: absolute;
      cursor: pointer;
      inset: 0;
      background: #1b2544;
      border: 1px solid rgba(255,255,255,0.18);
      transition: .25s;
      border-radius: 999px;
    }}
    .slider:before {{
      position: absolute;
      content: "";
      height: 18px;
      width: 18px;
      left: 3px;
      bottom: 3px;
      background: #ffffff;
      transition: .25s;
      border-radius: 50%;
    }}
    input:checked + .slider {{
      background: linear-gradient(90deg, var(--cyan), var(--lime));
    }}
    input:checked + .slider:before {{
      transform: translateX(22px);
      background: #070913;
    }}
    .drawer {{
      display: none;
      margin: -10px 0 18px;
      padding: 16px;
      border-radius: 16px;
      background: #0d1326;
      border: 1px solid var(--pink);
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.5);
    }}
    .drawer.open {{
      display: block;
    }}
    .drawer-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}
    .drawer-link {{
      padding: 9px 14px;
      border-radius: 10px;
      border: 1px solid rgba(255,255,255,0.14);
      background: #131c38;
      color: #fff;
      font-weight: 600;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
    }}
    .drawer-link.license-trigger {{
      border-color: var(--gold);
      color: var(--gold);
    }}
    .modal-backdrop {{
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(3, 5, 12, 0.8);
      z-index: 50;
      align-items: center;
      justify-content: center;
      padding: 16px;
    }}
    .modal-backdrop.open {{
      display: flex;
    }}
    .modal-box {{
      max-width: 520px;
      width: 100%;
      background: #0f162c;
      border: 2px solid var(--gold);
      border-radius: 18px;
      padding: 22px;
      box-shadow: 0 20px 50px rgba(0,0,0,0.65);
    }}
    .modal-box h3 {{
      margin: 0 0 10px;
      color: var(--gold);
      font-size: 20px;
    }}
    .modal-box p {{
      margin: 0 0 12px;
      color: #e4ecff;
      font-size: 14px;
      line-height: 1.55;
    }}
    .modal-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 16px;
    }}
    .hero {{
      text-align: center;
      padding: 28px 20px;
      border-radius: 20px;
      background: linear-gradient(145deg, rgba(15, 22, 44, 0.94), rgba(10, 14, 28, 0.96));
      border: 1px solid rgba(5, 217, 232, 0.35);
      box-shadow: 0 12px 35px rgba(0, 0, 0, 0.45);
      margin-bottom: 20px;
    }}
    .cat-logo {{
      width: 96px;
      height: 96px;
      margin: 0 auto 14px;
      border-radius: 24px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(135deg, #ff2a6d, #ff9f1c, #39ff14, #05d9e8, #9b5de5);
      padding: 3px;
      box-shadow: 0 0 24px rgba(5, 217, 232, 0.4);
    }}
    .cat-inner {{
      width: 100%;
      height: 100%;
      border-radius: 21px;
      background: #0b1021;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .domain-badge {{
      display: inline-block;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.4px;
      color: #070913;
      background: linear-gradient(90deg, var(--cyan), var(--lime), var(--gold));
      margin-bottom: 10px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: clamp(24px, 4vw, 34px);
      line-height: 1.2;
      background: linear-gradient(90deg, #ffffff, #05d9e8, #ff7eb3);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .subtitle {{
      margin: 0 0 16px;
      color: var(--muted);
      font-size: 15px;
    }}
    .tg-btn {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 11px 18px;
      border-radius: 12px;
      background: linear-gradient(135deg, #24A1DE, #1b86ba);
      color: #ffffff;
      font-weight: 700;
      font-size: 14px;
      text-decoration: none;
      box-shadow: 0 6px 20px rgba(36, 161, 222, 0.35);
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .tg-btn:hover {{
      transform: translateY(-2px);
      box-shadow: 0 10px 26px rgba(36, 161, 222, 0.5);
    }}
    .cards-row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 20px;
    }}
    @media (max-width: 680px) {{
      .cards-row {{
        grid-template-columns: 1fr;
      }}
    }}
    .info-card {{
      background: var(--card);
      border-radius: 16px;
      padding: 20px;
      border: 1px solid rgba(255, 255, 255, 0.12);
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .card-sec {{ border-top: 3px solid var(--lime); }}
    .card-hub {{ border-top: 3px solid var(--pink); }}
    .card-tag {{
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      margin-bottom: 6px;
    }}
    .card-sec .card-tag {{ color: var(--lime); }}
    .card-hub .card-tag {{ color: var(--pink); }}
    .info-card h2 {{
      margin: 0 0 10px;
      font-size: 20px;
      color: #ffffff;
    }}
    .info-card p {{
      margin: 0 0 14px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.55;
    }}
    .pill-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: auto;
    }}
    .pill {{
      font-size: 12px;
      padding: 6px 10px;
      border-radius: 8px;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.12);
      color: #dce6ff;
      text-decoration: none;
    }}
    .zip-section {{
      background: var(--card);
      border: 1px solid rgba(255, 209, 102, 0.4);
      border-radius: 18px;
      padding: 22px;
      margin-bottom: 20px;
    }}
    .dev-banner {{
      display: flex;
      align-items: flex-start;
      gap: 12px;
      padding: 14px 16px;
      border-radius: 12px;
      background: rgba(255, 209, 102, 0.12);
      border: 1px solid var(--gold);
      margin-bottom: 14px;
    }}
    .dev-badge {{
      padding: 4px 10px;
      border-radius: 8px;
      background: var(--gold);
      color: #070913;
      font-weight: 800;
      font-size: 12px;
      white-space: nowrap;
    }}
    .zip-note {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.6;
      margin: 0 0 16px;
    }}
    .zip-files-box {{
      padding: 14px;
      border-radius: 12px;
      background: #070913;
      border: 1px dashed rgba(5, 217, 232, 0.45);
      margin-bottom: 18px;
    }}
    .zip-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      padding: 10px 12px;
      border-radius: 10px;
      background: #0f162c;
      margin-top: 8px;
    }}
    .btn-download {{
      padding: 8px 14px;
      border-radius: 9px;
      border: none;
      background: linear-gradient(90deg, var(--cyan), var(--lime));
      color: #070913;
      font-weight: 800;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
    }}
    .steps-list {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      margin-top: 12px;
    }}
    .step-item {{
      padding: 14px 16px;
      border-radius: 12px;
      background: #0a0f20;
      border-left: 3px solid var(--cyan);
      font-size: 14px;
      line-height: 1.55;
      color: #e2e9fb;
    }}
    .step-item strong {{
      color: var(--cyan);
    }}
    footer {{
      text-align: center;
      margin-top: 28px;
      padding: 18px 12px;
      border-top: 1px solid rgba(255, 255, 255, 0.1);
      font-size: 13px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <nav class="topbar" aria-label="Навигация">
      <button type="button" class="burger-btn" id="burgerBtn" aria-expanded="false">
        <span class="burger-lines"><span></span><span></span><span></span></span>
        <span>Меню</span>
      </button>

      <div class="snow-switch-wrap">
        <span>❄️ Снежок</span>
        <label class="switch" title="Включить или выключить снег">
          <input type="checkbox" id="snowToggle" {"checked" if snow_enabled else ""} />
          <span class="slider"></span>
        </label>
      </div>
    </nav>

    <div class="drawer" id="burgerDrawer">
      <div class="drawer-links">
        <button type="button" class="drawer-link license-trigger" id="openLicenseBtn">📜 Лицензия на гайды</button>
        <a class="drawer-link" href="#zip-guides">📦 ZIP-архив и инструкция</a>
        <a class="drawer-link" href="#kdx-subs-box">⚡ Подписки и конфиги</a>
        <a class="drawer-link" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">✈️ Telegram-канал</a>
      </div>
    </div>

    <header class="hero">
      <div class="cat-logo" title="DanyaHub Cat">
        <div class="cat-inner">
          <svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M14 26L10 10L25 18C27.2 17.3 29.6 17 32 17C34.4 17 36.8 17.3 39 18L54 10L50 26C52.6 29.4 54 33.5 54 38C54 49 44.2 55 32 55C19.8 55 10 49 10 38C10 33.5 11.4 29.4 14 26Z" fill="#162040" stroke="#05D9E8" stroke-width="2.5" stroke-linejoin="round"/>
            <path d="M15 22L13 13L22 18" fill="#FF2A6D"/>
            <path d="M49 22L51 13L42 18" fill="#FF2A6D"/>
            <circle cx="24" cy="35" r="3.5" fill="#39FF14"/>
            <circle cx="40" cy="35" r="3.5" fill="#39FF14"/>
            <circle cx="25" cy="34" r="1.2" fill="#FFFFFF"/>
            <circle cx="41" cy="34" r="1.2" fill="#FFFFFF"/>
            <path d="M29 41L32 44L35 41H29Z" fill="#FF2A6D"/>
            <path d="M26 46C28 48 30.5 48 32 45.5C33.5 48 36 48 38 46" stroke="#05D9E8" stroke-width="2" stroke-linecap="round"/>
            <line x1="6" y1="36" x2="16" y2="38" stroke="#FFD166" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="6" y1="42" x2="16" y2="41" stroke="#FFD166" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="48" y1="38" x2="58" y2="36" stroke="#FFD166" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="48" y1="41" x2="58" y2="42" stroke="#FFD166" stroke-width="1.8" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
      <div class="domain-badge">danyahub.site • Домен свой</div>
      <h1>Встречайте новый сайт на новом домене!</h1>
      <p class="subtitle">Официальный центр Дани: конфиги, ZIP-архивы с инструкциями, лицензия и обновления.</p>

      <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/>
        </svg>
        <span>Telegram-канал DanyaHub</span>
      </a>
    </header>

    <section class="cards-row">
      <article class="info-card card-sec">
        <div>
          <div class="card-tag">HTTPS • Защита соединения</div>
          <h2>Безопасность</h2>
          <p>
            Сайт работает по защищённому <strong>HTTPS-протоколу</strong> — браузеры не будут тебе писать,
            что «данные могут перехватить злоумышленники» и пугать страшными предупреждениями. Всё шифруется штатно.
          </p>
        </div>
        <div class="pill-list">
          <span class="pill">🔒 SSL / TLS активен</span>
          <span class="pill">✅ Без предупреждений</span>
        </div>
      </article>

      <article class="info-card card-hub">
        <div>
          <div class="card-tag">Панель управления</div>
          <h2>Dania Hub — не просто так</h2>
          <p>
            Панель управления. Здесь ты можешь скачать мои конфиги, если я их выложу,
            а также забрать <strong>ZIP-архив</strong> и небольшую десятку гайдов с <code>README.md</code>.
          </p>
        </div>
        <div class="pill-list">
          <a class="pill" href="#kdx-subs-box">⚡ Конфиги</a>
          <a class="pill" href="#zip-guides">📦 ZIP-архив</a>
          <a class="pill" href="#zip-guides">📘 10 гайдов &amp; README.md</a>
        </div>
      </article>
    </section>

    <section class="zip-section" id="zip-guides">
      <div class="dev-banner">
        <span class="dev-badge">В РАЗРАБОТКЕ</span>
        <div>
          <strong>ZIP-архив инструкции и гайдов от Дани 2026 пока в разработке!</strong>
          <div style="font-size:13px;color:#e8dfbe;margin-top:4px;">
            Как только архив появится в основной ветке <code>main</code> репозитория, сканер подхватит его автоматически.
          </div>
        </div>
      </div>

      <p class="zip-note">
        Пока Даня его разрабатывает, до какого числа он актуален — неизвестно. По крайней мере,
        <strong>каждый месяц ZIP-архив пересоздаётся</strong>, если он не актуален: создатель каждый месяц
        перепроверяет все странички и смотрит, актуальны ли все ссылки на гайды и т.д.
        Если нет — тогда ZIP-архив редактируется и появляется новая версия.
      </p>

      <div class="zip-files-box">
        <div style="font-weight:700;color:var(--cyan);font-size:14px;">🔍 Сканер репозитория (ветка main • {manifest_json_name}):</div>
        <div id="zipFilesContainer" style="font-size:13px;color:var(--muted);margin-top:6px;">
          Проверяем наличие ZIP-архивов в репозитории...
        </div>
      </div>

      <h3 style="margin:0 0 10px;color:#ffffff;">📋 Инструкция: как правильно воспользоваться моим ZIP-архивом</h3>
      <div class="steps-list">
        <div class="step-item">
          <strong>1. Скачай файл.</strong> Просто кликни на файл — наш скрипт сразу скачает его тебе в «Загрузки». Нажал, браузер его скачал, и всё.
        </div>
        <div class="step-item">
          <strong>2. Открой его.</strong> Желательно зайти в приложение <strong>Google Files</strong> (Files by Google) — на всех Android-устройствах оно уже предустановлено.
        </div>
        <div class="step-item">
          <strong>3. Тыкни на архив и распакуй.</strong> Внутри появится много файлов. После распаковки нажми <strong>«Удалить архив»</strong> (желательно): если копия архива не нужна, можешь выделить эту галочку — тогда исходный архив перекинется в корзину и автоматически удалится через 30 дней.
        </div>
        <div class="step-item">
          <strong>4. Прочти README.md.</strong> Там будут все наши мини-лицензии, которые можно получить на сайте, а также сертификаты на мои фирменные гайды. Если они устареют, ZIP-архив нужно незамедлительно заменить. Актуальные сертификаты действуют до <strong>февраля 2027 года (02.2027)</strong> — если срок действия закончится, гайды устареют, и создатель перевыпустит новый выпуск.
        </div>
      </div>
    </section>

    {subs_part}

    <footer>
      © 2026 DanyaHub • Создано с энтузиастом Даней и кошечками, которые грузят ёлочку 🎄🐱
    </footer>
  </div>

  <div class="modal-backdrop" id="licenseModal" role="dialog" aria-modal="true" aria-labelledby="licTitle">
    <div class="modal-box">
      <h3 id="licTitle">📜 Лицензия на отправку и использование моих гайдов</h3>
      <p>
        <strong>Лицензия на отправку и использование моих гайдов.</strong> Всё довольно просто — ты уже открыл и можешь скачать свою копию лицензии!
      </p>
      <p>
        Лицензия действительна до <strong>2027 года</strong> (актуальные сертификаты гайдов действуют до февраля 2027 года).
        Чтобы владелец был в курсе использования или пересылки фирменных гайдов, обязательно перейди в наш Telegram-канал:
      </p>
      <div class="modal-actions">
        <button type="button" class="btn-download" id="downloadLicenseBtn">⬇️ Скачать лицензию (.txt)</button>
        <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">
          ✈️ Перейти в Telegram-канал
        </a>
        <button type="button" class="drawer-link" id="closeLicenseBtn">Закрыть</button>
      </div>
    </div>
  </div>

  {snow_part}

  <script>
  (function() {{
    const burgerBtn = document.getElementById("burgerBtn");
    const burgerDrawer = document.getElementById("burgerDrawer");
    if (burgerBtn && burgerDrawer) {{
      burgerBtn.addEventListener("click", () => {{
        const open = burgerDrawer.classList.toggle("open");
        burgerBtn.setAttribute("aria-expanded", open ? "true" : "false");
      }});
    }}

    const licenseModal = document.getElementById("licenseModal");
    const openLicenseBtn = document.getElementById("openLicenseBtn");
    const closeLicenseBtn = document.getElementById("closeLicenseBtn");
    const downloadLicenseBtn = document.getElementById("downloadLicenseBtn");

    if (openLicenseBtn && licenseModal) {{
      openLicenseBtn.addEventListener("click", () => {{
        licenseModal.classList.add("open");
        if (burgerDrawer) burgerDrawer.classList.remove("open");
      }});
    }}
    if (closeLicenseBtn && licenseModal) {{
      closeLicenseBtn.addEventListener("click", () => licenseModal.classList.remove("open"));
      licenseModal.addEventListener("click", (e) => {{
        if (e.target === licenseModal) licenseModal.classList.remove("open");
      }});
    }}
    if (downloadLicenseBtn) {{
      downloadLicenseBtn.addEventListener("click", () => {{
        const licText = [
          "ЛИЦЕНЗИЯ НА ОТПРАВКУ И ИСПОЛЬЗОВАНИЕ ФИРМЕННЫХ ГАЙДОВ DANYAHUB",
          "==============================================================",
          "Владелец и создатель: Даня (DanyaHub • danyahub.site)",
          "Статус: Выдана пользователю сайта danyahub.site",
          "Срок действия лицензии: до 2027 года",
          "Сертификаты актуальности гайдов: действительны до 02.2027 (февраль 2027 года)",
          "",
          "Чтобы владелец был в курсе, загляни в Telegram-канал:",
          "https://t.me/+c-jXwsei3IRlYjgy",
          "",
          "Создано с энтузиастом Даней и кошечками, которые грузят ёлочку."
        ].join("\\n");
        const blob = new Blob([licText], {{ type: "text/plain;charset=utf-8" }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "DanyaHub_License_2027.txt";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      }});
    }}

    const snowToggle = document.getElementById("snowToggle");
    if (snowToggle) {{
      try {{
        const saved = localStorage.getItem("kdx_snow_enabled");
        if (saved === "0") {{
          snowToggle.checked = false;
          if (window.toggleKdxSnow) window.toggleKdxSnow(false);
        }}
      }} catch (e) {{}}
      snowToggle.addEventListener("change", () => {{
        if (window.toggleKdxSnow) {{
          window.toggleKdxSnow(snowToggle.checked);
        }}
      }});
    }}

    const zipContainer = document.getElementById("zipFilesContainer");
    fetch("./{manifest_json_name}", {{ cache: "no-store" }})
      .then((res) => res.ok ? res.json() : Promise.reject(new Error("Manifest not found")))
      .then((data) => {{
        const archives = Array.isArray(data.zip_archives) ? data.zip_archives : [];
        if (!archives.length) {{
          zipContainer.innerHTML = "Пока в основной ветке <code>main</code> ZIP-архив с гайдами ещё не выложен (идёт разработка). Как только появится — сразу отобразится здесь!";
          return;
        }}
        zipContainer.innerHTML = "";
        archives.forEach((arc) => {{
          const row = document.createElement("div");
          row.className = "zip-item";
          row.innerHTML =
            "<div><strong>📦 " + arc.name + "</strong><div style='font-size:12px;color:#9aa8c7;'>Путь: " + arc.path + " • Размер: " + arc.size_human + "</div></div>" +
            "<a class='btn-download' href='" + arc.download_url + "' download>⬇️ Скачать ZIP</a>";
          zipContainer.appendChild(row);
        }});
      }})
      .catch(() => {{
        zipContainer.innerHTML = "Манифест <code>{manifest_json_name}</code> ещё собирается или ZIP-архив пока в разработке.";
      }});
  }})();
  </script>
</body>
</html>
"""
    html_abs = os.path.abspath(output_html)
    os.makedirs(os.path.dirname(html_abs), exist_ok=True)
    with open(html_abs, "w", encoding="utf-8") as f:
        f.write(html)

    return html_abs, json_abs


def find_target_file(unpacked_dir: str, rel_target: str) -> str:
    direct = os.path.join(unpacked_dir, rel_target)
    if os.path.isfile(direct):
        return direct

    entries = [os.path.join(unpacked_dir, x) for x in os.listdir(unpacked_dir)]
    subdirs = [x for x in entries if os.path.isdir(x)]
    if len(subdirs) == 1:
        nested = os.path.join(subdirs[0], rel_target)
        if os.path.isfile(nested):
            return nested

    raise FileNotFoundError(f"Внутри '{unpacked_dir}' не найден файл '{rel_target}'")


def main() -> None:
    parser = argparse.ArgumentParser(description="Упаковка, распаковка, генерация сайта + JSON и правка файлов")
    subparsers = parser.add_subparsers(dest="cmd", required=True)

    p_pack = subparsers.add_parser("pack", help="Упаковать папку в .tar.gz")
    p_pack.add_argument("source_dir", help="Исходная папка")
    p_pack.add_argument("-o", "--output", default="packages/app.tar.gz", help="Куда сохранить архив")

    p_unpack = subparsers.add_parser("unpack", help="Распаковать .tar.gz")
    p_unpack.add_argument("archive", help="Путь к .tar.gz")
    p_unpack.add_argument("-d", "--dest", default="build_unpacked", help="Папка распаковки")

    p_edit = subparsers.add_parser("edit", help="Отредактировать файл (добавить снег и подписки)")
    p_edit.add_argument("target_file", help="Путь к файлу")
    p_edit.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")

    p_gen = subparsers.add_parser("gen-file", help="Сгенерировать index.html и JSON-манифест сайта")
    p_gen.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")
    p_gen.add_argument("-o", "--output", default="site_dist/index.html", help="Куда сохранить index.html")
    p_gen.add_argument("-j", "--json-out", default="site_dist/site_manifest.json", help="Куда сохранить JSON-манифест")
    p_gen.add_argument("-s", "--scan-dir", default=".", help="Папка репозитория для поиска .zip архивов")
    p_gen.add_argument("--repo", default="danlil230/Mini-Apps", help="Репозиторий GitHub (owner/name)")
    p_gen.add_argument("--branch", default="main", help="Ветка репозитория для ссылок на ZIP")

    p_build = subparsers.add_parser("build", help="Распаковать .tar.gz и отредактировать файл внутри")
    p_build.add_argument("archive", help="Путь к .tar.gz")
    p_build.add_argument("rel_target", help="Относительный путь файла внутри архива")
    p_build.add_argument("-d", "--dest", default="build_unpacked", help="Куда распаковать")
    p_build.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")

    args = parser.parse_args()

    if args.cmd == "pack":
        out = pack_tar_gz(args.source_dir, args.output)
        print(f"Упаковано: {out}")
    elif args.cmd == "unpack":
        dst = unpack_tar_gz(args.archive, args.dest)
        print(f"Распаковано в: {dst}")
    elif args.cmd == "edit":
        edited = edit_file(args.target_file, args.config)
        print(f"Отредактировано: {edited}")
    elif args.cmd == "gen-file":
        html_file, json_file = generate_site_bundle(
            config_path=args.config,
            output_html=args.output,
            output_json=args.json_out,
            scan_dir=args.scan_dir,
            repo=args.repo,
            branch=args.branch,
        )
        print(f"Сайт создан: {html_file} | JSON-манифест: {json_file}")
    elif args.cmd == "build":
        dst = unpack_tar_gz(args.archive, args.dest)
        target = find_target_file(dst, args.rel_target)
        edited = edit_file(target, args.config)
        print(f"Распаковано в '{dst}', отредактирован файл '{edited}'")


if __name__ == "__main__":
    main()
