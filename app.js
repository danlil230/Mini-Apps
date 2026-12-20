const CONFIG = {
  manifestUrl: "./archives.json",
  repository: "danlil230/Mini-Apps",
  branch: "main",
  allowedExtensions: [".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".apk", ".xapk", ".aab"],
  cacheKey: "neon-dejour-archive-index-v2",
  cacheTtlMs: 10 * 60 * 1000
};

const translations = {
  ru: {
    eyebrow:"ОТКРЫТАЯ БИБЛИОТЕКА ПРОЕКТОВ", subtitle:"Исходники, сборки и полезные файлы — собраны в одном месте.",
    meta:"ОТКРЫТЫЙ ДОСТУП · ПРЯМОЕ СКАЧИВАНИЕ", panelTitle:"Библиотека файлов", statusLoading:"ЗАГРУЗКА СПИСКА",
    loadingTitle:"Получаем список архивов", loadingDesc:"Загружаем актуальный индекс файлов.",
    refresh:"ОБНОВИТЬ СПИСОК", shelfKicker:"КОЛЛЕКЦИЯ", shelfTitle:"Архивная полка",
    downloadNote:"Файлы скачиваются напрямую из GitHub. Скорость передачи зависит от GitHub и вашего подключения.",
    footer:"Независимый архив исходных файлов.", found:"СПИСОК ОБНОВЛЁН", foundTitle:"Архивы доступны",
    foundDesc:n=>`В индексе файлов: ${n}. Можно скачивать.`, empty:"АРХИВ ПУСТ", emptyTitle:"Пока нет архивов",
    emptyDesc:"В репозитории пока нет файлов в списке. Добавьте архивы в archives.json — они появятся здесь.",
    error:"ОШИБКА ЗАГРУЗКИ", errorTitle:"Не удалось загрузить список",
    errorDesc:"Проверьте подключение и доступность archives.json. Попробуйте обновить список.",
    retry:"ПОВТОРИТЬ", download:"СКАЧАТЬ", file:"ФАЙЛ", files:n=>`${String(n).padStart(2,"0")} FILES`,
    updated:"ИНДЕКС ОБНОВЛЁН"
  },
  en: {
    eyebrow:"OPEN PROJECT LIBRARY", subtitle:"Source code, builds and useful files — collected in one place.",
    meta:"OPEN ACCESS · DIRECT DOWNLOAD", panelTitle:"File library", statusLoading:"LOADING INDEX",
    loadingTitle:"Loading archive list", loadingDesc:"Fetching the latest file index.",
    refresh:"REFRESH LIST", shelfKicker:"COLLECTION", shelfTitle:"Archive shelf",
    downloadNote:"Files are downloaded directly from GitHub. Transfer speed depends on GitHub and your connection.",
    footer:"Independent source archive.", found:"INDEX UPDATED", foundTitle:"Archives available",
    foundDesc:n=>`${n} file(s) in the index. Ready to download.`, empty:"ARCHIVE EMPTY", emptyTitle:"No archives yet",
    emptyDesc:"There are no files in the index yet. Add archive entries to archives.json and they will appear here.",
    error:"LOAD ERROR", errorTitle:"Could not load the list",
    errorDesc:"Check your connection and whether archives.json is available. Try refreshing the list.",
    retry:"RETRY", download:"DOWNLOAD", file:"FILE", files:n=>`${String(n).padStart(2,"0")} FILES`,
    updated:"INDEX UPDATED"
  },
  pl: {
    eyebrow:"OTWARTA BIBLIOTEKA PROJEKTÓW", subtitle:"Źródła, kompilacje i przydatne pliki — wszystko w jednym miejscu.",
    meta:"OTWARTY DOSTĘP · BEZPOŚREDNIE POBIERANIE", panelTitle:"Biblioteka plików", statusLoading:"WCZYTYWANIE LISTY",
    loadingTitle:"Wczytywanie listy archiwów", loadingDesc:"Pobieramy aktualny indeks plików.",
    refresh:"ODŚWIEŻ LISTĘ", shelfKicker:"KOLEKCJA", shelfTitle:"Półka archiwów",
    downloadNote:"Pliki są pobierane bezpośrednio z GitHub. Szybkość zależy od GitHub i Twojego połączenia.",
    footer:"Niezależne archiwum plików źródłowych.", found:"INDEKS AKTUALNY", foundTitle:"Archiwa dostępne",
    foundDesc:n=>`Liczba plików w indeksie: ${n}. Można pobierać.`, empty:"PUSTE ARCHIWUM", emptyTitle:"Brak archiwów",
    emptyDesc:"Na razie nie ma plików w indeksie. Dodaj wpisy archiwów do archives.json, a pojawią się tutaj.",
    error:"BŁĄD WCZYTYWANIA", errorTitle:"Nie udało się wczytać listy",
    errorDesc:"Sprawdź połączenie i dostępność pliku archives.json. Spróbuj ponownie.",
    retry:"PONÓW", download:"POBIERZ", file:"PLIK", files:n=>`${String(n).padStart(2,"0")} PLIKÓW`,
    updated:"INDEKS ZAKTUALIZOWANY"
  }
};

const $ = id => document.getElementById(id);
let language = localStorage.getItem("nd-language") || "ru";

function t(key, ...args) {
  const value = (translations[language] || translations.ru)[key];
  return typeof value === "function" ? value(...args) : (value ?? key);
}
function setLanguage(lang) {
  language = translations[lang] ? lang : "ru";
  localStorage.setItem("nd-language", language);
  document.documentElement.lang = language;
  $("language").value = language;
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.dataset.i18n;
    if (t(key)) el.textContent = t(key);
  });
  const state = $("scanContent").dataset.state;
  if (state === "empty") showState("empty");
  else if (state === "error") showState("error");
  else if (state === "success") showState("success", Number($("fileCount").dataset.count || 0));
  else showState("loading");
  renderFiles(window.archiveFiles || []);
}
function showState(state, count = 0) {
  const box = $("scanContent");
  box.className = `scan-content ${state}`;
  box.dataset.state = state;
  $("spinner").hidden = state !== "loading";
  const status = $("statusText");
  const dot = $("statusDot");
  if (state === "loading") {
    $("scanTitle").textContent=t("loadingTitle"); $("scanDescription").textContent=t("loadingDesc");
    status.textContent=t("statusLoading"); dot.style.background="#e5b96b";
  } else if (state === "success") {
    $("scanTitle").textContent=t("foundTitle"); $("scanDescription").textContent=t("foundDesc",count);
    status.textContent=t("found"); dot.style.background="#62d6ae";
  } else if (state === "empty") {
    $("scanTitle").textContent=t("emptyTitle"); $("scanDescription").textContent=t("emptyDesc");
    status.textContent=t("empty"); dot.style.background="#8c96a8";
  } else {
    $("scanTitle").textContent=t("errorTitle"); $("scanDescription").textContent=t("errorDesc");
    status.textContent=t("error"); dot.style.background="#ff7187";
  }
}
function formatSize(bytes) {
  if (!Number.isFinite(Number(bytes)) || Number(bytes) <= 0) return "SIZE N/A";
  const units=["B","KB","MB","GB"]; let n=Number(bytes), i=0;
  while(n>=1024 && i<units.length-1){n/=1024;i++;}
  return `${n.toFixed(i===0?0:1)} ${units[i]}`;
}
function safeDownloadUrl(item) {
  if (item.url && /^https:\/\/(raw\.githubusercontent\.com|github\.com)\//i.test(item.url)) return item.url;
  if (!item.path || item.path.startsWith("/") || item.path.split("/").includes("..")) return null;
  return `https://raw.githubusercontent.com/${CONFIG.repository}/${CONFIG.branch}/${item.path.split("/").map(encodeURIComponent).join("/")}`;
}
function renderFiles(items) {
  const grid=$("fileGrid"); grid.replaceChildren();
  $("fileCount").textContent=t("files",items.length);
  $("fileCount").dataset.count=String(items.length);
  if (!items.length) {
    const empty=document.createElement("div"); empty.className="empty-card"; empty.textContent=t("emptyDesc"); grid.append(empty); return;
  }
  for(const item of items) {
    const url=safeDownloadUrl(item);
    if(!url) continue;
    const card=document.createElement("article"); card.className="file-card";
    const ext=(item.name||item.path||"FILE").split(".").pop().toUpperCase().slice(0,5);
    const icon=document.createElement("div"); icon.className="file-icon"; icon.textContent=ext;
    const info=document.createElement("div"); info.className="file-info";
    const name=document.createElement("div"); name.className="file-name"; name.textContent=item.name || item.path.split("/").pop();
    const meta=document.createElement("div"); meta.className="file-meta"; meta.textContent=`${item.category || t("file")} · ${formatSize(item.size)}`;
    info.append(name,meta);
    const link=document.createElement("a"); link.className="download-link"; link.href=url; link.textContent=t("download"); link.target="_blank"; link.rel="noopener";
    card.append(icon,info,link); grid.append(card);
  }
}
async function loadIndex(force=false) {
  const button=$("refreshButton"); button.disabled=true; showState("loading");
  try {
    if(!force) {
      const cached=localStorage.getItem(CONFIG.cacheKey);
      if(cached) {
        const parsed=JSON.parse(cached);
        if(Date.now()-parsed.time < CONFIG.cacheTtlMs && Array.isArray(parsed.items)) {
          applyItems(parsed.items); return;
        }
      }
    }
    const response=await fetch(`${CONFIG.manifestUrl}?v=${Date.now()}`, {cache:"no-store"});
    if(!response.ok) throw new Error(`HTTP ${response.status}`);
    const manifest=await response.json();
    if(!manifest || !Array.isArray(manifest.archives)) throw new Error("Invalid archives.json format");
    const items=manifest.archives.filter(item => {
      if(!item || typeof item.path!=="string") return false;
      const lower=item.path.toLowerCase();
      return CONFIG.allowedExtensions.some(ext=>lower.endsWith(ext));
    });
    localStorage.setItem(CONFIG.cacheKey,JSON.stringify({time:Date.now(),items}));
    applyItems(items);
    $("lastUpdated").textContent=`${t("updated")} · ${new Date().toLocaleTimeString()}`;
  } catch(error) {
    console.error("Archive index error:",error);
    const cached=localStorage.getItem(CONFIG.cacheKey);
    if(cached) {
      try { const parsed=JSON.parse(cached); if(Array.isArray(parsed.items)){applyItems(parsed.items); $("scanDescription").textContent += " · Cached copy"; return;} } catch {}
    }
    window.archiveFiles=[];
    renderFiles([]);
    showState("error");
  } finally { button.disabled=false; }
}
function applyItems(items) {
  window.archiveFiles=items; renderFiles(items);
  showState(items.length ? "success" : "empty",items.length);
}
function setupReveal() {
  const nodes=document.querySelectorAll(".reveal");
  if(!("IntersectionObserver" in window)){nodes.forEach(n=>n.classList.add("visible"));return;}
  const observer=new IntersectionObserver(entries=>{
    entries.forEach(entry=>{if(entry.isIntersecting) entry.target.classList.add("visible"); else entry.target.classList.remove("visible");});
  },{threshold:.12});
  nodes.forEach(n=>observer.observe(n));
}
$("language").addEventListener("change",e=>setLanguage(e.target.value));
$("refreshButton").addEventListener("click",()=>loadIndex(true));
setLanguage(language); setupReveal(); loadIndex(false);
