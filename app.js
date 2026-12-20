(() => {
  "use strict";
  const OWNER = "danlil230";
  const REPO = "Mini-Apps";
  const BRANCH = "main";
  const ARCHIVE_EXT = /\.(zip|7z|rar|tar|gz|tgz|bz2|xz|apk|xapk|aab)$/i;

  const $ = (id) => document.getElementById(id);
  $("year").textContent = new Date().getFullYear();

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "Размер не указан";
    const units = ["Б", "КБ", "МБ", "ГБ"];
    let n = bytes, i = 0;
    while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
    return `${n.toFixed(i ? 1 : 0)} ${units[i]}`;
  }
  function safeName(path) { return path.split("/").pop() || path; }

  async function scanRepository() {
    const endpoint = `https://api.github.com/repos/${OWNER}/${REPO}/git/trees/${BRANCH}?recursive=1`;
    $("scanState").textContent = "СКАНИРОВАНИЕ";
    $("loaderCaption").textContent = "Проверяем содержимое репозитория GitHub…";
    try {
      const response = await fetch(endpoint, {
        headers: { "Accept": "application/vnd.github+json" },
        cache: "no-store"
      });
      if (!response.ok) {
        if (response.status === 403 || response.status === 429) {
          throw new Error("GitHub временно ограничил частоту запросов. Попробуйте обновить страницу немного позже.");
        }
        if (response.status === 404) throw new Error("Репозиторий или ветка main не найдены либо недоступны.");
        throw new Error(`GitHub вернул ошибку ${response.status}.`);
      }
      const data = await response.json();
      const files = (data.tree || [])
        .filter(item => item.type === "blob" && ARCHIVE_EXT.test(item.path))
        .map(item => ({
          path: item.path,
          name: safeName(item.path),
          size: item.size || 0,
          url: `https://raw.githubusercontent.com/${OWNER}/${REPO}/${BRANCH}/${item.path.split("/").map(encodeURIComponent).join("/")}`
        }))
        .sort((a,b) => a.name.localeCompare(b.name, "ru"));

      $("loaderWrap").hidden = true;
      $("scanResult").hidden = false;
      $("scanState").textContent = "СКАНИРОВАНИЕ ЗАВЕРШЕНО";
      $("resultTitle").textContent = files.length ? "Архив найден" : "Архивы пока не найдены";
      $("resultText").textContent = files.length
        ? `Найдено файлов: ${files.length}. Нажмите кнопку, чтобы скачать.`
        : "Добавьте ZIP, TAR.GZ, APK или другой поддерживаемый файл в репозиторий.";
      $("resultIcon").textContent = files.length ? "✓" : "…";
      $("resultIcon").classList.toggle("no-files", !files.length);
      $("fileCount").textContent = `${files.length} ${files.length === 1 ? "файл" : "файлов"}`;
      renderFiles(files);
    } catch (error) {
      $("loaderWrap").hidden = true;
      $("scanError").hidden = false;
      $("scanError").textContent = error.message || "Не удалось проверить GitHub.";
      $("scanState").textContent = "ОШИБКА СКАНИРОВАНИЯ";
      $("fileCount").textContent = "—";
      $("fileList").innerHTML = '<div class="empty-state">Список файлов пока недоступен.</div>';
    }
  }

  function renderFiles(files) {
    const root = $("fileList");
    if (!files.length) {
      root.innerHTML = '<div class="empty-state">Пока нет архивов. Как только файл появится в репозитории, он отобразится здесь автоматически.</div>';
      return;
    }
    root.innerHTML = "";
    for (const file of files) {
      const card = document.createElement("article");
      card.className = "file-card reveal is-visible";
      const icon = document.createElement("div");
      icon.className = "file-icon";
      icon.innerHTML = '<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M4 7.5h16v12H4zM4 7.5l2-3h12l2 3M9 11h6M9 14h6"/></svg>';
      const meta = document.createElement("div");
      meta.className = "file-meta";
      const name = document.createElement("div");
      name.className = "file-name";
      name.textContent = file.name;
      const sub = document.createElement("div");
      sub.className = "file-sub";
      sub.textContent = `${formatBytes(file.size)} · ${file.path}`;
      meta.append(name, sub);
      const link = document.createElement("a");
      link.className = "download-btn";
      link.href = file.url;
      link.download = file.name;
      link.rel = "noopener";
      link.innerHTML = '<span>↓</span> СКАЧАТЬ';
      card.append(icon, meta, link);
      root.append(card);
    }
  }

  // Повторное появление при прокрутке в обе стороны.
  let lastY = window.scrollY;
  let scrollDirection = "down";
  window.addEventListener("scroll", () => {
    const y = window.scrollY;
    if (Math.abs(y - lastY) > 2) scrollDirection = y > lastY ? "down" : "up";
    lastY = y;
  }, { passive: true });

  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        entry.target.classList.remove("is-hidden-up");
        entry.target.classList.add("is-visible");
      } else if (entry.boundingClientRect.top < 0 && scrollDirection === "up") {
        entry.target.classList.remove("is-visible");
        entry.target.classList.add("is-hidden-up");
      } else if (entry.boundingClientRect.top > window.innerHeight && scrollDirection === "down") {
        entry.target.classList.remove("is-visible");
        entry.target.classList.remove("is-hidden-up");
      }
    }
  }, { threshold: 0.08 });
  document.querySelectorAll(".reveal").forEach(el => observer.observe(el));

  scanRepository();
})();
