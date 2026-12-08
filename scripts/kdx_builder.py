import argparse
import json
import os
import shutil
import tarfile

SNOW_START = "<!-- KDX_SNOW_START -->"
SNOW_END = "<!-- KDX_SNOW_END -->"
SUBS_START = "<!-- KDX_SUBS_START -->"
SUBS_END = "<!-- KDX_SUBS_END -->"

DEFAULT_EXCLUDES = {".git", "__pycache__", ".venv", "venv", "node_modules", "build_unpacked"}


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
  function loop() {{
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
    requestAnimationFrame(loop);
  }}
  loop();
}})();
</script>
{SNOW_END}"""


def make_subs_html(subs: list[dict]) -> str:
    data_json = json.dumps(subs, ensure_ascii=False)
    return f"""{SUBS_START}
<section id="kdx-subs-box" style="margin:16px 0;padding:18px;border:1px solid #05d9e8;border-radius:14px;background:#0f1528;color:#fff;">
  <h3 style="margin:0 0 10px;color:#05d9e8;">Встроенные подписки</h3>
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
    row.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 12px;border-radius:10px;background:#070913;";
    const left = document.createElement("div");
    left.innerHTML = "<strong>" + item.name + "</strong><div style='font-size:12px;color:#8a99ad;'>" + (item.note || "Вставьте в клиент") + "</div>";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "Скопировать";
    btn.style.cssText = "padding:8px 14px;border:none;border-radius:8px;cursor:pointer;font-weight:700;background:#ff2a6d;color:#fff;";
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


def generate_standalone_html(config_path: str, output_file: str) -> str:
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

    snow_part = make_snow_html(max_flakes) if snow_enabled else ""
    subs_part = make_subs_html(subs)

    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>KDX — Встроенные подписки</title>
  <style>
    body {{
      margin: 0;
      padding: 20px;
      background: #070913;
      color: #ffffff;
      font-family: system-ui, -apple-system, sans-serif;
    }}
    .wrap {{
      max-width: 760px;
      margin: 0 auto;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h2 style="margin:0 0 6px;">KDX Hub • v2rayNG</h2>
    <p style="margin:0 0 16px;color:#8a99ad;font-size:14px;">Сгенерированный файл со встроенными подписками и снежным фоном.</p>
    {subs_part}
  </div>
  {snow_part}
</body>
</html>
"""
    out_abs = os.path.abspath(output_file)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    with open(out_abs, "w", encoding="utf-8") as f:
        f.write(html)
    return out_abs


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
    parser = argparse.ArgumentParser(description="Упаковка, распаковка, генерация и правка файлов из .tar.gz")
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

    p_gen = subparsers.add_parser("gen-file", help="Сгенерировать готовый файл из конфига")
    p_gen.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")
    p_gen.add_argument("-o", "--output", default="build_unpacked/kdx_subs.html", help="Куда сохранить файл")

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
        created = generate_standalone_html(args.config, args.output)
        print(f"Файл создан: {created}")
    elif args.cmd == "build":
        dst = unpack_tar_gz(args.archive, args.dest)
        target = find_target_file(dst, args.rel_target)
        edited = edit_file(target, args.config)
        print(f"Распаковано в '{dst}', отредактирован файл '{edited}'")


if __name__ == "__main__":
    main()
