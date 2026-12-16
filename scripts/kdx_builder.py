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
<canvas id="kdx-snow" style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:5;opacity:0.75;"></canvas>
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
    r: Math.random() * 2.4 + 1.1,
    vy: Math.random() * 1.05 + 0.45,
    vx: (Math.random() - 0.5) * 0.65,
    a: Math.random() * 0.55 + 0.3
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
        ctx.fillStyle = "rgba(219, 238, 255, " + f.a + ")";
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
<section id="kdx-subs-box" class="card-panel">
  <div class="section-head">
    <span class="badge-blue">КОНФИГИ И ПОДПИСКИ</span>
    <h3>⚡ Встроенные подписки</h3>
  </div>
  <div id="kdx-subs-items" class="subs-list"></div>
</section>
<script>
(function() {{
  const list = {data_json};
  const wrap = document.getElementById("kdx-subs-items");
  if (!wrap) return;
  wrap.innerHTML = "";
  list.forEach((item) => {{
    const row = document.createElement("div");
    row.className = "sub-row";
    const left = document.createElement("div");
    left.innerHTML = "<strong>" + item.name + "</strong><div class='sub-note'>" + (item.note || "Вставьте в клиент") + "</div>";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn-primary";
    btn.textContent = "Скопировать";
    btn.onclick = () => {{
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(item.url).then(() => {{
          btn.textContent = "Скопировано ✓";
          setTimeout(() => (btn.textContent = "Скопировать"), 1800);
        }});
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
        "zip_password_hint": "danya1234",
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
      --bg-deep: #040b1a;
      --bg-mid: #08152e;
      --card: rgba(12, 27, 58, 0.86);
      --card-inner: rgba(7, 16, 36, 0.88);
      --border: rgba(56, 189, 248, 0.28);
      --border-strong: rgba(56, 189, 248, 0.55);
      --text: #f0f6ff;
      --muted: #9ec0e6;
      --blue: #2563eb;
      --blue-bright: #3b82f6;
      --sky: #38bdf8;
      --cyan: #06b6d4;
      --ok: #22c55e;
      --warn: #f59e0b;
      --seal-red: #ef4444;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      padding: 0 16px 56px;
      background:
        radial-gradient(circle at 12% 6%, rgba(37, 99, 235, 0.34), transparent 38%),
        radial-gradient(circle at 88% 12%, rgba(56, 189, 248, 0.24), transparent 40%),
        radial-gradient(circle at 50% 90%, rgba(14, 165, 233, 0.16), transparent 45%),
        linear-gradient(180deg, var(--bg-deep) 0%, var(--bg-mid) 100%);
      color: var(--text);
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      min-height: 100vh;
    }}
    .wrap {{
      max-width: 920px;
      margin: 0 auto;
      position: relative;
      z-index: 10;
    }}

    /* Верхняя панель */
    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 13px 16px;
      margin: 16px 0 20px;
      border-radius: 16px;
      background: var(--card);
      border: 1px solid var(--border);
      backdrop-filter: blur(12px);
      box-shadow: 0 10px 30px rgba(2, 8, 23, 0.45);
    }}
    .brand-mini {{
      display: flex;
      align-items: center;
      gap: 10px;
    }}
    .burger-btn {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 9px 14px;
      border-radius: 11px;
      border: 1px solid var(--border-strong);
      background: rgba(15, 35, 74, 0.9);
      color: #ffffff;
      font-weight: 700;
      font-size: 14px;
      cursor: pointer;
      transition: all 0.2s ease;
    }}
    .burger-btn:hover {{
      background: var(--blue);
      border-color: var(--sky);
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
      background: var(--sky);
    }}

    /* Рычажок снежка */
    .snow-switch-wrap {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-size: 13px;
      font-weight: 600;
      color: #dbeafe;
    }}
    .switch {{
      position: relative;
      display: inline-block;
      width: 48px;
      height: 26px;
    }}
    .switch input {{ opacity: 0; width: 0; height: 0; }}
    .slider {{
      position: absolute;
      cursor: pointer;
      inset: 0;
      background: #132852;
      border: 1px solid var(--border);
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
      background: #e0f2fe;
      transition: .25s;
      border-radius: 50%;
    }}
    input:checked + .slider {{
      background: linear-gradient(90deg, var(--blue-bright), var(--sky));
      border-color: var(--sky);
    }}
    input:checked + .slider:before {{
      transform: translateX(22px);
      background: #041024;
    }}

    /* Бургер-меню */
    .drawer {{
      display: none;
      margin: -12px 0 20px;
      padding: 16px;
      border-radius: 16px;
      background: rgba(10, 23, 50, 0.96);
      border: 1px solid var(--border-strong);
      box-shadow: 0 14px 34px rgba(2, 8, 23, 0.6);
    }}
    .drawer.open {{ display: block; }}
    .drawer-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}
    .drawer-link {{
      padding: 10px 15px;
      border-radius: 11px;
      border: 1px solid var(--border);
      background: rgba(23, 49, 99, 0.75);
      color: #f0f6ff;
      font-weight: 600;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
      transition: all 0.18s ease;
    }}
    .drawer-link:hover {{
      border-color: var(--sky);
      background: var(--blue);
    }}
    .drawer-link.license-trigger {{
      background: linear-gradient(135deg, #1d4ed8, #0284c7);
      border-color: var(--sky);
      color: #ffffff;
    }}

    /* Главная шапка с котиком */
    .hero {{
      text-align: center;
      padding: 32px 22px;
      border-radius: 22px;
      background: linear-gradient(160deg, rgba(15, 34, 72, 0.92), rgba(7, 17, 38, 0.95));
      border: 1px solid var(--border-strong);
      box-shadow: 0 16px 42px rgba(2, 8, 23, 0.55);
      margin-bottom: 22px;
    }}
    .cat-logo {{
      width: 96px;
      height: 96px;
      margin: 0 auto 14px;
      border-radius: 24px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(135deg, #38bdf8, #2563eb, #06b6d4);
      padding: 3px;
      box-shadow: 0 0 28px rgba(56, 189, 248, 0.42);
    }}
    .cat-inner {{
      width: 100%;
      height: 100%;
      border-radius: 21px;
      background: #061024;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .domain-badge {{
      display: inline-block;
      padding: 5px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.3px;
      color: #031126;
      background: linear-gradient(90deg, #7dd3fc, #38bdf8);
      margin-bottom: 12px;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: clamp(24px, 4vw, 35px);
      line-height: 1.2;
      color: #ffffff;
      text-shadow: 0 2px 16px rgba(56, 189, 248, 0.3);
    }}
    .subtitle {{
      margin: 0 auto 18px;
      max-width: 620px;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.5;
    }}
    .hero-actions {{
      display: flex;
      justify-content: center;
      flex-wrap: wrap;
      gap: 12px;
    }}
    .tg-btn {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 11px 18px;
      border-radius: 12px;
      background: linear-gradient(135deg, #0ea5e9, #2563eb);
      color: #ffffff;
      font-weight: 700;
      font-size: 14px;
      text-decoration: none;
      box-shadow: 0 8px 22px rgba(14, 165, 233, 0.35);
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .tg-btn:hover {{
      transform: translateY(-2px);
      box-shadow: 0 12px 28px rgba(14, 165, 233, 0.5);
    }}
    .btn-outline {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 11px 18px;
      border-radius: 12px;
      background: rgba(15, 35, 74, 0.85);
      border: 1px solid var(--border-strong);
      color: #e0f2fe;
      font-weight: 700;
      font-size: 14px;
      cursor: pointer;
      transition: all 0.18s ease;
    }}
    .btn-outline:hover {{
      background: rgba(37, 99, 235, 0.35);
      border-color: #7dd3fc;
    }}

    /* Две плашечки рядом */
    .cards-row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 22px;
    }}
    @media (max-width: 680px) {{
      .cards-row {{ grid-template-columns: 1fr; }}
    }}
    .info-card {{
      background: var(--card);
      border-radius: 18px;
      padding: 22px;
      border: 1px solid var(--border);
      backdrop-filter: blur(10px);
      box-shadow: 0 10px 28px rgba(2, 8, 23, 0.4);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .card-sec {{ border-top: 3px solid var(--sky); }}
    .card-hub {{ border-top: 3px solid var(--blue-bright); }}
    .card-tag {{
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.6px;
      color: var(--sky);
      margin-bottom: 6px;
    }}
    .info-card h2 {{
      margin: 0 0 10px;
      font-size: 20px;
      color: #ffffff;
    }}
    .info-card p {{
      margin: 0 0 16px;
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
      font-weight: 600;
      padding: 6px 11px;
      border-radius: 9px;
      background: rgba(30, 64, 175, 0.35);
      border: 1px solid var(--border);
      color: #dbeafe;
      text-decoration: none;
    }}
    .pill:hover {{
      border-color: var(--sky);
      color: #ffffff;
    }}

    /* Панели разделов */
    .card-panel {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 24px;
      margin-bottom: 22px;
      backdrop-filter: blur(10px);
      box-shadow: 0 12px 32px rgba(2, 8, 23, 0.45);
    }}
    .section-head {{
      margin-bottom: 14px;
    }}
    .section-head h3 {{
      margin: 6px 0 0;
      font-size: 21px;
      color: #ffffff;
    }}
    .badge-blue {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 8px;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.5px;
      background: rgba(56, 189, 248, 0.18);
      border: 1px solid var(--border-strong);
      color: var(--sky);
    }}

    /* Сканер ZIP */
    .zip-files-box {{
      padding: 16px;
      border-radius: 14px;
      background: var(--card-inner);
      border: 1px solid var(--border);
      margin-bottom: 18px;
    }}
    .zip-item {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      padding: 12px 14px;
      border-radius: 12px;
      background: rgba(15, 34, 72, 0.85);
      border: 1px solid var(--border);
      margin-top: 10px;
    }}
    .btn-primary {{
      padding: 9px 16px;
      border-radius: 10px;
      border: none;
      background: linear-gradient(135deg, var(--blue-bright), var(--cyan));
      color: #ffffff;
      font-weight: 700;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
      transition: transform 0.15s ease, filter 0.15s ease;
    }}
    .btn-primary:hover {{
      transform: translateY(-1px);
      filter: brightness(1.08);
    }}

    /* Инструкция распаковки */
    .steps-list {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .step-item {{
      padding: 16px 18px;
      border-radius: 14px;
      background: var(--card-inner);
      border: 1px solid var(--border);
      border-left: 4px solid var(--sky);
      font-size: 14px;
      line-height: 1.6;
      color: #e2eeff;
    }}
    .step-item strong {{ color: #7dd3fc; }}
    .warn-callout {{
      margin-bottom: 10px;
      padding: 10px 12px;
      border-radius: 10px;
      background: rgba(245, 158, 11, 0.14);
      border: 1px solid rgba(245, 158, 11, 0.45);
      color: #fde68a;
      font-weight: 600;
      font-size: 13px;
    }}
    .pass-box {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      margin-top: 8px;
      padding: 6px 12px;
      border-radius: 9px;
      background: rgba(37, 99, 235, 0.25);
      border: 1px solid var(--border-strong);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 14px;
      color: #ffffff;
    }}
    .copy-mini {{
      padding: 4px 9px;
      border-radius: 7px;
      border: 1px solid var(--sky);
      background: #0c2147;
      color: #7dd3fc;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }}

    /* Подписки */
    .subs-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .sub-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      padding: 13px 15px;
      border-radius: 13px;
      background: var(--card-inner);
      border: 1px solid var(--border);
    }}
    .sub-note {{
      font-size: 12px;
      color: var(--muted);
      margin-top: 2px;
    }}

    /* Модальное окно Лицензии + Генератор с печатью ОПЕЧАТАНО */
    .modal-backdrop {{
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 18, 0.84);
      z-index: 60;
      align-items: center;
      justify-content: center;
      padding: 16px;
      overflow-y: auto;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal-box {{
      max-width: 580px;
      width: 100%;
      background: #0b1938;
      border: 1px solid var(--border-strong);
      border-radius: 20px;
      padding: 24px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.75);
    }}
    .modal-box h3 {{
      margin: 0 0 10px;
      color: #ffffff;
      font-size: 20px;
    }}
    .modal-box p {{
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.55;
    }}
    .gen-form {{
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin: 14px 0;
    }}
    .gen-input {{
      flex: 1 1 220px;
      padding: 10px 13px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      background: #061024;
      color: #ffffff;
      font-size: 14px;
      outline: none;
    }}
    .gen-input:focus {{
      border-color: var(--sky);
    }}
    .license-doc {{
      position: relative;
      margin-top: 14px;
      padding: 18px;
      border-radius: 14px;
      background: linear-gradient(145deg, #07132b, #0d2147);
      border: 1px solid var(--sky);
      color: #e2eeff;
      font-size: 13px;
      line-height: 1.6;
    }}
    .seal-badge {{
      display: inline-block;
      padding: 3px 10px;
      border: 2px solid var(--seal-red);
      border-radius: 6px;
      color: #fca5a5;
      background: rgba(239, 68, 68, 0.14);
      font-weight: 900;
      font-size: 11px;
      letter-spacing: 1.2px;
      text-transform: uppercase;
      transform: rotate(-3deg);
      margin-bottom: 8px;
    }}
    .sig-line {{
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px dashed rgba(125, 211, 252, 0.35);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      color: #93c5fd;
    }}
    .sig-hand {{
      font-family: Georgia, "Times New Roman", serif;
      font-style: italic;
      font-size: 16px;
      color: #7dd3fc;
    }}
    .modal-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 16px;
    }}

    /* Подвал */
    footer {{
      text-align: center;
      margin-top: 28px;
      padding: 18px 12px;
      border-top: 1px solid var(--border);
      font-size: 13px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <nav class="topbar" aria-label="Навигация">
      <div class="brand-mini">
        <button type="button" class="burger-btn" id="burgerBtn" aria-expanded="false">
          <span class="burger-lines"><span></span><span></span><span></span></span>
          <span>Меню</span>
        </button>
      </div>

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
        <button type="button" class="drawer-link license-trigger" id="openLicenseBtn">📜 Индивидуальная лицензия</button>
        <a class="drawer-link" href="#zip-guides">📦 ZIP-архив и инструкция</a>
        <a class="drawer-link" href="#kdx-subs-box">⚡ Конфиги и подписки</a>
        <a class="drawer-link" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">✈️ Telegram-канал</a>
      </div>
    </div>

    <header class="hero">
      <div class="cat-logo" title="DanyaHub Cat">
        <div class="cat-inner">
          <svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M14 26L10 10L25 18C27.2 17.3 29.6 17 32 17C34.4 17 36.8 17.3 39 18L54 10L50 26C52.6 29.4 54 33.5 54 38C54 49 44.2 55 32 55C19.8 55 10 49 10 38C10 33.5 11.4 29.4 14 26Z" fill="#0d2247" stroke="#38bdf8" stroke-width="2.5" stroke-linejoin="round"/>
            <path d="M15 22L13 13L22 18" fill="#2563eb"/>
            <path d="M49 22L51 13L42 18" fill="#2563eb"/>
            <circle cx="24" cy="35" r="3.5" fill="#7dd3fc"/>
            <circle cx="40" cy="35" r="3.5" fill="#7dd3fc"/>
            <circle cx="25" cy="34" r="1.2" fill="#ffffff"/>
            <circle cx="41" cy="34" r="1.2" fill="#ffffff"/>
            <path d="M29 41L32 44L35 41H29Z" fill="#38bdf8"/>
            <path d="M26 46C28 48 30.5 48 32 45.5C33.5 48 36 48 38 46" stroke="#7dd3fc" stroke-width="2" stroke-linecap="round"/>
            <line x1="6" y1="36" x2="16" y2="38" stroke="#93c5fd" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="6" y1="42" x2="16" y2="41" stroke="#93c5fd" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="48" y1="38" x2="58" y2="36" stroke="#93c5fd" stroke-width="1.8" stroke-linecap="round"/>
            <line x1="48" y1="41" x2="58" y2="42" stroke="#93c5fd" stroke-width="1.8" stroke-linecap="round"/>
          </svg>
        </div>
      </div>
      <div class="domain-badge">danyahub.site • Домен свой</div>
      <h1>Встречайте новый сайт на новом домене!</h1>
      <p class="subtitle">Официальная панель управления Дани: конфиги, защищённые ZIP-архивы с инструкциями и лицензии.</p>

      <div class="hero-actions">
        <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/>
          </svg>
          <span>Telegram-канал DanyaHub</span>
        </a>
        <button type="button" class="btn-outline" id="heroLicenseBtn">📜 Получить лицензию</button>
      </div>
    </header>

    <section class="cards-row">
      <article class="info-card card-sec">
        <div>
          <div class="card-tag">HTTPS • Защита соединения</div>
          <h2>Безопасность</h2>
          <p>
            Сайт работает по защищённому <strong>HTTPS-протоколу</strong> — браузеры не будут тебе писать,
            что «данные могут перехватить злоумышленники». Соединение зашифровано и проверено.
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
            Панель управления. Здесь ты можешь скачать мои конфиги, когда я их выложу,
            а также забрать <strong>ZIP-архив</strong> и десятку гайдов с <code>README.md</code>.
          </p>
        </div>
        <div class="pill-list">
          <a class="pill" href="#kdx-subs-box">⚡ Конфиги</a>
          <a class="pill" href="#zip-guides">📦 ZIP-архив</a>
          <a class="pill" href="#zip-guides">📘 README.md и гайды</a>
        </div>
      </article>
    </section>

    <section class="card-panel" id="zip-guides">
      <div class="section-head">
        <span class="badge-blue">АРХИВ И РАСПАКОВКА</span>
        <h3>📦 ZIP-архив и короткая инструкция</h3>
      </div>

      <div class="zip-files-box">
        <div style="font-weight:700;color:var(--sky);font-size:14px;">🔍 Сканер репозитория (ветка main • {manifest_json_name}):</div>
        <div id="zipFilesContainer" style="font-size:13px;color:var(--muted);margin-top:6px;">
          Проверяем наличие ZIP-архивов в репозитории...
        </div>
      </div>

      <div class="steps-list">
        <div class="step-item">
          <div class="warn-callout">
            ⚠️ Внимание: Google Files не может распаковать этот архив, так как он сильно зашифрован и там имеется пароль!
          </div>
          <strong>1. Как распаковать безопасно:</strong> если у тебя <strong>Xiaomi</strong> или другое устройство, зайди в <strong>системный проводник</strong> (стандартный «Проводник» / «Мои файлы»), найди наш скачанный архив, нажми на него и введи пароль:
          <div>
            <span class="pass-box">
              <span>Пароль: <strong id="zipPassText">danya1234</strong></span>
              <button type="button" class="copy-mini" id="copyPassBtn">Копировать</button>
            </span>
          </div>
        </div>

        <div class="step-item">
          <strong>2. Всё необходимое в архиве уже имеется:</strong> внутри есть первая инструкция <code>README.md</code> и приложенная лицензия при необходимости. Она действует до <strong>2027 года</strong> и является <strong>общественной</strong> (подходит для личного использования и отправки друзьям). Чтобы публиковать контент в сеть, получи индивидуальную подписанную лицензию прямо на сайте:
          <div style="margin-top:10px;">
            <button type="button" class="btn-primary" id="inlineLicenseBtn">🖋️ Сгенерировать индивидуальную лицензию</button>
          </div>
        </div>
      </div>
    </section>

    {subs_part}

    <footer>
      © 2026 DanyaHub • Создано с энтузиастом Даней и кошечками, которые грузят ёлочку 🎄🐱
    </footer>
  </div>

  <!-- Модальное окно генерации индивидуальной лицензии -->
  <div class="modal-backdrop" id="licenseModal" role="dialog" aria-modal="true" aria-labelledby="licTitle">
    <div class="modal-box">
      <h3 id="licTitle">📜 Индивидуальная лицензия DanyaHub</h3>
      <p>
        Общественная лицензия уже вложена в архив и действует до <strong>2027 года</strong>.
        Если ты хочешь <strong>публиковать контент в сеть</strong> (а не просто делиться с друзьями), впиши своё имя или ник и сгенерируй индивидуальную подписанную лицензию:
      </p>

      <div class="gen-form">
        <input type="text" class="gen-input" id="holderNameInput" placeholder="Введи своё имя или никнейм..." maxlength="48" />
        <button type="button" class="btn-primary" id="generateLicenseBtn">⚡ Сгенерировать</button>
      </div>

      <div class="license-doc" id="licensePreview">
        <div class="seal-badge">ОПЕЧАТАНО</div>
        <div><strong>ИНДИВИДУАЛЬНАЯ ЛИЦЕНЗИЯ НА ПУБЛИКАЦИЮ КОНТЕНТА DANYAHUB</strong></div>
        <div style="margin-top:6px;">Выдана пользователю: <strong id="licHolderOut">Гость DanyaHub</strong></div>
        <div>Номер документа: <strong id="licIdOut">DH-2026-8841</strong></div>
        <div>Права: разрешено использование, отправка и публикация в сеть со ссылкой на DanyaHub.</div>
        <div>Срок действия: <strong>до 2027 года</strong> • Статус: <strong>Подписано и опечатано</strong></div>
        <div class="sig-line">
          <span>Подпись владельца: <span class="sig-hand">Даня • DanyaHub</span></span>
          <span id="licDateOut">2026</span>
        </div>
      </div>

      <div class="modal-actions">
        <button type="button" class="btn-primary" id="downloadLicenseBtn">⬇️ Скачать подписанную лицензию</button>
        <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">
          ✈️ Telegram-канал
        </a>
        <button type="button" class="drawer-link" id="closeLicenseBtn">Закрыть</button>
      </div>
    </div>
  </div>

  {snow_part}

  <script>
  (function() {{
    // 1. Бургер-меню
    const burgerBtn = document.getElementById("burgerBtn");
    const burgerDrawer = document.getElementById("burgerDrawer");
    if (burgerBtn && burgerDrawer) {{
      burgerBtn.addEventListener("click", () => {{
        const open = burgerDrawer.classList.toggle("open");
        burgerBtn.setAttribute("aria-expanded", open ? "true" : "false");
      }});
    }}

    // 2. Копирование пароля danya1234
    const copyPassBtn = document.getElementById("copyPassBtn");
    if (copyPassBtn) {{
      copyPassBtn.addEventListener("click", () => {{
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText("danya1234").then(() => {{
            copyPassBtn.textContent = "Скопировано ✓";
            setTimeout(() => (copyPassBtn.textContent = "Копировать"), 1800);
          }});
        }} else {{
          prompt("Пароль от архива:", "danya1234");
        }}
      }});
    }}

    // 3. Модальное окно и генератор индивидуальной подписанной лицензии
    const licenseModal = document.getElementById("licenseModal");
    const openTriggers = [
      document.getElementById("openLicenseBtn"),
      document.getElementById("heroLicenseBtn"),
      document.getElementById("inlineLicenseBtn")
    ].filter(Boolean);
    const closeLicenseBtn = document.getElementById("closeLicenseBtn");
    const generateLicenseBtn = document.getElementById("generateLicenseBtn");
    const downloadLicenseBtn = document.getElementById("downloadLicenseBtn");
    const holderNameInput = document.getElementById("holderNameInput");
    const licHolderOut = document.getElementById("licHolderOut");
    const licIdOut = document.getElementById("licIdOut");
    const licDateOut = document.getElementById("licDateOut");

    function refreshLicensePreview() {{
      const rawName = (holderNameInput && holderNameInput.value.trim()) || "Гость DanyaHub";
      const randomNum = Math.floor(1000 + Math.random() * 9000);
      const today = new Date().toLocaleDateString("ru-RU");
      if (licHolderOut) licHolderOut.textContent = rawName;
      if (licIdOut) licIdOut.textContent = "DH-2026-" + randomNum;
      if (licDateOut) licDateOut.textContent = "Выдано: " + today;
    }}

    openTriggers.forEach((btn) => {{
      btn.addEventListener("click", () => {{
        refreshLicensePreview();
        if (licenseModal) licenseModal.classList.add("open");
        if (burgerDrawer) burgerDrawer.classList.remove("open");
      }});
    }});

    if (generateLicenseBtn) {{
      generateLicenseBtn.addEventListener("click", refreshLicensePreview);
    }}

    if (closeLicenseBtn && licenseModal) {{
      closeLicenseBtn.addEventListener("click", () => licenseModal.classList.remove("open"));
      licenseModal.addEventListener("click", (e) => {{
        if (e.target === licenseModal) licenseModal.classList.remove("open");
      }});
    }}

    if (downloadLicenseBtn) {{
      downloadLicenseBtn.addEventListener("click", () => {{
        const holder = (licHolderOut && licHolderOut.textContent) || "Гость DanyaHub";
        const docId = (licIdOut && licIdOut.textContent) || "DH-2026-8841";
        const issued = (licDateOut && licDateOut.textContent) || "2026";
        const licText = [
          "============================================================",
          "  [ ОПЕЧАТАНО ]   ИНДИВИДУАЛЬНАЯ ЛИЦЕНЗИЯ DANYAHUB",
          "============================================================",
          "Документ №: " + docId,
          "Выдана пользователю: " + holder,
          "Статус: Индивидуальная (разрешена публикация контента в сеть)",
          "Срок действия: до 2027 года",
          issued,
          "",
          "Подпись владельца: Даня (DanyaHub • danyahub.site)",
          "Печать: [ ОПЕЧАТАНО — ПОДЛИННИК DANYAHUB ]",
          "",
          "Telegram-канал владельца (чтобы быть в курсе):",
          "https://t.me/+c-jXwsei3IRlYjgy",
          "",
          "Создано с энтузиастом Даней и кошечками, которые грузят ёлочку."
        ].join("\\n");
        const blob = new Blob([licText], {{ type: "text/plain;charset=utf-8" }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "DanyaHub_Individual_License_2027.txt";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      }});
    }}

    // 4. Рычажок снежка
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

    // 5. Загрузка JSON-манифеста и вывод найденных ZIP-архивов
    const zipContainer = document.getElementById("zipFilesContainer");
    fetch("./{manifest_json_name}", {{ cache: "no-store" }})
      .then((res) => res.ok ? res.json() : Promise.reject(new Error("Manifest not found")))
      .then((data) => {{
        const archives = Array.isArray(data.zip_archives) ? data.zip_archives : [];
        if (!archives.length) {{
          zipContainer.innerHTML = "ZIP-архив появится здесь автоматически сразу после загрузки в ветку <code>main</code>.";
          return;
        }}
        zipContainer.innerHTML = "";
        archives.forEach((arc) => {{
          const row = document.createElement("div");
          row.className = "zip-item";
          row.innerHTML =
            "<div><strong>📦 " + arc.name + "</strong><div class='sub-note'>Путь: " + arc.path + " • Размер: " + arc.size_human + "</div></div>" +
            "<a class='btn-primary' href='" + arc.download_url + "' download>⬇️ Скачать ZIP</a>";
          zipContainer.appendChild(row);
        }});
      }})
      .catch(() => {{
        zipContainer.innerHTML = "Сканер ожидает появление ZIP-архива в ветке <code>main</code>.";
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
