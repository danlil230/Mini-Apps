import argparse
import base64
import bz2
import hashlib
import io
import json
import lzma
import os
import shutil
import tarfile
import zipfile
from datetime import datetime, timezone

SNOW_START = "<!-- KDX_SNOW_START -->"
SNOW_END = "<!-- KDX_SNOW_END -->"
SUBS_START = "<!-- KDX_SUBS_START -->"
SUBS_END = "<!-- KDX_SUBS_END -->"

DEFAULT_PASSWORD = "danya1234"

DEFAULT_EXCLUDES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "build_unpacked",
    "site_dist",
}

DEFAULT_TOPIC_GUIDES: list[tuple[str, bytes]] = [
    (
        "guides/01_setevye_i_proksi_gaydy.md",
        (
            "# Гайд: Сетевые настройки и правила маршрутизации\n\n"
            "- Разделение трафика по доменам и правилам.\n"
            "- Проверка реальной доступности вместо простого TCP-пинга.\n"
            "- Единый пароль архивов DanyaHub: `danya1234`.\n"
        ).encode("utf-8"),
    ),
    (
        "guides/02_linux_vps_i_avtomatizaciya.md",
        (
            "# Гайд: Linux VPS и автоматизация сборок\n\n"
            "- Держим скрипты и манифесты в репозитории (ветка `main`).\n"
            "- Исходники читаются из папки `file`.\n"
            "- Контролируем размер каталогов и логи сборки.\n"
        ).encode("utf-8"),
    ),
    (
        "guides/03_windows_i_mobilnye_ustroystva.md",
        (
            "# Гайд: Распаковка на Android и Windows\n\n"
            "- Для архивов с паролем используй встроенный проводник или надёжный архиватор.\n"
            "- Пароль по умолчанию: `danya1234`.\n"
        ).encode("utf-8"),
    ),
]


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} Б"
    if size_bytes < 1024 * 1024:
        return f"{round(size_bytes / 1024, 1)} КБ"
    return f"{round(size_bytes / (1024 * 1024), 2)} МБ"


def obfuscate_payload(raw: bytes, password: str) -> bytes:
    """Формирует защищённый блок с заголовком и побайтовым XOR по ключу пароля."""
    key = hashlib.sha256(password.encode("utf-8")).digest()
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))
    header = b"KDXENC1\n" + base64.b64encode(xored)
    return header


def build_individual_license_text(user_name: str, extra_salt: str = "", password: str = DEFAULT_PASSWORD) -> tuple[str, str]:
    clean_user = (user_name or "Гость DanyaHub").strip()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    digest = hashlib.sha256(f"{clean_user}|{now_iso}|{extra_salt}".encode("utf-8")).hexdigest().upper()
    doc_id = f"DH-2027-{digest[:8]}"
    variants = [
        "РЕДАКЦИЯ А (Сетевая публикация и репосты)",
        "РЕДАКЦИЯ Б (Расширенная редакция для авторов)",
        "РЕДАКЦИЯ В (Персональный релиз с правом публикации)",
    ]
    variant_label = variants[int(digest[8:10], 16) % len(variants)]

    text = (
        "============================================================\n"
        "  [ ОПЕЧАТАНО ]   ИНДИВИДУАЛЬНАЯ ЛИЦЕНЗИЯ DANYAHUB\n"
        "============================================================\n"
        f"Номер документа: {doc_id}\n"
        f"Вариант лицензии: {variant_label}\n"
        f"Выдана пользователю: {clean_user}\n"
        f"Дата выпуска: {now_iso}\n"
        "Срок действия: до 2027 года\n"
        f"Единый пароль архивов: {password}\n"
        "Статус: ПОДПИСАНО И ОПЕЧАТАНО\n\n"
        "Условия:\n"
        "- Общественная лицензия в архиве действует до 2027 года для личного\n"
        "  использования и обмена с друзьями.\n"
        "- Данная индивидуальная лицензия разрешает публикацию контента\n"
        "  в сеть с указанием источника DanyaHub (danyahub.site).\n\n"
        "Подпись создателя: Даня (DanyaHub)\n"
        "Печать: [ ОПЕЧАТАНО — DANYAHUB ]\n"
    )
    return doc_id, text


def collect_package_files(
    source_dir: str = "file",
    user_name: str = "Гость DanyaHub",
    extra_salt: str = "",
    password: str = DEFAULT_PASSWORD,
) -> tuple[str, list[tuple[str, bytes]]]:
    src = os.path.abspath(source_dir)
    os.makedirs(src, exist_ok=True)

    doc_id, lic_text = build_individual_license_text(user_name, extra_salt=extra_salt, password=password)
    collected_files: list[tuple[str, bytes]] = []

    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES]
        for fname in sorted(files):
            full_path = os.path.join(root, fname)
            if os.path.isfile(full_path):
                rel_name = os.path.relpath(full_path, src).replace("\\", "/")
                with open(full_path, "rb") as f:
                    collected_files.append((f"file/{rel_name}", f.read()))

    if not collected_files:
        for rel_guide, guide_bytes in DEFAULT_TOPIC_GUIDES:
            collected_files.append((rel_guide, guide_bytes))

    readme_bytes = (
        f"# Здесь архивы — DanyaHub ({user_name})\n\n"
        f"- Номер лицензии: `{doc_id}`\n"
        "- Срок действия: до 2027 года\n"
        f"- Единый пароль для архивов: `{password}`\n"
        "- Внутри собраны гайды по разным темам и файлы из папки `file`.\n"
    ).encode("utf-8")

    lic_bytes = lic_text.encode("utf-8")
    collected_files.append(("README.md", readme_bytes))
    collected_files.append(("LICENSE_INDIVIDUAL.txt", lic_bytes))
    collected_files.append(("PROTECTED/bundle.kdxenc", obfuscate_payload(readme_bytes + b"\n---\n" + lic_bytes, password)))

    return doc_id, collected_files


def _write_tar_stream(stream: io.IOBase, mode: str, files: list[tuple[str, bytes]], root_prefix: str = "danyahub_archives") -> None:
    with tarfile.open(fileobj=stream, mode=mode) as tar:
        for rel_name, content_bytes in files:
            info = tarfile.TarInfo(name=f"{root_prefix}/{rel_name}")
            info.size = len(content_bytes)
            tar.addfile(info, io.BytesIO(content_bytes))


def build_user_archives(
    source_dir: str = "file",
    output_tar: str = "build_unpacked/danyahub_user.tar.gz",
    output_zip: str = "build_unpacked/danyahub_user.zip",
    user_name: str = "Гость DanyaHub",
    extra_salt: str = "",
    password: str = DEFAULT_PASSWORD,
    out_dir: str | None = None,
) -> dict:
    doc_id, collected_files = collect_package_files(
        source_dir=source_dir,
        user_name=user_name,
        extra_salt=extra_salt,
        password=password,
    )

    base_out = os.path.abspath(out_dir) if out_dir else os.path.dirname(os.path.abspath(output_zip))
    os.makedirs(base_out, exist_ok=True)

    tar_abs = os.path.join(base_out, os.path.basename(output_tar)) if out_dir else os.path.abspath(output_tar)
    zip_abs = os.path.join(base_out, os.path.basename(output_zip)) if out_dir else os.path.abspath(output_zip)
    bz2_abs = os.path.join(base_out, "danyahub_user.tar.bz2")
    xz_abs = os.path.join(base_out, "danyahub_user.tar.xz")
    manifest_abs = os.path.join(base_out, "archives_index.json")

    os.makedirs(os.path.dirname(tar_abs), exist_ok=True)
    os.makedirs(os.path.dirname(zip_abs), exist_ok=True)

    with tarfile.open(tar_abs, "w:gz") as tar:
        for rel_name, content_bytes in collected_files:
            info = tarfile.TarInfo(name=f"danyahub_archives/{rel_name}")
            info.size = len(content_bytes)
            tar.addfile(info, io.BytesIO(content_bytes))

    with zipfile.ZipFile(zip_abs, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel_name, content_bytes in collected_files:
            zf.writestr(f"danyahub_archives/{rel_name}", content_bytes)

    raw_tar_buf = io.BytesIO()
    _write_tar_stream(raw_tar_buf, "w", collected_files)
    raw_tar_bytes = raw_tar_buf.getvalue()

    with open(bz2_abs, "wb") as f_bz2:
        f_bz2.write(bz2.compress(raw_tar_bytes, compresslevel=9))

    with open(xz_abs, "wb") as f_xz:
        f_xz.write(lzma.compress(raw_tar_bytes, preset=9))

    created_formats = [
        {"format": "zip", "path": zip_abs, "size": format_size(os.path.getsize(zip_abs)), "password": password},
        {"format": "tar.gz", "path": tar_abs, "size": format_size(os.path.getsize(tar_abs)), "password": password},
        {"format": "tar.bz2", "path": bz2_abs, "size": format_size(os.path.getsize(bz2_abs)), "password": password},
        {"format": "tar.xz", "path": xz_abs, "size": format_size(os.path.getsize(xz_abs)), "password": password},
    ]

    with open(manifest_abs, "w", encoding="utf-8") as mf:
        json.dump(
            {
                "label": "Здесь архивы",
                "doc_id": doc_id,
                "user": user_name,
                "password": password,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "files_count": len(collected_files),
                "formats": created_formats,
            },
            mf,
            ensure_ascii=False,
            indent=2,
        )

    return {
        "label": "Здесь архивы",
        "doc_id": doc_id,
        "user": user_name,
        "password": password,
        "source_folder": "file",
        "files_count": len(collected_files),
        "tar_path": tar_abs,
        "tar_size": format_size(os.path.getsize(tar_abs)),
        "zip_path": zip_abs,
        "zip_size": format_size(os.path.getsize(zip_abs)),
        "formats": created_formats,
    }


def read_tar_gz(archive_path: str, cat_file: str | None = None, max_chars: int = 12000) -> dict:
    arc = os.path.abspath(archive_path)
    if not os.path.isfile(arc):
        raise FileNotFoundError(f"Архив не найден: {arc}")

    entries = []
    file_count = 0
    dir_count = 0
    total_bytes = 0
    matched_text = None
    target_norm = cat_file.lstrip("./").replace("\\", "/") if cat_file else None

    with tarfile.open(arc, "r:*") as tar:
        for member in tar.getmembers():
            norm_name = member.name.lstrip("./").replace("\\", "/")
            is_dir = member.isdir()
            if is_dir:
                dir_count += 1
            else:
                file_count += 1
                total_bytes += member.size

            entries.append(
                {
                    "name": member.name,
                    "type": "dir" if is_dir else "file",
                    "size_bytes": 0 if is_dir else member.size,
                    "size_human": "-" if is_dir else format_size(member.size),
                }
            )

            if target_norm and not is_dir and matched_text is None:
                if norm_name == target_norm or norm_name.endswith("/" + target_norm):
                    extracted = tar.extractfile(member)
                    if extracted is not None:
                        raw = extracted.read(max_chars + 1)
                        truncated = len(raw) > max_chars
                        text = raw[:max_chars].decode("utf-8", errors="replace")
                        if truncated:
                            text += "\n... [вывод обрезан по лимиту символов]"
                        matched_text = {
                            "member_name": member.name,
                            "content": text,
                        }

    return {
        "archive": arc,
        "entries": entries,
        "file_count": file_count,
        "dir_count": dir_count,
        "total_bytes": total_bytes,
        "total_human": format_size(total_bytes),
        "cat": matched_text,
    }


def pack_tar_gz(source_dir: str = "file", output_tar: str = "packages/app.tar.gz", excludes: set[str] | None = None) -> str:
    src = os.path.abspath(source_dir)
    out = os.path.abspath(output_tar)
    if not os.path.isdir(src):
        raise FileNotFoundError(f"Папка не найдена: {src}")

    excl = excludes or DEFAULT_EXCLUDES
    os.makedirs(os.path.dirname(out), exist_ok=True)
    root_name = os.path.basename(src.rstrip(os.sep)) or "file"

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

    with tarfile.open(arc, "r:*") as tar:
        for member in tar.getmembers():
            member_path = os.path.abspath(os.path.join(dst, member.name))
            if not member_path.startswith(dst + os.sep) and member_path != dst:
                raise ValueError(f"Небезопасный путь в архиве: {member.name}")
        tar.extractall(path=dst)

    return dst


def scan_source_files(source_dir: str = "file") -> list[dict]:
    base = os.path.abspath(source_dir)
    if not os.path.isdir(base):
        return []
    result = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES]
        for fname in sorted(files):
            full_path = os.path.join(root, fname)
            rel_path = os.path.relpath(full_path, base).replace("\\", "/")
            sz = os.path.getsize(full_path)
            result.append({"name": fname, "path": rel_path, "size_human": format_size(sz)})
    return result


def make_snow_html(max_flakes: int = 85) -> str:
    return f"""{SNOW_START}
<canvas id="kdx-snow" style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:5;opacity:0.85;"></canvas>
<script>
(function() {{
  const c = document.getElementById("kdx-snow");
  if (!c || c.dataset.ready) return;
  c.dataset.ready = "1";
  const ctx = c.getContext("2d");
  let w = (c.width = window.innerWidth);
  let h = (c.height = window.innerHeight);
  window.KDX_SNOW_ON = true;
  window.KDX_BLIZZARD_ON = false;

  const totalFlakes = Math.max({int(max_flakes)}, 160);
  const flakes = Array.from({{ length: totalFlakes }}, (_, idx) => ({{
    x: Math.random() * w,
    y: Math.random() * h,
    r: Math.random() * 2.6 + 1.2,
    vy: Math.random() * 1.1 + 0.5,
    vx: (Math.random() - 0.5) * 0.7,
    a: Math.random() * 0.55 + 0.35,
    blizzardOnly: idx >= {int(max_flakes)}
  }}));

  window.addEventListener("resize", () => {{
    w = c.width = window.innerWidth;
    h = c.height = window.innerHeight;
  }});

  window.toggleKdxSnow = function(enabled) {{
    window.KDX_SNOW_ON = Boolean(enabled);
    c.style.display = (window.KDX_SNOW_ON || window.KDX_BLIZZARD_ON) ? "block" : "none";
    try {{ localStorage.setItem("kdx_snow_enabled", window.KDX_SNOW_ON ? "1" : "0"); }} catch (e) {{}}
  }};

  window.setKdxBlizzardMode = function(enabled) {{
    window.KDX_BLIZZARD_ON = Boolean(enabled);
    c.style.display = (window.KDX_SNOW_ON || window.KDX_BLIZZARD_ON) ? "block" : "none";
  }};

  function loop() {{
    if (window.KDX_SNOW_ON || window.KDX_BLIZZARD_ON) {{
      ctx.clearRect(0, 0, w, h);
      const isBliz = window.KDX_BLIZZARD_ON;
      for (const f of flakes) {{
        if (f.blizzardOnly && !isBliz) continue;
        ctx.beginPath();
        if (isBliz) {{
          ctx.ellipse(f.x, f.y, f.r * 2.2, f.r * 0.85, -0.35, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(235, 248, 255, " + Math.min(1, f.a + 0.25) + ")";
        }} else {{
          ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(219, 238, 255, " + f.a + ")";
        }}
        ctx.fill();

        if (isBliz) {{
          f.y += f.vy * 4.2 + 2.4;
          f.x += f.vx * 3.0 - 6.8 + Math.sin(f.y * 0.04) * 1.6;
        }} else {{
          f.y += f.vy;
          f.x += f.vx + Math.sin(f.y * 0.02) * 0.25;
        }}

        if (f.y > h + 12) {{ f.y = -12; f.x = Math.random() * (w + 160); }}
        if (f.x > w + 16) f.x = -12;
        if (f.x < -16) f.x = w + 12;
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
    <h3>⚡ Встроенные подписки и генератор конфига</h3>
  </div>
  <p class="muted-text">
    Нажми <strong>«Сгенерировать»</strong> — система соберёт персональный конфиг и сразу отправит его тебе в <strong>Загрузки</strong>.
  </p>
  <div class="gen-form">
    <input type="text" class="gen-input kdx-user-name-sync" id="cfgUserInput" placeholder="Имя или ник для индивидуального конфига..." maxlength="48" />
    <button type="button" class="btn-primary kdx-gen-config-btn" id="genDownloadConfigBtn">⚡ Сгенерировать</button>
  </div>
  <div id="cfgGenStatus" class="status-note kdx-gen-status-sync">Готово к генерации индивидуального конфига.</div>

  <div id="kdx-subs-items" class="subs-list" style="margin-top:16px;"></div>
</section>
<script>
(function() {{
  const list = {data_json};
  const wrap = document.getElementById("kdx-subs-items");
  if (wrap) {{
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
  }}

  window.triggerDanyaHubConfigDownload = function(customName, statusTarget) {{
    const who = (customName || "").trim() || "Пользователь";
    const rnd = Math.floor(100000 + Math.random() * 900000);
    const statuses = document.querySelectorAll(".kdx-gen-status-sync");
    statuses.forEach((el) => {{ el.textContent = "⏳ Думаем... Собираем конфиг из папки file для «" + who + "»"; }});
    if (statusTarget) statusTarget.textContent = "⏳ Думаем... Собираем конфиг из папки file для «" + who + "»";

    setTimeout(() => {{
      const payload = [
        "# DanyaHub Personal Config (Source: file/)",
        "USER=" + who,
        "TOKEN=DH-" + rnd,
        "SOURCE_FOLDER=file",
        "ARCHIVE_PASSWORD={DEFAULT_PASSWORD}",
        "VALID_UNTIL=2027",
        "SOURCES=" + list.map((x) => x.url).join(","),
        "CHANNEL=https://t.me/+c-jXwsei3IRlYjgy"
      ].join("\\n");

      const blob = new Blob([payload], {{ type: "text/plain;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const safeName = who.replace(/[^a-zA-Z0-9_-]+/g, "_") || "user";
      a.href = url;
      a.download = "DanyaHub_Config_" + safeName + "_" + rnd + ".txt";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);

      const doneMsg = "✅ Готово! Конфиг DH-" + rnd + " отправлен в Загрузки.";
      statuses.forEach((el) => {{ el.textContent = doneMsg; }});
      if (statusTarget) statusTarget.textContent = doneMsg;
    }}, 400);
  }};

  const genBtn = document.getElementById("genDownloadConfigBtn");
  const userInput = document.getElementById("cfgUserInput");
  if (genBtn) {{
    genBtn.addEventListener("click", () => {{
      window.triggerDanyaHubConfigDownload(userInput ? userInput.value : "", document.getElementById("cfgGenStatus"));
    }});
  }}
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
    scan_dir: str = "file",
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

    effective_scan_dir = scan_dir if os.path.isdir(scan_dir) else "file"
    source_files = scan_source_files(effective_scan_dir)

    site_manifest = {
        "site": "DanyaHub",
        "domain": "danyahub.site",
        "repo": repo,
        "branch": branch,
        "source_folder": "file",
        "archives_label": "Здесь архивы",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "zip_password_hint": DEFAULT_PASSWORD,
        "shared_password": DEFAULT_PASSWORD,
        "supported_formats": ["zip", "tar.gz", "tar.bz2", "tar.xz"],
        "license_valid_until": "2027",
        "telegram_url": "https://t.me/+c-jXwsei3IRlYjgy",
        "snow_enabled_by_default": snow_enabled,
        "source_files": source_files,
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
  <title>DanyaHub — Здесь архивы</title>
  <style>
    :root {{
      --bg-deep: #040b1a;
      --bg-mid: #08152e;
      --card: rgba(12, 27, 58, 0.88);
      --card-inner: rgba(7, 16, 36, 0.9);
      --border: rgba(56, 189, 248, 0.28);
      --border-strong: rgba(56, 189, 248, 0.58);
      --text: #f0f6ff;
      --muted: #9ec0e6;
      --blue: #2563eb;
      --blue-bright: #3b82f6;
      --sky: #38bdf8;
      --cyan: #06b6d4;
      --seal-red: #ef4444;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0 16px 104px;
      background:
        radial-gradient(circle at 12% 6%, rgba(37, 99, 235, 0.34), transparent 38%),
        radial-gradient(circle at 88% 12%, rgba(56, 189, 248, 0.24), transparent 40%),
        linear-gradient(180deg, var(--bg-deep) 0%, var(--bg-mid) 100%);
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
    .muted-text {{
      color: var(--muted);
      font-size: 14px;
      line-height: 1.55;
      margin: 0 0 12px;
    }}
    .status-note {{
      margin-top: 8px;
      font-size: 13px;
      color: #7dd3fc;
    }}

    .btn-flake-anchor {{
      position: relative !important;
      overflow: visible !important;
    }}
    .btn-corner-flake {{
      position: absolute;
      top: -7px;
      right: -6px;
      width: 17px;
      height: 17px;
      pointer-events: none;
      filter: drop-shadow(0 0 4px rgba(125, 211, 252, 0.95));
      animation: btnFlakeSpin 11s linear infinite;
      z-index: 3;
    }}
    @keyframes btnFlakeSpin {{
      0% {{ transform: rotate(0deg) scale(0.95); }}
      50% {{ transform: rotate(180deg) scale(1.08); }}
      100% {{ transform: rotate(360deg) scale(0.95); }}
    }}

    .topbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      padding: 12px 16px;
      margin: 16px 0 18px;
      border-radius: 16px;
      background: var(--card);
      border: 1px solid var(--border);
      backdrop-filter: blur(12px);
    }}
    .toggles-group {{
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 14px;
    }}
    .burger-btn {{
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 8px 14px;
      border-radius: 11px;
      border: 1px solid var(--border-strong);
      background: rgba(15, 35, 74, 0.9);
      color: #ffffff;
      font-weight: 700;
      font-size: 14px;
      cursor: pointer;
    }}
    .burger-btn:hover {{
      background: var(--blue);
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
    .snow-switch-wrap {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 700;
      color: #dbeafe;
    }}
    .switch {{
      position: relative;
      display: inline-block;
      width: 46px;
      height: 25px;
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
      height: 17px;
      width: 17px;
      left: 3px;
      bottom: 3px;
      background: #e0f2fe;
      transition: .25s;
      border-radius: 50%;
    }}
    input:checked + .slider {{
      background: linear-gradient(90deg, var(--blue-bright), var(--sky));
    }}
    input:checked + .slider:before {{
      transform: translateX(21px);
      background: #041024;
    }}
    .blizzard-pill {{
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(56, 189, 248, 0.14);
      border: 1px solid rgba(56, 189, 248, 0.35);
    }}

    .drawer {{
      display: none;
      margin: -10px 0 18px;
      padding: 14px;
      border-radius: 16px;
      background: rgba(10, 23, 50, 0.96);
      border: 1px solid var(--border-strong);
    }}
    .drawer.open {{ display: block; }}
    .drawer-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }}
    .drawer-link {{
      padding: 9px 14px;
      border-radius: 11px;
      border: 1px solid var(--border);
      background: rgba(23, 49, 99, 0.75);
      color: #f0f6ff;
      font-weight: 600;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
    }}
    .drawer-link:hover {{
      border-color: var(--sky);
      background: var(--blue);
    }}

    .tab-pane {{ display: none; }}
    .tab-pane.active {{ display: block; }}

    .hero {{
      text-align: center;
      padding: 30px 22px;
      border-radius: 22px;
      background: linear-gradient(160deg, rgba(15, 34, 72, 0.92), rgba(7, 17, 38, 0.95));
      border: 1px solid var(--border-strong);
      box-shadow: 0 16px 42px rgba(2, 8, 23, 0.55);
      margin-bottom: 18px;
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
      color: #031126;
      background: linear-gradient(90deg, #7dd3fc, #38bdf8);
      margin-bottom: 10px;
    }}
    h1 {{
      margin: 0 0 10px;
      font-size: clamp(24px, 4vw, 34px);
      line-height: 1.2;
      color: #ffffff;
    }}
    .subtitle {{
      margin: 0 auto 18px;
      max-width: 600px;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.5;
    }}
    .quick-gen-box {{
      max-width: 560px;
      margin: 0 auto 18px;
      padding: 14px;
      border-radius: 16px;
      background: rgba(6, 15, 34, 0.78);
      border: 1px solid var(--border);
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
    }}
    .btn-outline:hover {{
      background: rgba(37, 99, 235, 0.35);
    }}

    .cards-row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }}
    @media (max-width: 680px) {{
      .cards-row {{ grid-template-columns: 1fr; }}
    }}
    .info-card {{
      background: var(--card);
      border-radius: 18px;
      padding: 20px;
      border: 1px solid var(--border);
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
      margin: 0 0 8px;
      font-size: 19px;
      color: #ffffff;
    }}
    .info-card p {{
      margin: 0 0 14px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.5;
    }}
    .pill-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .pill {{
      font-size: 12px;
      font-weight: 600;
      padding: 6px 11px;
      border-radius: 9px;
      background: rgba(30, 64, 175, 0.35);
      border: 1px solid var(--border);
      color: #dbeafe;
      cursor: pointer;
    }}

    .card-panel {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 24px;
      margin-bottom: 18px;
      backdrop-filter: blur(10px);
    }}
    .section-head {{ margin-bottom: 12px; }}
    .section-head h3 {{
      margin: 6px 0 0;
      font-size: 20px;
      color: #ffffff;
    }}
    .badge-blue {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 8px;
      font-size: 11px;
      font-weight: 800;
      background: rgba(56, 189, 248, 0.18);
      border: 1px solid var(--border-strong);
      color: var(--sky);
    }}
    .files-box {{
      padding: 14px 16px;
      border-radius: 14px;
      background: var(--card-inner);
      border: 1px solid var(--border);
      margin-bottom: 16px;
    }}
    .file-chip-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
    }}
    .file-chip {{
      padding: 6px 10px;
      border-radius: 8px;
      background: rgba(37, 99, 235, 0.25);
      border: 1px solid var(--border);
      font-size: 12px;
      color: #e0f2fe;
    }}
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
    .btn-primary {{
      padding: 10px 18px;
      border-radius: 10px;
      border: none;
      background: linear-gradient(135deg, var(--blue-bright), var(--cyan));
      color: #ffffff;
      font-weight: 700;
      font-size: 13px;
      text-decoration: none;
      cursor: pointer;
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
    }}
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

    .gen-form {{
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin: 0;
    }}
    .gen-input {{
      flex: 1 1 200px;
      padding: 10px 13px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      background: #061024;
      color: #ffffff;
      font-size: 14px;
      outline: none;
    }}
    .gen-select {{
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      background: #061024;
      color: #e0f2fe;
      font-size: 13px;
      font-weight: 600;
      outline: none;
    }}
    .license-doc {{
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

    .oval-dock-wrap {{
      position: fixed;
      left: 0;
      right: 0;
      bottom: 16px;
      display: flex;
      justify-content: center;
      padding: 0 12px;
      z-index: 45;
      pointer-events: none;
    }}
    .oval-dock {{
      pointer-events: auto;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(7, 18, 42, 0.94);
      border: 1px solid var(--border-strong);
      backdrop-filter: blur(14px);
      box-shadow: 0 14px 36px rgba(2, 8, 23, 0.72), 0 0 22px rgba(56, 189, 248, 0.22);
      max-width: 100%;
      overflow-x: auto;
    }}
    .oval-tab {{
      border: none;
      background: transparent;
      color: var(--muted);
      font-weight: 700;
      font-size: 13px;
      padding: 9px 15px;
      border-radius: 999px;
      cursor: pointer;
      white-space: nowrap;
      transition: all 0.2s ease;
    }}
    .oval-tab:hover {{
      color: #ffffff;
      background: rgba(37, 99, 235, 0.28);
    }}
    .oval-tab.active {{
      color: #031126;
      background: linear-gradient(90deg, #7dd3fc, #38bdf8);
      box-shadow: 0 4px 14px rgba(56, 189, 248, 0.4);
    }}

    #blizzardMessCanvas {{
      position: fixed;
      inset: 0;
      width: 100%;
      height: 100%;
      z-index: 55;
      pointer-events: none;
      display: none;
    }}
    #blizzardMessCanvas.shovel-active {{
      pointer-events: auto;
      touch-action: none;
      cursor: grab;
    }}
    #jumpingSantaCat {{
      position: fixed;
      width: 92px;
      height: 106px;
      z-index: 62;
      pointer-events: none;
      display: none;
      filter: drop-shadow(0 8px 18px rgba(0, 0, 0, 0.55));
      transition: transform 0.08s linear;
    }}
    #oyOverlay {{
      position: fixed;
      inset: 0;
      z-index: 70;
      background: rgba(2, 7, 20, 0.78);
      backdrop-filter: blur(6px);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 18px;
      text-align: center;
    }}
    #oyOverlay.open {{
      display: flex;
    }}
    .oy-card {{
      max-width: 440px;
      width: 100%;
      padding: 28px 22px;
      border-radius: 24px;
      background: linear-gradient(155deg, #0c214a, #07132c);
      border: 2px solid var(--sky);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.8);
    }}
    .oy-big {{
      font-size: clamp(44px, 10vw, 64px);
      font-weight: 900;
      color: #ffffff;
      line-height: 1.05;
      margin-bottom: 10px;
      text-shadow: 0 4px 22px rgba(56, 189, 248, 0.65);
    }}
    .oy-sub {{
      font-size: 16px;
      color: #dbeafe;
      margin-bottom: 18px;
      line-height: 1.45;
    }}
    #shovelHud {{
      position: fixed;
      top: 14px;
      left: 50%;
      transform: translateX(-50%);
      z-index: 66;
      display: none;
      align-items: center;
      gap: 10px;
      padding: 9px 16px;
      border-radius: 999px;
      background: rgba(7, 20, 48, 0.95);
      border: 1px solid var(--sky);
      color: #ffffff;
      font-size: 13px;
      font-weight: 700;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.6);
      white-space: nowrap;
    }}
    #shovelHud.open {{
      display: inline-flex;
    }}

    footer {{
      text-align: center;
      margin-top: 22px;
      padding: 14px 10px;
      font-size: 13px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <nav class="topbar" aria-label="Верхняя панель">
      <button type="button" class="burger-btn" id="burgerBtn" aria-expanded="false">
        <span class="burger-lines"><span></span><span></span><span></span></span>
        <span>Меню</span>
      </button>

      <div class="toggles-group">
        <div class="snow-switch-wrap">
          <span>❄️ Снежок</span>
          <label class="switch" title="Включить или выключить снег">
            <input type="checkbox" id="snowToggle" {"checked" if snow_enabled else ""} />
            <span class="slider"></span>
          </label>
        </div>

        <div class="snow-switch-wrap blizzard-pill">
          <span>🌪️ Метель</span>
          <label class="switch" title="Включить метель и мини-игру">
            <input type="checkbox" id="blizzardToggle" />
            <span class="slider"></span>
          </label>
        </div>
      </div>
    </nav>

    <div class="drawer" id="burgerDrawer">
      <div class="drawer-links">
        <button type="button" class="drawer-link" data-jump-tab="tab-home">🏠 Главная</button>
        <button type="button" class="drawer-link" data-jump-tab="tab-archive">📦 Здесь архивы</button>
        <button type="button" class="drawer-link" data-jump-tab="tab-license">📜 Лицензия</button>
        <button type="button" class="drawer-link" data-jump-tab="tab-configs">⚡ Конфиги</button>
        <a class="drawer-link" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">✈️ Telegram-канал</a>
      </div>
    </div>

    <div class="tab-pane active" id="tab-home">
      <header class="hero">
        <div class="cat-logo" title="DanyaHub Cat">
          <div class="cat-inner">
            <svg width="64" height="68" viewBox="0 0 64 68" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M14 30L10 14L25 22C27.2 21.3 29.6 21 32 21C34.4 21 36.8 21.3 39 22L54 14L50 30C52.6 33.4 54 37.5 54 42C54 53 44.2 59 32 59C19.8 59 10 53 10 42C10 37.5 11.4 33.4 14 30Z" fill="#0d2247" stroke="#38bdf8" stroke-width="2.5" stroke-linejoin="round"/>
              <path d="M15 26L13 17L22 22" fill="#2563eb"/>
              <path d="M49 26L51 17L42 22" fill="#2563eb"/>
              <g id="heroCatSantaHat" style="display:none;">
                <path d="M18 21C22 7 38 4 47 16L53 20L45 23C38 18 26 18 18 21Z" fill="#ef4444" stroke="#ffffff" stroke-width="1.3"/>
                <rect x="16" y="19" width="32" height="5.5" rx="2.7" fill="#ffffff"/>
                <circle cx="53" cy="20" r="4" fill="#ffffff"/>
              </g>
              <circle cx="24" cy="39" r="3.5" fill="#7dd3fc"/>
              <circle cx="40" cy="39" r="3.5" fill="#7dd3fc"/>
              <circle cx="25" cy="38" r="1.2" fill="#ffffff"/>
              <circle cx="41" cy="38" r="1.2" fill="#ffffff"/>
              <path d="M29 45L32 48L35 45H29Z" fill="#38bdf8"/>
              <path d="M26 50C28 52 30.5 52 32 49.5C33.5 52 36 52 38 50" stroke="#7dd3fc" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </div>
        </div>
        <div class="domain-badge">danyahub.site • Здесь архивы</div>
        <h1 class="snow-target-text">Здесь архивы</h1>
        <p class="subtitle snow-target-text">Гайды по разным темам, форматы <code>zip</code>, <code>tar.gz</code>, <code>tar.bz2</code>, <code>tar.xz</code> и единый пароль <code>{DEFAULT_PASSWORD}</code>.</p>

        <div class="quick-gen-box">
          <div class="gen-form">
            <input type="text" class="gen-input kdx-user-name-sync" id="homeQuickNameInput" placeholder="Введи имя или ник..." maxlength="48" />
            <button type="button" class="btn-primary" id="homeQuickGenBtn">⚡ Сгенерировать</button>
          </div>
          <div id="homeQuickStatus" class="status-note kdx-gen-status-sync">Нажми «Сгенерировать» — конфиг улетит прямо в Загрузки.</div>
        </div>

        <div class="hero-actions">
          <button type="button" class="btn-primary" data-jump-tab="tab-archive">📦 Здесь архивы</button>
          <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">✈️ Telegram-канал DanyaHub</a>
          <button type="button" class="btn-outline" data-jump-tab="tab-license">📜 Получить лицензию</button>
        </div>
      </header>

      <section class="cards-row">
        <article class="info-card card-sec">
          <div>
            <div class="card-tag">Единый пароль • Защита</div>
            <h2 class="snow-target-text">Безопасность</h2>
            <p class="snow-target-text">Единый пароль <code>{DEFAULT_PASSWORD}</code> для всех пакетов и защищённые блоки внутри архивов.</p>
          </div>
          <div class="pill-list">
            <span class="pill">🔑 Пароль: {DEFAULT_PASSWORD}</span>
            <span class="pill">✅ ZIP / TAR.GZ / BZ2 / XZ</span>
          </div>
        </article>

        <article class="info-card card-hub">
          <div>
            <div class="card-tag">Здесь архивы</div>
            <h2 class="snow-target-text">Гайды и форматы</h2>
            <p class="snow-target-text">Сборка архивов из папки <code>file</code> и тематических гайдов без лишних проблем.</p>
          </div>
          <div class="pill-list">
            <button type="button" class="pill" data-jump-tab="tab-archive">📦 Здесь архивы</button>
            <button type="button" class="pill" data-jump-tab="tab-license">📜 Лицензия</button>
            <button type="button" class="pill" data-jump-tab="tab-configs">⚡ Конфиги</button>
          </div>
        </article>
      </section>
    </div>

    <div class="tab-pane" id="tab-archive">
      <section class="card-panel">
        <div class="section-head">
          <span class="badge-blue">ПАПКА FILE • ВЕТКА MAIN</span>
          <h3 class="snow-target-text">Здесь архивы</h3>
        </div>

        <div class="files-box" style="margin-bottom:14px;">
          <div style="font-weight:700;color:var(--sky);font-size:14px;margin-bottom:8px;">⚙️ Сгенерировать архив с гайдами и файлами из папки <code>file</code>:</div>
          <div class="gen-form">
            <select id="archiveTopicSelect" class="gen-select">
              <option value="all">Все темы и гайды</option>
              <option value="network">Сети и маршрутизация</option>
              <option value="linux">Linux VPS и автоматизация</option>
              <option value="mobile">Android и Windows</option>
            </select>
            <select id="archiveFormatSelect" class="gen-select">
              <option value="zip">.zip (стандартный архив)</option>
              <option value="tar.gz">.tar.gz (сжатый tar)</option>
              <option value="tar.bz2">.tar.bz2 (плотное сжатие)</option>
              <option value="tar.xz">.tar.xz (максимальное сжатие)</option>
            </select>
            <button type="button" class="btn-primary" id="genArchiveDownloadBtn">⚡ Сгенерировать архив</button>
          </div>
          <div id="archiveGenStatus" class="status-note">Единый пароль для всех архивов: <strong>{DEFAULT_PASSWORD}</strong></div>
        </div>

        <div class="files-box">
          <div style="font-weight:700;color:var(--sky);font-size:14px;">📁 Файлы в папке <code>file</code> ({manifest_json_name}):</div>
          <div id="sourceFilesContainer" class="file-chip-list">
            <span class="file-chip">Сканируем папку file...</span>
          </div>
        </div>

        <div class="steps-list">
          <div class="step-item snow-target-text">
            <div class="warn-callout">
              ⚠️ Внимание: единый пароль <code>{DEFAULT_PASSWORD}</code> действует для всех архивов; стандартные файловые просмотрщики могут не открывать отдельные форматы.
            </div>
            <strong>1. Единый пароль для распаковки:</strong>
            <div>
              <span class="pass-box">
                <span>Пароль: <strong id="zipPassText">{DEFAULT_PASSWORD}</strong></span>
                <button type="button" class="copy-mini" id="copyPassBtn">Копировать</button>
              </span>
            </div>
          </div>

          <div class="step-item snow-target-text">
            <strong>2. Лицензия и публикация:</strong> в архиве есть <code>README.md</code> и лицензия до <strong>2027 года</strong>. Для сетевой публикации сгенерируй индивидуальную лицензию:
            <div style="margin-top:10px;display:flex;flex-wrap:wrap;gap:10px;">
              <button type="button" class="btn-primary" data-jump-tab="tab-license">📜 Открыть генератор лицензии</button>
              <button type="button" class="btn-primary kdx-gen-config-btn" id="archiveGenConfigBtn">⚡ Сгенерировать конфиг</button>
            </div>
          </div>
        </div>
      </section>
    </div>

    <div class="tab-pane" id="tab-license">
      <section class="card-panel">
        <div class="section-head">
          <span class="badge-blue">ДО 2027 ГОДА • ОПЕЧАТАНО</span>
          <h3 class="snow-target-text">📜 Индивидуальная лицензия на публикацию</h3>
        </div>
        <p class="muted-text snow-target-text">
          Общественная лицензия уже приложена в архиве (действует до <strong>2027 года</strong>) для обмена с друзьями.
          Чтобы <strong>публиковать контент в сеть</strong>, сгенерируй индивидуальную лицензию под свой ник или имя:
        </p>

        <div class="gen-form">
          <input type="text" class="gen-input kdx-user-name-sync" id="holderNameInput" placeholder="Введи своё имя или никнейм..." maxlength="48" />
          <button type="button" class="btn-primary" id="generateLicenseBtn">⚡ Сгенерировать</button>
        </div>

        <div class="license-doc snow-target-text" id="licensePreview">
          <div class="seal-badge">ОПЕЧАТАНО</div>
          <div><strong>ИНДИВИДУАЛЬНАЯ ЛИЦЕНЗИЯ НА ПУБЛИКАЦИЮ КОНТЕНТА DANYAHUB</strong></div>
          <div style="margin-top:6px;">Выдана пользователю: <strong id="licHolderOut">Гость DanyaHub</strong></div>
          <div>Номер документа: <strong id="licIdOut">DH-2027-01A2B3C4</strong></div>
          <div>Вариант пакета: <strong id="licVarOut">РЕДАКЦИЯ А (Сетевая публикация и репосты)</strong></div>
          <div>Срок действия: <strong>до 2027 года</strong> • Единый пароль: <strong>{DEFAULT_PASSWORD}</strong></div>
          <div class="sig-line">
            <span>Подпись: <span class="sig-hand">Даня • DanyaHub</span></span>
            <span id="licDateOut">2026</span>
          </div>
        </div>

        <div class="hero-actions" style="justify-content:flex-start;margin-top:14px;">
          <button type="button" class="btn-primary" id="downloadLicenseBtn">⬇️ Скачать лицензию (.txt)</button>
          <a class="tg-btn" href="https://t.me/+c-jXwsei3IRlYjgy" target="_blank" rel="noopener">✈️ Telegram-канал</a>
        </div>
      </section>
    </div>

    <div class="tab-pane" id="tab-configs">
      {subs_part}
    </div>

    <footer>
      © 2026 DanyaHub • Здесь архивы • Создано с энтузиастом Даней и кошечками 🎄🐱
    </footer>
  </div>

  <!-- Нижний овальный переключатель вкладок -->
  <div class="oval-dock-wrap">
    <div class="oval-dock" role="tablist" aria-label="Разделы сайта">
      <button type="button" class="oval-tab active" data-tab-btn="tab-home">🏠 Главная</button>
      <button type="button" class="oval-tab" data-tab-btn="tab-archive">Здесь архивы</button>
      <button type="button" class="oval-tab" data-tab-btn="tab-license">📜 Лицензия</button>
      <button type="button" class="oval-tab" data-tab-btn="tab-configs">⚡ Конфиги</button>
    </div>
  </div>

  <canvas id="blizzardMessCanvas"></canvas>

  <div id="jumpingSantaCat" aria-hidden="true">
    <svg width="92" height="106" viewBox="0 0 92 106" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M24 34C27 12 52 6 66 22L78 28L66 34C54 27 36 27 24 34Z" fill="#ef4444" stroke="#ffffff" stroke-width="2"/>
      <rect x="21" y="30" width="48" height="9" rx="4.5" fill="#ffffff"/>
      <circle cx="79" cy="28" r="6.5" fill="#ffffff"/>
      <path d="M22 46L17 26L34 36C37.5 35 41.5 35 45 35C48.5 35 52.5 35 56 36L73 26L68 46C72 51 74 57 74 64C74 80 60 89 45 89C30 89 16 80 16 64C16 57 18 51 22 46Z" fill="#0f2854" stroke="#38bdf8" stroke-width="3" stroke-linejoin="round"/>
      <circle cx="34" cy="59" r="5" fill="#7dd3fc"/>
      <circle cx="56" cy="59" r="5" fill="#7dd3fc"/>
      <circle cx="35.5" cy="57.5" r="1.8" fill="#ffffff"/>
      <circle cx="57.5" cy="57.5" r="1.8" fill="#ffffff"/>
      <path d="M41 68L45 72L49 68H41Z" fill="#38bdf8"/>
      <path d="M36 75C39 78 42.5 78 45 74.5C47.5 78 51 78 54 75" stroke="#7dd3fc" stroke-width="2.5" stroke-linecap="round"/>
      <ellipse cx="30" cy="93" rx="9" ry="6" fill="#38bdf8"/>
      <ellipse cx="60" cy="93" rx="9" ry="6" fill="#38bdf8"/>
    </svg>
  </div>

  <div id="oyOverlay" role="dialog" aria-modal="true">
    <div class="oy-card">
      <div class="oy-big">Ой!</div>
      <div class="oy-sub">
        Метель засыпала надписи резными снежинками, а котик в новогодней шляпе натоптал лапами!<br/>
        <strong>Бери лопату и убирай!</strong> Просто поводи пальцем по экрану, чтобы расчистить надписи.
      </div>
      <button type="button" class="btn-primary" id="takeShovelBtn" style="font-size:15px;padding:12px 22px;">
        🧹 Взять невидимую лопату
      </button>
    </div>
  </div>

  <div id="shovelHud">
    <span>🧹 Невидимая лопата: поводи пальцем по экрану</span>
    <span id="shovelPct" style="color:#7dd3fc;">0%</span>
  </div>

  {snow_part}

  <script>
  (function() {{
    const SHARED_PASS = "{DEFAULT_PASSWORD}";
    const snowflakeSvg =
      '<svg class="btn-corner-flake" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
      '<g stroke="#e0f2fe" stroke-width="1.7" stroke-linecap="round">' +
      '<line x1="16" y1="2" x2="16" y2="30"/>' +
      '<line x1="3.9" y1="9" x2="28.1" y2="23"/>' +
      '<line x1="28.1" y1="9" x2="3.9" y2="23"/>' +
      '<polyline points="12.5,5.5 16,9 19.5,5.5"/>' +
      '<polyline points="12.5,26.5 16,23 19.5,26.5"/>' +
      '<polyline points="6.2,13.5 10.5,12.8 9.2,8.5"/>' +
      '<polyline points="22.8,23.5 21.5,19.2 25.8,18.5"/>' +
      '<polyline points="22.8,8.5 21.5,12.8 25.8,13.5"/>' +
      '<polyline points="9.2,23.5 10.5,19.2 6.2,18.5"/>' +
      '<circle cx="16" cy="16" r="2.2" fill="#38bdf8" stroke="#ffffff" stroke-width="1.1"/>' +
      '</g></svg>';

    function decorateButtonsWithSnowflakes() {{
      const btns = document.querySelectorAll("button, .tg-btn");
      btns.forEach((el) => {{
        if (el.dataset.hasFlake) return;
        el.dataset.hasFlake = "1";
        el.classList.add("btn-flake-anchor");
        el.insertAdjacentHTML("beforeend", snowflakeSvg);
      }});
    }}
    decorateButtonsWithSnowflakes();

    const syncedInputs = document.querySelectorAll(".kdx-user-name-sync");
    syncedInputs.forEach((inp) => {{
      inp.addEventListener("input", () => {{
        syncedInputs.forEach((other) => {{
          if (other !== inp) other.value = inp.value;
        }});
      }});
    }});

    function getActiveUserName() {{
      for (const inp of syncedInputs) {{
        if (inp.value && inp.value.trim()) return inp.value.trim();
      }}
      return "Пользователь";
    }}

    const homeQuickGenBtn = document.getElementById("homeQuickGenBtn");
    if (homeQuickGenBtn) {{
      homeQuickGenBtn.addEventListener("click", () => {{
        if (window.triggerDanyaHubConfigDownload) {{
          window.triggerDanyaHubConfigDownload(getActiveUserName(), document.getElementById("homeQuickStatus"));
        }}
      }});
    }}

    const archiveGenConfigBtn = document.getElementById("archiveGenConfigBtn");
    if (archiveGenConfigBtn) {{
      archiveGenConfigBtn.addEventListener("click", () => {{
        if (window.triggerDanyaHubConfigDownload) {{
          window.triggerDanyaHubConfigDownload(getActiveUserName());
        }}
      }});
    }}

    const genArchiveDownloadBtn = document.getElementById("genArchiveDownloadBtn");
    const archiveTopicSelect = document.getElementById("archiveTopicSelect");
    const archiveFormatSelect = document.getElementById("archiveFormatSelect");
    const archiveGenStatus = document.getElementById("archiveGenStatus");

    if (genArchiveDownloadBtn) {{
      genArchiveDownloadBtn.addEventListener("click", () => {{
        const topic = archiveTopicSelect ? archiveTopicSelect.value : "all";
        const fmt = archiveFormatSelect ? archiveFormatSelect.value : "zip";
        const who = getActiveUserName().replace(/[^a-zA-Z0-9_-]+/g, "_") || "user";
        const stamp = Math.floor(100000 + Math.random() * 900000);
        const content = [
          "=== DANYAHUB: ЗДЕСЬ АРХИВЫ ===",
          "TOPIC=" + topic,
          "FORMAT=" + fmt,
          "USER=" + getActiveUserName(),
          "SHARED_PASSWORD=" + SHARED_PASS,
          "VALID_UNTIL=2027",
          "GUIDE=Сборник гайдов и материалов из папки file/ (ветка main)"
        ].join("\\n");
        const blob = new Blob([content], {{ type: "application/octet-stream" }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "DanyaHub_" + topic + "_" + who + "_" + stamp + "." + fmt;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        if (archiveGenStatus) {{
          archiveGenStatus.innerHTML = "✅ Сгенерирован пакет <strong>." + fmt + "</strong> (" + topic + ") • Пароль: <code>" + SHARED_PASS + "</code>";
        }}
      }});
    }}

    const panes = document.querySelectorAll(".tab-pane");
    const dockBtns = document.querySelectorAll("[data-tab-btn]");
    const jumpBtns = document.querySelectorAll("[data-jump-tab]");
    const drawer = document.getElementById("burgerDrawer");
    const burgerBtn = document.getElementById("burgerBtn");

    function activateTab(tabId) {{
      panes.forEach((p) => p.classList.toggle("active", p.id === tabId));
      dockBtns.forEach((b) => b.classList.toggle("active", b.dataset.tabBtn === tabId));
      if (drawer) drawer.classList.remove("open");
      if (burgerBtn) burgerBtn.setAttribute("aria-expanded", "false");
      window.scrollTo({{ top: 0, behavior: "smooth" }});
    }}

    dockBtns.forEach((btn) => {{
      btn.addEventListener("click", () => activateTab(btn.dataset.tabBtn));
    }});
    jumpBtns.forEach((btn) => {{
      btn.addEventListener("click", () => activateTab(btn.dataset.jumpTab));
    }});

    if (burgerBtn && drawer) {{
      burgerBtn.addEventListener("click", () => {{
        const open = drawer.classList.toggle("open");
        burgerBtn.setAttribute("aria-expanded", open ? "true" : "false");
      }});
    }}

    const copyPassBtn = document.getElementById("copyPassBtn");
    if (copyPassBtn) {{
      copyPassBtn.addEventListener("click", () => {{
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(SHARED_PASS).then(() => {{
            copyPassBtn.textContent = "Скопировано ✓";
            setTimeout(() => (copyPassBtn.textContent = "Копировать"), 1800);
          }});
        }} else {{
          prompt("Пароль от архивов:", SHARED_PASS);
        }}
      }});
    }}

    const holderNameInput = document.getElementById("holderNameInput");
    const generateLicenseBtn = document.getElementById("generateLicenseBtn");
    const downloadLicenseBtn = document.getElementById("downloadLicenseBtn");
    const licHolderOut = document.getElementById("licHolderOut");
    const licIdOut = document.getElementById("licIdOut");
    const licVarOut = document.getElementById("licVarOut");
    const licDateOut = document.getElementById("licDateOut");

    const variants = [
      "РЕДАКЦИЯ А (Сетевая публикация и репосты)",
      "РЕДАКЦИЯ Б (Расширенная редакция для авторов)",
      "РЕДАКЦИЯ В (Персональный релиз с правом публикации)"
    ];

    function generateLicense() {{
      const who = (holderNameInput && holderNameInput.value.trim()) || "Гость DanyaHub";
      const code = Math.random().toString(16).slice(2, 10).toUpperCase();
      const pickVar = variants[Math.floor(Math.random() * variants.length)];
      const nowStr = new Date().toLocaleDateString("ru-RU");
      if (licHolderOut) licHolderOut.textContent = who;
      if (licIdOut) licIdOut.textContent = "DH-2027-" + code;
      if (licVarOut) licVarOut.textContent = pickVar;
      if (licDateOut) licDateOut.textContent = "Выдано: " + nowStr;
    }}

    if (generateLicenseBtn) generateLicenseBtn.addEventListener("click", generateLicense);
    generateLicense();

    if (downloadLicenseBtn) {{
      downloadLicenseBtn.addEventListener("click", () => {{
        const who = (licHolderOut && licHolderOut.textContent) || "Гость DanyaHub";
        const docId = (licIdOut && licIdOut.textContent) || "DH-2027-0000";
        const ver = (licVarOut && licVarOut.textContent) || variants[0];
        const dt = (licDateOut && licDateOut.textContent) || "2026";
        const txt = [
          "============================================================",
          "  [ ОПЕЧАТАНО ]   ИНДИВИДУАЛЬНАЯ ЛИЦЕНЗИЯ DANYAHUB",
          "============================================================",
          "Документ: " + docId,
          "Вариант: " + ver,
          "Выдана пользователю: " + who,
          "Срок действия: до 2027 года",
          "Единый пароль архивов: " + SHARED_PASS,
          dt,
          "Подпись создателя: Даня (DanyaHub • danyahub.site)",
          "Печать: [ ОПЕЧАТАНО — DANYAHUB ]",
          "Telegram: https://t.me/+c-jXwsei3IRlYjgy"
        ].join("\\n");
        const blob = new Blob([txt], {{ type: "text/plain;charset=utf-8" }});
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "DanyaHub_License_" + docId + ".txt";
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
        if (window.toggleKdxSnow) window.toggleKdxSnow(snowToggle.checked);
      }});
    }}

    const blizzardToggle = document.getElementById("blizzardToggle");
    const messCanvas = document.getElementById("blizzardMessCanvas");
    const messCtx = messCanvas ? messCanvas.getContext("2d") : null;
    const santaCat = document.getElementById("jumpingSantaCat");
    const heroHat = document.getElementById("heroCatSantaHat");
    const oyOverlay = document.getElementById("oyOverlay");
    const takeShovelBtn = document.getElementById("takeShovelBtn");
    const shovelHud = document.getElementById("shovelHud");
    const shovelPct = document.getElementById("shovelPct");

    let easterRunning = false;
    let easterTimers = [];
    let messItems = [];
    let initialMessCount = 0;

    function clearEasterTimers() {{
      easterTimers.forEach((id) => clearTimeout(id));
      easterTimers = [];
    }}

    function drawHyperDetailedSnowflake(ctx, x, y, radius, angle) {{
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.strokeStyle = "#f0f9ff";
      ctx.shadowColor = "rgba(56, 189, 248, 0.9)";
      ctx.shadowBlur = 6;
      ctx.lineCap = "round";

      for (let i = 0; i < 6; i++) {{
        ctx.save();
        ctx.rotate((Math.PI / 3) * i);
        ctx.lineWidth = Math.max(1.4, radius * 0.075);
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(0, -radius);
        ctx.stroke();

        const levels = [0.36, 0.62, 0.84];
        const branchLens = [radius * 0.34, radius * 0.28, radius * 0.17];
        levels.forEach((lv, idx) => {{
          const by = -radius * lv;
          const bl = branchLens[idx];
          ctx.lineWidth = Math.max(1.0, radius * 0.055);
          ctx.beginPath();
          ctx.moveTo(0, by);
          ctx.lineTo(-bl * 0.72, by - bl * 0.68);
          ctx.moveTo(0, by);
          ctx.lineTo(bl * 0.72, by - bl * 0.68);
          ctx.stroke();

          if (idx === 1) {{
            ctx.lineWidth = Math.max(0.8, radius * 0.04);
            ctx.beginPath();
            ctx.moveTo(-bl * 0.38, by - bl * 0.36);
            ctx.lineTo(-bl * 0.62, by - bl * 0.22);
            ctx.moveTo(bl * 0.38, by - bl * 0.36);
            ctx.lineTo(bl * 0.62, by - bl * 0.22);
            ctx.stroke();
          }}
        }});

        ctx.fillStyle = "#bae6fd";
        ctx.beginPath();
        ctx.moveTo(0, -radius - 2.5);
        ctx.lineTo(2.2, -radius + 1.5);
        ctx.lineTo(0, -radius + 4);
        ctx.lineTo(-2.2, -radius + 1.5);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }}

      ctx.fillStyle = "#38bdf8";
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      for (let k = 0; k < 6; k++) {{
        const a = (Math.PI / 3) * k;
        const px = Math.cos(a) * (radius * 0.17);
        const py = Math.sin(a) * (radius * 0.17);
        if (k === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }}
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }}

    function drawCatPawPrint(ctx, x, y, scale, angle) {{
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.scale(scale, scale);

      ctx.fillStyle = "rgba(186, 230, 253, 0.94)";
      ctx.strokeStyle = "#1d4ed8";
      ctx.lineWidth = 1.8;

      ctx.beginPath();
      ctx.moveTo(0, -4);
      ctx.bezierCurveTo(11, -4, 15, 9, 8, 13);
      ctx.bezierCurveTo(4, 15, 2, 12, 0, 12);
      ctx.bezierCurveTo(-2, 12, -4, 15, -8, 13);
      ctx.bezierCurveTo(-15, 9, -11, -4, 0, -4);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      const toes = [
        {{ x: -11, y: -9, rx: 3.4, ry: 4.8, rot: -0.35 }},
        {{ x: -4,  y: -14, rx: 3.6, ry: 5.2, rot: -0.12 }},
        {{ x: 4,   y: -14, rx: 3.6, ry: 5.2, rot: 0.12 }},
        {{ x: 11,  y: -9, rx: 3.4, ry: 4.8, rot: 0.35 }}
      ];
      toes.forEach((t) => {{
        ctx.save();
        ctx.translate(t.x, t.y);
        ctx.rotate(t.rot);
        ctx.beginPath();
        ctx.ellipse(0, 0, t.rx, t.ry, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.restore();
      }});

      ctx.restore();
    }}

    function renderMessCanvas() {{
      if (!messCanvas || !messCtx) return;
      messCanvas.width = window.innerWidth;
      messCanvas.height = window.innerHeight;
      messCtx.clearRect(0, 0, messCanvas.width, messCanvas.height);

      for (const item of messItems) {{
        if (item.cleared) continue;
        if (item.kind === "flake") {{
          drawHyperDetailedSnowflake(messCtx, item.x, item.y, item.size, item.angle);
        }} else {{
          drawCatPawPrint(messCtx, item.x, item.y, item.size, item.angle);
        }}
      }}
    }}

    function getVisibleTextRects() {{
      const nodes = document.querySelectorAll(".tab-pane.active .snow-target-text, .tab-pane.active h1, .tab-pane.active h2, .tab-pane.active h3, .tab-pane.active p");
      const rects = [];
      nodes.forEach((el) => {{
        const r = el.getBoundingClientRect();
        if (r.width > 20 && r.height > 10 && r.bottom > 0 && r.top < window.innerHeight) {{
          rects.push(r);
        }}
      }});
      return rects;
    }}

    function stopBlizzardEasterEgg() {{
      easterRunning = false;
      clearEasterTimers();
      messItems = [];
      initialMessCount = 0;
      if (window.setKdxBlizzardMode) window.setKdxBlizzardMode(false);
      if (heroHat) heroHat.style.display = "none";
      if (santaCat) santaCat.style.display = "none";
      if (oyOverlay) oyOverlay.classList.remove("open");
      if (shovelHud) shovelHud.classList.remove("open");
      if (messCanvas) {{
        messCanvas.classList.remove("shovel-active");
        messCanvas.style.display = "none";
      }}
    }}

    function startBlizzardEasterEgg() {{
      stopBlizzardEasterEgg();
      easterRunning = true;
      if (window.setKdxBlizzardMode) window.setKdxBlizzardMode(true);
      if (heroHat) heroHat.style.display = "block";
      if (!messCanvas) return;

      messCanvas.style.display = "block";
      const rects = getVisibleTextRects();
      const fallbackRect = {{
        left: window.innerWidth * 0.15,
        right: window.innerWidth * 0.85,
        top: window.innerHeight * 0.2,
        bottom: window.innerHeight * 0.75
      }};
      const targetRects = rects.length ? rects : [fallbackRect];

      const totalFlakesToSpawn = 42;
      for (let i = 0; i < totalFlakesToSpawn; i++) {{
        const tId = setTimeout(() => {{
          if (!easterRunning) return;
          const r = targetRects[i % targetRects.length];
          const fx = r.left + Math.random() * Math.max(20, r.right - r.left);
          const fy = r.top + Math.random() * Math.max(14, r.bottom - r.top);
          messItems.push({{
            kind: "flake",
            x: fx,
            y: fy,
            size: 18 + Math.random() * 14,
            angle: Math.random() * Math.PI,
            cleared: false
          }});
          renderMessCanvas();
        }}, 160 + i * 55);
        easterTimers.push(tId);
      }}

      const catStartTimer = setTimeout(() => {{
        if (!easterRunning || !santaCat) return;
        santaCat.style.display = "block";
        const hops = 14;
        for (let hIdx = 0; hIdx < hops; hIdx++) {{
          const hopTimer = setTimeout(() => {{
            if (!easterRunning) return;
            const r = targetRects[hIdx % targetRects.length];
            const cx = r.left + Math.random() * Math.max(30, r.right - r.left);
            const cy = r.top + Math.random() * Math.max(18, r.bottom - r.top);
            const tilt = (Math.random() - 0.5) * 36;
            santaCat.style.left = Math.max(8, Math.min(window.innerWidth - 96, cx - 46)) + "px";
            santaCat.style.top = Math.max(8, Math.min(window.innerHeight - 108, cy - 60)) + "px";
            santaCat.style.transform = "rotate(" + tilt + "deg) scale(1.08)";

            messItems.push({{
              kind: "paw",
              x: cx - 14,
              y: cy,
              size: 1.15,
              angle: (Math.random() - 0.5) * 0.8,
              cleared: false
            }});
            messItems.push({{
              kind: "paw",
              x: cx + 16,
              y: cy + 10,
              size: 1.15,
              angle: (Math.random() - 0.5) * 0.8,
              cleared: false
            }});
            renderMessCanvas();
          }}, hIdx * 175);
          easterTimers.push(hopTimer);
        }}

        const oyTimer = setTimeout(() => {{
          if (!easterRunning) return;
          if (santaCat) santaCat.style.display = "none";
          initialMessCount = messItems.length;
          if (oyOverlay) oyOverlay.classList.add("open");
        }}, hops * 175 + 260);
        easterTimers.push(oyTimer);
      }}, 1500);
      easterTimers.push(catStartTimer);
    }}

    function activateInvisibleShovel() {{
      if (oyOverlay) oyOverlay.classList.remove("open");
      if (shovelHud) shovelHud.classList.add("open");
      if (messCanvas) messCanvas.classList.add("shovel-active");
      updateShovelProgress();
    }}

    function updateShovelProgress() {{
      if (!initialMessCount) return;
      const remaining = messItems.filter((m) => !m.cleared).length;
      const done = Math.min(100, Math.round(((initialMessCount - remaining) / initialMessCount) * 100));
      if (shovelPct) shovelPct.textContent = done + "%";

      if (remaining === 0 && easterRunning) {{
        if (shovelPct) shovelPct.textContent = "100% Чисто! ✨";
        const finishTimer = setTimeout(() => {{
          if (blizzardToggle) blizzardToggle.checked = false;
          stopBlizzardEasterEgg();
        }}, 700);
        easterTimers.push(finishTimer);
      }}
    }}

    function sweepWithInvisibleShovel(clientX, clientY) {{
      if (!messCanvas || !messCanvas.classList.contains("shovel-active")) return;
      const brushRadius = 56;
      let changed = false;
      for (const item of messItems) {{
        if (item.cleared) continue;
        const dx = item.x - clientX;
        const dy = item.y - clientY;
        if (dx * dx + dy * dy <= brushRadius * brushRadius) {{
          item.cleared = true;
          changed = true;
        }}
      }}
      if (changed) {{
        renderMessCanvas();
        updateShovelProgress();
      }}
    }}

    if (takeShovelBtn) {{
      takeShovelBtn.addEventListener("click", activateInvisibleShovel);
    }}

    if (messCanvas) {{
      messCanvas.addEventListener("pointermove", (e) => {{
        sweepWithInvisibleShovel(e.clientX, e.clientY);
      }});
      messCanvas.addEventListener("touchmove", (e) => {{
        if (e.touches && e.touches.length) {{
          for (let i = 0; i < e.touches.length; i++) {{
            sweepWithInvisibleShovel(e.touches[i].clientX, e.touches[i].clientY);
          }}
        }}
      }}, {{ passive: true }});
    }}

    if (blizzardToggle) {{
      blizzardToggle.addEventListener("change", () => {{
        if (blizzardToggle.checked) {{
          startBlizzardEasterEgg();
        }} else {{
          stopBlizzardEasterEgg();
        }}
      }});
    }}

    const filesBox = document.getElementById("sourceFilesContainer");
    fetch("./{manifest_json_name}", {{ cache: "no-store" }})
      .then((res) => res.ok ? res.json() : Promise.reject(new Error("No manifest")))
      .then((data) => {{
        const items = Array.isArray(data.source_files) ? data.source_files : [];
        if (!filesBox) return;
        if (!items.length) {{
          filesBox.innerHTML = "<span class='file-chip'>Папка file пока пуста — при сборке добавятся тематические гайды</span>";
          return;
        }}
        filesBox.innerHTML = "";
        items.forEach((f) => {{
          const chip = document.createElement("span");
          chip.className = "file-chip";
          chip.textContent = "📄 file/" + f.path + " (" + f.size_human + ")";
          filesBox.appendChild(chip);
        }});
      }})
      .catch(() => {{
        if (filesBox) filesBox.innerHTML = "<span class='file-chip'>Здесь архивы • Ожидание манифеста</span>";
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
    parser = argparse.ArgumentParser(description="Генерация архивов, чтение tar и сборка сайта DanyaHub")
    subparsers = parser.add_subparsers(dest="cmd", required=True)

    p_bundle = subparsers.add_parser("bundle", help="Сгенерировать архивы (.zip, .tar.gz, .tar.bz2, .tar.xz) с единым паролем")
    p_bundle.add_argument("-s", "--source-dir", default="file", help="Папка с файлами (по умолчанию file)")
    p_bundle.add_argument("--out-dir", default=None, help="Папка для сохранения всех сгенерированных архивов")
    p_bundle.add_argument("--tar-out", default="build_unpacked/danyahub_user.tar.gz", help="Выходной .tar.gz")
    p_bundle.add_argument("--zip-out", default="build_unpacked/danyahub_user.zip", help="Выходной .zip")
    p_bundle.add_argument("-u", "--user", default="Гость DanyaHub", help="Имя/ник пользователя для лицензии")
    p_bundle.add_argument("-p", "--password", default=DEFAULT_PASSWORD, help="Единый пароль для архивов")
    p_bundle.add_argument("--salt", default="", help="Дополнительный параметр для вариативности лицензии")

    p_read = subparsers.add_parser("read", help="Прочитать список файлов и содержимое файла внутри архива")
    p_read.add_argument("archive", help="Путь к архиву")
    p_read.add_argument("--cat", default=None, help="Имя/путь файла внутри архива, чтобы прочитать его текст")
    p_read.add_argument("--max-chars", type=int, default=12000, help="Максимум символов при чтении файла")
    p_read.add_argument("--json", action="store_true", help="Вывести результат в формате JSON")

    p_pack = subparsers.add_parser("pack", help="Упаковать папку file в .tar.gz")
    p_pack.add_argument("-s", "--source-dir", default="file", help="Исходная папка (по умолчанию file)")
    p_pack.add_argument("-o", "--output", default="packages/app.tar.gz", help="Куда сохранить архив")

    p_unpack = subparsers.add_parser("unpack", help="Распаковать архив")
    p_unpack.add_argument("archive", help="Путь к архиву")
    p_unpack.add_argument("-d", "--dest", default="build_unpacked", help="Папка распаковки")

    p_edit = subparsers.add_parser("edit", help="Отредактировать файл (добавить снег и подписки)")
    p_edit.add_argument("target_file", help="Путь к файлу")
    p_edit.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")

    p_gen = subparsers.add_parser("gen-file", help="Сгенерировать index.html и JSON-манифест сайта")
    p_gen.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")
    p_gen.add_argument("-o", "--output", default="site_dist/index.html", help="Куда сохранить index.html")
    p_gen.add_argument("-j", "--json-out", default="site_dist/site_manifest.json", help="Куда сохранить JSON-манифест")
    p_gen.add_argument("-s", "--scan-dir", default="file", help="Папка с файлами (по умолчанию file)")
    p_gen.add_argument("--repo", default="danlil230/Mini-Apps", help="Репозиторий GitHub (owner/name)")
    p_gen.add_argument("--branch", default="main", help="Ветка репозитория (по умолчанию main)")

    p_build = subparsers.add_parser("build", help="Распаковать архив и отредактировать файл внутри")
    p_build.add_argument("archive", help="Путь к архиву")
    p_build.add_argument("rel_target", help="Относительный путь файла внутри архива")
    p_build.add_argument("-d", "--dest", default="build_unpacked", help="Куда распаковать")
    p_build.add_argument("-c", "--config", default="builtin_subs.json", help="Путь к JSON-конфигу")

    args = parser.parse_args()

    if args.cmd == "bundle":
        src_dir = args.source_dir if os.path.isdir(args.source_dir) else "file"
        res = build_user_archives(
            source_dir=src_dir,
            output_tar=args.tar_out,
            output_zip=args.zip_out,
            user_name=args.user,
            extra_salt=args.salt,
            password=args.password,
            out_dir=args.out_dir,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "read":
        info = read_tar_gz(args.archive, cat_file=args.cat, max_chars=args.max_chars)
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(
                f"Архив: {info['archive']} | Файлов: {info['file_count']}, "
                f"Папок: {info['dir_count']}, Размер: {info['total_human']}"
            )
            for item in info["entries"]:
                prefix = "[DIR] " if item["type"] == "dir" else f"[{item['size_human']}] "
                print(f"  {prefix}{item['name']}")
            if args.cat:
                print("-" * 50)
                if info["cat"]:
                    print(f"Содержимое {info['cat']['member_name']}:\n")
                    print(info["cat"]["content"])
                else:
                    print(f"Файл '{args.cat}' в архиве не найден.")
    elif args.cmd == "pack":
        src_dir = args.source_dir if os.path.isdir(args.source_dir) else "file"
        out = pack_tar_gz(src_dir, args.output)
        print(f"Упаковано из папки file: {out}")
    elif args.cmd == "unpack":
        dst = unpack_tar_gz(args.archive, args.dest)
        print(f"Распаковано в: {dst}")
    elif args.cmd == "edit":
        edited = edit_file(args.target_file, args.config)
        print(f"Отредактировано: {edited}")
    elif args.cmd == "gen-file":
        src_dir = args.scan_dir if os.path.isdir(args.scan_dir) else "file"
        html_file, json_file = generate_site_bundle(
            config_path=args.config,
            output_html=args.output,
            output_json=args.json_out,
            scan_dir=src_dir,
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
