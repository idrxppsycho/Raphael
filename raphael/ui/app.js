(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const meta = (name) => (document.querySelector(`meta[name="${name}"]`) || {}).content || "";
  const TOKEN = meta("raphael-token");
  const VERSION = meta("raphael-version") || "2.1.1";
  const PLATFORM = meta("raphael-platform") || "Computer";
  const IS_NATIVE = /[?&]native=1(?:&|$)/.test(location.search);
  const WINDOW_ID = (() => { const m = location.search.match(/[?&]wid=([a-z0-9]+)/i); return m ? m[1] : ""; })();
  const MODEL_LABEL = "raphLLM 2.0";
  const IS_MAC = /mac|iphone|ipad|darwin/i.test(PLATFORM + " " + navigator.platform);
  const VIEWS = ["chat", "today", "focus", "habits", "journal", "schedule", "notes", "memory"];
  const FOCUS_R = 112;
  const FOCUS_C = 2 * Math.PI * FOCUS_R;

  const THEMES = [
    { id: "arc", name: "Arc", sub: "Obsidian · gold", bg: "linear-gradient(135deg,#03070d,#0e2d2b 55%,#1a1408)", orb1: "#f0c860", orb2: "#fff0b8", orb3: "#d98a1f", glow: "rgba(240,200,96,.55)", line: "rgba(240,200,96,.42)", color: "#03070d" },
    { id: "midnight", name: "Midnight", sub: "Navy · candlelight", bg: "linear-gradient(135deg,#040a16,#0b1c36 55%,#1a1408)", orb1: "#f7d27a", orb2: "#fff2c4", orb3: "#d9a23c", glow: "rgba(247,210,122,.5)", line: "rgba(247,210,122,.4)", color: "#040a16" },
    { id: "sakura", name: "Sakura", sub: "Plum · rose gold", bg: "linear-gradient(135deg,#12090f,#2a1423 55%,#3a1622)", orb1: "#ffb3c7", orb2: "#ffe6ec", orb3: "#d9567e", glow: "rgba(255,179,199,.5)", line: "rgba(255,196,214,.4)", color: "#12090f" },
    { id: "ember", name: "Ember", sub: "Cocoa · firelight", bg: "linear-gradient(135deg,#100704,#26100a 55%,#3a1608)", orb1: "#ffb45c", orb2: "#ffe6bd", orb3: "#d9622a", glow: "rgba(255,180,92,.5)", line: "rgba(255,180,110,.4)", color: "#100704" },
    { id: "amethyst", name: "Amethyst", sub: "Violet · orchid", bg: "linear-gradient(135deg,#0c0818,#1d1436 55%,#241248)", orb1: "#d3b0ff", orb2: "#f2e4ff", orb3: "#8a5cf0", glow: "rgba(211,176,255,.48)", line: "rgba(211,176,255,.4)", color: "#0c0818" },
    { id: "ocean", name: "Ocean", sub: "Abyss · sea glass", bg: "linear-gradient(135deg,#031019,#0a2a3e 55%,#062a4a)", orb1: "#9bd3ff", orb2: "#e4f6ff", orb3: "#3f7dff", glow: "rgba(155,211,255,.5)", line: "rgba(155,211,255,.4)", color: "#031019" },
    { id: "matcha", name: "Matcha", sub: "Forest · sage", bg: "linear-gradient(135deg,#07120c,#12291b 55%,#12301c)", orb1: "#a9d98a", orb2: "#eef6d6", orb3: "#4f9a63", glow: "rgba(169,217,138,.45)", line: "rgba(169,217,138,.4)", color: "#07120c" },
    { id: "graphite", name: "Graphite", sub: "Slate · silver", bg: "linear-gradient(135deg,#0a0b0d,#171a1f 55%,#22262d)", orb1: "#e6e9f0", orb2: "#ffffff", orb3: "#9aa7bd", glow: "rgba(230,233,240,.42)", line: "rgba(230,233,240,.36)", color: "#0a0b0d" },
    { id: "daylight", name: "Daylight", sub: "Cream · gilded ink", bg: "linear-gradient(135deg,#f6edde,#f1d8bf 60%,#e6d2b0)", orb1: "#d98a2b", orb2: "#f7d38a", orb3: "#a05a1a", glow: "rgba(217,138,43,.4)", line: "rgba(110,70,28,.38)", color: "#f4ecdf" }
  ];

  const QUOTES = [
    "One task at a time.",
    "Do the next step. The rest can wait.",
    "Work is a sequence of steps.",
    "Attention is finite. Spend it deliberately.",
    "The timer measures output, not effort."
  ];

  const MOODS = { great: "Great", good: "Good", okay: "Okay", low: "Low", rough: "Rough" };

  const DEFAULT_SETTINGS = {
    userName: "", theme: "arc", animated: true, chimes: true, speakMode: "voiceOnly",
    voiceName: "", voiceRate: 1, voicePitch: 1, handsFree: false, wakeWord: "raphael",
    instantCommands: true, homeCity: "", units: "imperial", brainMode: "online",
    hostedUrl: "https://raphael-host.onrender.com", hostedModel: "raphllm:2.0",
    ollamaUrl: "http://127.0.0.1:11434", localModel: "raphllm:2.0", temperature: 0.35,
    personality: "", startView: "chat"
  };

  const SETTING_FIELDS = {
    setName: { key: "userName", type: "text" },
    setCity: { key: "homeCity", type: "text" },
    setUnits: { key: "units", type: "select" },
    setStart: { key: "startView", type: "select" },
    setInstant: { key: "instantCommands", type: "check" },
    setSpeakMode: { key: "speakMode", type: "select" },
    setVoice: { key: "voiceName", type: "select" },
    setRate: { key: "voiceRate", type: "range", out: "#rateVal", fmt: (v) => Number(v).toFixed(2).replace(/\.?0+$/, "") + "×" },
    setPitch: { key: "voicePitch", type: "range", out: "#pitchVal", fmt: (v) => Number(v).toFixed(2).replace(/\.?0+$/, "") },
    setHandsFree: { key: "handsFree", type: "check" },
    setWakeWord: { key: "wakeWord", type: "text" },
    setChimes: { key: "chimes", type: "check" },
    setAnimated: { key: "animated", type: "check" },
    setBrainMode: { key: "brainMode", type: "select" },
    setHostedUrl: { key: "hostedUrl", type: "text" },
    setHostedModel: { key: "hostedModel", type: "text" },
    setOllamaUrl: { key: "ollamaUrl", type: "text" },
    setLocalModel: { key: "localModel", type: "text" },
    setTemp: { key: "temperature", type: "range", out: "#tempVal", fmt: (v) => Number(v).toFixed(2) },
    setPersonality: { key: "personality", type: "textarea" }
  };

  let state = null;
  let metaInfo = { version: VERSION, platform: PLATFORM, model: MODEL_LABEL };
  let orb = null;
  let aura = null;
  let audioCtx = null;
  let saving = Promise.resolve();
  let tickTimer = null;
  let minuteMark = -1;
  let brainTimer = null;
  let manualRec = null;
  let manualActive = false;
  let manualCancelRequested = false;
  let wakeRec = null;
  let wakeActive = false;
  let wakeArmed = false;
  let wakeHold = false;
  let wakeTimer = null;
  let wakeRetry = null;
  let speechUtterance = null;
  let voices = [];
  let settingsBound = false;
  let completingFocusId = null;
  let themeApplied = "";
  const DEV_PASSWORD = "raphdevtool";
  let devUnlocked = false;
  let devTaps = 0;
  let devTapTimer = 0;

  const ui = {
    view: "chat",
    chatId: null,
    chatBusy: false,
    listening: false,
    speaking: false,
    voiceInput: false,
    settingsOpen: false,
    settingsDirty: new Set(),
    paletteIndex: 0,
    paletteItems: [],
    presetMin: 25,
    focusQuote: 0,
    journalMood: "good",
    weather: null,
    weatherLoading: false,
    weatherError: "",
    weatherErrorAt: 0,
    system: null,
    systemAt: 0,
    brain: { ok: false, mode: "online", label: MODEL_LABEL, detail: "" }
  };

  try {
    const saved = localStorage.getItem("raphael.theme");
    if (saved && THEMES.some((t) => t.id === saved)) document.documentElement.dataset.theme = saved;
    else localStorage.setItem("raphael.theme", "arc");
  } catch (_) {}

  const esc = (value) => String(value == null ? "" : value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const uid = () => (window.crypto && crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2, 8));
  const pad2 = (n) => String(n).padStart(2, "0");
  const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
  const icon = (name, cls = "ico") => `<svg class="${cls}" aria-hidden="true"><use href="#i-${name}"/></svg>`;
  const truncate = (text, n) => { const s = String(text == null ? "" : text).replace(/\s+/g, " ").trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s; };
  const prettyTool = (tool) => { const s = String(tool || "action").replace(/_/g, " "); return s.charAt(0).toUpperCase() + s.slice(1); };

  function toMs(value) {
    if (value == null || value === "") return 0;
    if (typeof value === "number") return value < 1e12 ? value * 1000 : value;
    const n = Number(value);
    if (!Number.isNaN(n) && n > 0) return n < 1e12 ? n * 1000 : n;
    const t = Date.parse(value);
    return Number.isNaN(t) ? 0 : t;
  }

  function dayKey(date = new Date()) {
    const d = date instanceof Date ? date : new Date(date);
    return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
  }

  function startOfDay(ts = Date.now()) {
    const d = new Date(ts);
    return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  }

  function fmtTime(ts) {
    const v = toMs(ts);
    if (!v) return "";
    return new Date(v).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }

  function fmtShortDate(ts) {
    const v = toMs(ts);
    if (!v) return "";
    return new Date(v).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" });
  }

  function fmtWhen(ts) {
    const v = toMs(ts);
    if (!v) return "";
    const now = new Date();
    const d = new Date(v);
    const today = startOfDay(now.getTime());
    const tomorrow = today + 86400000;
    const day = startOfDay(v);
    let label;
    if (day === today) label = "Today";
    else if (day === tomorrow) label = "Tomorrow";
    else label = d.toLocaleDateString([], { weekday: "short", month: "short", day: "numeric", ...(d.getFullYear() !== now.getFullYear() ? { year: "numeric" } : {}) });
    return `${label} · ${fmtTime(v)}`;
  }

  function timeAgo(ts) {
    const v = toMs(ts);
    if (!v) return "";
    const diff = Date.now() - v;
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return "Just now";
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    const days = Math.floor(hrs / 24);
    if (days === 1) return "Yesterday";
    if (days < 7) return `${days} days ago`;
    return new Date(v).toLocaleDateString([], { month: "short", day: "numeric" });
  }

  async function api(path, options = {}) {
    const method = options.method || "GET";
    const headers = { "X-Raphael-Token": TOKEN };
    const init = { method, headers };
    if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    const timeout = options.timeout || 30000;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeout);
    init.signal = ctrl.signal;
    let res;
    try {
      res = await fetch(path, init);
    } catch (err) {
      clearTimeout(timer);
      if (err && err.name === "AbortError") throw new Error("Raphael took too long to answer.");
      throw new Error("Raphael's local server is not answering.");
    }
    clearTimeout(timer);
    let data = null;
    try { data = await res.json(); } catch (_) {}
    if (!res.ok) {
      const msg = (data && (data.message || (data.error && (data.error.message || data.error)) || (typeof data.error === "string" ? data.error : ""))) || `Something went wrong (${res.status}).`;
      throw new Error(msg);
    }
    return data || {};
  }

  function normalizeState(raw) {
    const src = raw && typeof raw === "object" ? raw : {};
    const out = { ...src };
    out.settings = { ...DEFAULT_SETTINGS, ...(src.settings && typeof src.settings === "object" ? src.settings : {}) };
    ["notes", "memory", "schedule", "habits", "journal", "timers", "chats"].forEach((k) => { if (!Array.isArray(out[k])) out[k] = []; });
    const f = src.focus && typeof src.focus === "object" ? src.focus : {};
    let active = f.active && typeof f.active === "object" ? { ...f.active } : null;
    if (active) {
      active.minutes = Number(active.minutes) || 25;
      active.startedAt = toMs(active.startedAt) || Date.now();
      active.endsAt = toMs(active.endsAt) || active.startedAt + active.minutes * 60000;
      if (active.pausedAt) active.pausedAt = toMs(active.pausedAt);
      active.id = active.id || uid();
      active.label = active.label || focusName(active.minutes);
    }
    out.focus = { active, sessions: Array.isArray(f.sessions) ? f.sessions : [] };
    const g = src.gmail && typeof src.gmail === "object" ? src.gmail : {};
    out.gmail = { email: g.email || "", configured: !!g.configured };
    return out;
  }

  function fallbackState() {
    const now = Date.now();
    return normalizeState({
      settings: { ...DEFAULT_SETTINGS, userName: "", personality: "You are raphLLM 2.0, the cold, terse, efficient mind inside Raphael." },
      gmail: { email: "", configured: false }, notes: [], memory: [], schedule: [], habits: [], journal: [],
      focus: { active: null, sessions: [] }, timers: [], chats: [], at: now
    });
  }

  function parseWhen(raw) {
    if (!raw || !String(raw).trim()) return null;
    const text = String(raw).trim().toLowerCase().replace(/\s+/g, " ");
    const now = new Date();
    let m = text.match(/^in\s+(\d+(?:\.\d+)?)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|days?|d)(?:\s+from now)?$/);
    if (m) {
      const n = Number(m[1]);
      const u = m[2];
      const mult = /^s/.test(u) ? 1000 : /^m/.test(u) ? 60000 : /^h/.test(u) ? 3600000 : 86400000;
      return Math.round(now.getTime() + n * mult);
    }
    if (/^\d{4}-\d{2}-\d{2}([t ]\d{2}:\d{2})?/.test(text)) {
      const d = new Date(text.includes("T") ? text : text.replace(" ", "T"));
      if (!Number.isNaN(d.getTime())) return d.getTime();
    }
    let base = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    let explicitDay = false;
    const weekdayWords = { sun: 0, sunday: 0, mon: 1, monday: 1, tue: 2, tues: 2, tuesday: 2, wed: 3, wednesday: 3, thu: 4, thur: 4, thurs: 4, thursday: 4, fri: 5, friday: 5, sat: 6, saturday: 6 };
    const monthWords = { jan: 0, january: 0, feb: 1, february: 1, mar: 2, march: 2, apr: 3, april: 3, may: 4, jun: 5, june: 5, jul: 6, july: 6, aug: 7, august: 7, sep: 8, sept: 8, september: 8, oct: 9, october: 9, nov: 10, november: 10, dec: 11, december: 11 };
    if (/\btomorrow\b/.test(text)) { base.setDate(base.getDate() + 1); explicitDay = true; }
    else if (/\b(today|tonight|this morning|this afternoon|this evening)\b/.test(text)) explicitDay = true;
    else {
      const wd = text.match(/\b(sunday|monday|tuesday|wednesday|thursday|friday|saturday|sun|mon|tues?|wed|thurs?|fri|sat)\b/);
      if (wd) {
        const target = weekdayWords[wd[1]];
        let diff = (target - base.getDay() + 7) % 7;
        if (diff === 0) diff = 7;
        base.setDate(base.getDate() + diff);
        explicitDay = true;
      } else {
        const mon = text.match(/\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sept|sep|october|oct|november|nov|december|dec)\s+(\d{1,2})(?:st|nd|rd|th)?\b/);
        if (mon) {
          const d = new Date(now.getFullYear(), monthWords[mon[1]], Number(mon[2]));
          if (d.getTime() < startOfDay(now.getTime())) d.setFullYear(d.getFullYear() + 1);
          base = d;
          explicitDay = true;
        } else {
          const dm = text.match(/^(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?/);
          if (dm) {
            let yr = dm[3] ? Number(dm[3]) : now.getFullYear();
            if (yr < 100) yr += 2000;
            const d = new Date(yr, Number(dm[1]) - 1, Number(dm[2]));
            if (!Number.isNaN(d.getTime())) { base = d; explicitDay = true; }
          }
        }
      }
    }
    let hour = null, minute = 0, ampm = null;
    const tm = text.match(/\b(?:at|@)\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b/) || text.match(/\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b/);
    if (tm) {
      hour = Number(tm[1]); minute = Number(tm[2] || 0); ampm = tm[3] || null;
    } else if (/\bnoon\b/.test(text)) hour = 12;
    else if (/\bmidnight\b/.test(text)) { hour = 0; base.setDate(base.getDate() + 1); explicitDay = true; }
    else if (/\btonight\b/.test(text)) hour = 20;
    else if (/\bmorning\b/.test(text)) hour = 9;
    else if (/\bafternoon\b/.test(text)) hour = 14;
    else if (/\bevening\b/.test(text)) hour = 19;
    else return null;
    if (hour > 23 || minute > 59) return null;
    if (ampm === "pm" && hour < 12) hour += 12;
    if (ampm === "am" && hour === 12) hour = 0;
    if (!ampm && tm && !tm[2] && hour >= 1 && hour <= 7) hour += 12;
    let d = new Date(base.getFullYear(), base.getMonth(), base.getDate(), hour, minute, 0, 0);
    if (!explicitDay && d.getTime() < now.getTime()) d.setDate(d.getDate() + 1);
    return d.getTime();
  }

  function markdownLite(raw) {
    if (!raw) return "";
    const text = String(raw);
    const chunks = esc(text).split(/(`[^`\n]+`)/g);
    const out = chunks.map((chunk) => {
      if (chunk.length > 1 && chunk.startsWith("`") && chunk.endsWith("`")) return `<code>${chunk.slice(1, -1)}</code>`;
      let s = chunk;
      s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (whole, label, url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`);
      s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, (whole, pre, url) => `${pre}<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`);
      s = s.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
      s = s.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
      return s;
    }).join("");
    return out.replace(/\n{2,}/g, "<br><br>").replace(/\n/g, "<br>");
  }

  function toast(title, body = "", iconName = "spark") {
    const host = $("#toasts");
    if (!host) return;
    while (host.children.length >= 4) host.firstElementChild.remove();
    const node = document.createElement("div");
    node.className = "toast";
    node.setAttribute("role", "status");
    node.innerHTML = `${icon(iconName)}<div><strong>${esc(title)}</strong>${body ? `<small>${esc(body)}</small>` : ""}</div>`;
    const close = () => { node.classList.add("out"); setTimeout(() => node.remove(), 280); };
    node.addEventListener("click", close);
    host.appendChild(node);
    setTimeout(close, 6200);
  }

  function focusName(minutes) {
    const m = Number(minutes);
    if (m === 5) return "Short break";
    if (m === 15) return "Long break";
    return "Focus";
  }

  function saveKeys(keys) {
    if (!state) return Promise.resolve();
    const payload = {};
    for (const key of keys) payload[key] = state[key];
    saving = saving.then(async () => {
      const res = await api("/api/state", { method: "POST", body: payload });
      if (res && res.state) applyState(res.state);
    }).catch((err) => {
      toast("Couldn't save that", err.message || "Your last change may not be stored.");
    });
    return saving;
  }

  function flushSaves() {
    return saving.catch(() => {});
  }

  function applyThemeDom(themeId, options = {}) {
    const id = THEMES.some((t) => t.id === themeId) ? themeId : "arc";
    const changed = themeApplied !== id;
    themeApplied = id;
    document.documentElement.dataset.theme = id;
    if (changed) {
      try { localStorage.setItem("raphael.theme", id); } catch (_) {}
      const metaTheme = document.querySelector('meta[name="theme-color"]');
      const theme = THEMES.find((t) => t.id === id);
      if (metaTheme && theme) metaTheme.setAttribute("content", theme.color);
      // Rebuild the aura and ring sprites only when the palette really changes.
      if (orb) orb.setTheme();
      if (aura) aura.setTheme();
    }
    if (options.updateState !== false && state) state.settings.theme = id;
    updateThemeCards();
  }

  function selectTheme(themeId) {
    if (!state || !THEMES.some((t) => t.id === themeId)) return;
    applyThemeDom(themeId);
    state.settings.theme = themeId;
    ui.settingsDirty.add("theme");
    queueSetting("theme", themeId, 140);
  }

  function buildThemeGrid() {
    const host = $("#themeGrid");
    if (!host) return;
    host.innerHTML = "";
    for (const t of THEMES) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "theme-card";
      btn.dataset.theme = t.id;
      btn.title = t.sub;
      const sw = document.createElement("span");
      sw.className = "theme-swatch";
      sw.style.background = t.bg;
      sw.style.setProperty("--sw-orb1", t.orb1);
      sw.style.setProperty("--sw-orb2", t.orb2);
      sw.style.setProperty("--sw-orb3", t.orb3);
      sw.style.setProperty("--sw-glow", t.glow);
      sw.style.setProperty("--sw-line", t.line);
      const label = document.createElement("span");
      label.className = "theme-name";
      label.innerHTML = `<strong>${esc(t.name)}</strong><small>${esc(t.sub)}</small>`;
      btn.append(sw, label);
      btn.addEventListener("click", () => selectTheme(t.id));
      host.appendChild(btn);
    }
    updateThemeCards();
  }

  function updateThemeCards() {
    const current = document.documentElement.dataset.theme || "arc";
    $$(".theme-card").forEach((card) => card.classList.toggle("on", card.dataset.theme === current));
  }

  function updateGreetings() {
    const empty = $("#emptyGreeting");
    if (empty) empty.textContent = "What do you need?";
    const todayGreet = $("#todayGreeting");
    if (todayGreet) todayGreet.textContent = "Today.";
    const eyebrow = $("#todayEyebrow");
    if (eyebrow) eyebrow.textContent = new Date().toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" });
    const sub = $("#todaySub");
    if (sub) sub.textContent = "Your day at a glance.";
    const journalDate = $("#journalDate");
    if (journalDate) journalDate.textContent = new Date().toLocaleDateString([], { weekday: "long", month: "long", day: "numeric", year: "numeric" });
  }

  const settingTimers = {};
  function queueSetting(key, value, delay = 420) {
    ui.settingsDirty.add(key);
    clearTimeout(settingTimers[key]);
    settingTimers[key] = setTimeout(async () => {
      try {
        const res = await api("/api/settings", { method: "POST", body: { [key]: value } });
        ui.settingsDirty.delete(key);
        if (res && res.state) applyState(res.state);
      } catch (err) {
        ui.settingsDirty.delete(key);
        toast("Couldn't save setting", err.message || "Try again.");
      }
    }, delay);
  }

  function applyState(next, options = {}) {
    if (!next || typeof next !== "object") return;
    state = normalizeState(next);
    if (ui.chatId && !state.chats.some((c) => c.id === ui.chatId)) ui.chatId = null;
    if (state.settings.theme) applyThemeDom(state.settings.theme, { updateState: false });
    const animated = state.settings.animated !== false;
    document.body.classList.toggle("no-anim", !animated);
    if (orb) orb.setAnimated(animated);
    if (aura) aura.setAnimated(animated);
    updateGreetings();
    renderCore();
    renderHistory();
    if (ui.view === "today") renderToday();
    else if (ui.view === "focus") renderFocus();
    else if (ui.view === "habits") renderHabits();
    else if (ui.view === "journal") renderJournal();
    else if (ui.view === "schedule") renderSchedule();
    else if (ui.view === "notes") renderNotes();
    else if (ui.view === "memory") renderMemory();
    updateNotifyState();
    renderDeviceInfo();
    syncSettingsForm();
    syncVoiceWake();
    if (options.syncChat && ui.view === "chat") renderLog();
  }

  function renderDeviceInfo() {
    const host = $("#deviceInfo");
    if (!host) return;
    const sys = ui.system || {};
    const mode = state && state.settings.brainMode === "local" ? "local" : "online";
    const mind = mode === "local"
      ? "Local Ollama Modelfile on qwen3.5:4b · not trained weights yet"
      : "Hosted upstream · host defaults to 2 fallbacks · not trained weights yet";
    const rows = [
      ["Version", VERSION],
      ["Platform", PLATFORM],
      ["Mind", `${MODEL_LABEL} · ${mode}`],
      ["raphLLM", mind],
      ["Machine", sys.hostname || "This computer"],
      ["Data", "Saved on this computer · online chat goes to hosted raphLLM"]
    ];
    host.innerHTML = rows.map(([k, v]) => `<div class="meta-row"><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join("");
    const pill = $("#versionPill");
    if (pill) pill.textContent = VERSION;
  }

  function populateVoiceSelect() {
    const sel = $("#setVoice");
    if (!sel) return;
    const current = state && state.settings ? state.settings.voiceName || "" : "";
    const sorted = [...voices].sort((a, b) => {
      const ae = /^en(-|_|$)/i.test(a.lang || ""), be = /^en(-|_|$)/i.test(b.lang || "");
      if (ae !== be) return ae ? -1 : 1;
      return String(a.name).localeCompare(String(b.name));
    });
    const opts = ['<option value="">Best available</option>'];
    const names = new Set();
    for (const v of sorted) {
      if (!v.name || names.has(v.name)) continue;
      names.add(v.name);
      opts.push(`<option value="${esc(v.name)}">${esc(v.name)}${v.lang ? ` — ${esc(v.lang)}` : ""}</option>`);
    }
    if (current && !names.has(current)) opts.push(`<option value="${esc(current)}">${esc(current)}</option>`);
    const wasDirty = ui.settingsDirty.has("voiceName") || document.activeElement === sel;
    sel.innerHTML = opts.join("");
    if (!wasDirty) sel.value = current;
  }

  function syncSettingsForm() {
    if (!state) return;
    const s = state.settings;
    populateVoiceSelect();
    for (const [id, cfg] of Object.entries(SETTING_FIELDS)) {
      const el = document.getElementById(id);
      if (!el) continue;
      const dirty = ui.settingsDirty.has(cfg.key) || document.activeElement === el;
      if (!dirty) {
        if (cfg.type === "check") el.checked = !!s[cfg.key];
        else el.value = s[cfg.key] == null ? "" : s[cfg.key];
      }
      if (cfg.out) {
        const out = $(cfg.out);
        if (out) out.textContent = cfg.fmt ? cfg.fmt(cfg.type === "range" ? Number(s[cfg.key]) : s[cfg.key]) : s[cfg.key];
      }
    }
    const gmail = state.gmail || { email: "", configured: false };
    const ge = $("#gmailEmail");
    if (ge && document.activeElement !== ge && !ui.settingsDirty.has("gmailEmail")) ge.value = gmail.email || "";
    const gs = $("#gmailState");
    if (gs) { gs.textContent = gmail.configured ? "Connected" : "Not connected"; gs.classList.toggle("good", !!gmail.configured); }
    const support = $("#voiceSupport");
    if (support) support.textContent = speechSupportText();
    updateThemeCards();
    updateNotifyState();
  }

  function renderCore() {
    if (!state) return;
    const s = state.settings;
    const coreSub = $("#coreSub");
    if (coreSub) {
      const mode = s.brainMode === "local" ? "local" : "online";
      coreSub.textContent = `${mode} · ${ui.brain.ok ? "ready" : (ui.brain.detail ? "offline" : "checking…")}`;
    }
    const now = new Date();
    const today = dayKey(now);
    const habits = state.habits || [];
    const habitsDone = habits.filter((h) => Array.isArray(h.days) && h.days.includes(today)).length;
    const upcoming = (state.schedule || []).filter((e) => !e.done && toMs(e.when) >= Date.now() - 3600000).sort((a, b) => toMs(a.when) - toMs(b.when));
    const coreToday = $("#coreToday");
    if (coreToday) {
      let html = `<strong>Today</strong><span>${esc(now.toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" }))}</span>`;
      const w = weatherFresh();
      if (w) html += `<span> · ${esc(weatherTempText(w))} in ${esc(w.city || s.homeCity)}</span>`;
      html += `<span> · ${habits.length ? `${habitsDone}/${habits.length} habits` : "no habits yet"}</span>`;
      coreToday.innerHTML = html;
    }
    const coreNext = $("#coreNext");
    if (coreNext) {
      if (upcoming.length) {
        coreNext.innerHTML = upcoming.slice(0, 3).map((e) => `<div class="next-item"><span class="next-time">${esc(fmtTime(e.when))}</span><span>${esc(e.title || "Untitled")}</span></div>`).join("");
      } else {
        coreNext.innerHTML = `<div class="mini-empty">Nothing scheduled.</div>`;
      }
    }
    const coreStats = $("#coreStats");
    if (coreStats) {
      const sys = ui.system;
      if (!sys) {
        coreStats.innerHTML = `<div class="core-stat"><small>system</small><span>Reading…</span></div>`;
      } else {
        const rows = [
          ["CPU", sys.cpu || "—"], ["Memory", sys.memory || "—"],
          ["Battery", sys.battery || "—"], ["Disk", sys.disk || "—"]
        ];
        coreStats.innerHTML = rows.map(([k, v]) => `<div class="core-stat"><small>${esc(k)}</small><span>${esc(v)}</span></div>`).join("");
      }
    }
  }

  function weatherFresh() {
    if (!state || !state.settings.homeCity) return null;
    const w = ui.weather;
    if (!w || !w.data || !w.data.ok) return null;
    if (w.city !== state.settings.homeCity || w.units !== state.settings.units) return null;
    if (Date.now() - w.at > 15 * 60 * 1000) return null;
    return w.data;
  }

  function unitSuffix(unit) {
    const s = String(unit || "").toLowerCase();
    if (s.includes("c") || s.includes("metric")) return "°C";
    return "°F";
  }

  function weatherTempText(w) {
    const t = Number(w.temp);
    return `${Number.isFinite(t) ? Math.round(t) : "—"}${unitSuffix(w.unit)}`;
  }

  function weatherIconName(desc) {
    const d = String(desc || "").toLowerCase();
    if (/thunder|storm|lightning/.test(d)) return "storm";
    if (/snow|sleet|flurr|ice/.test(d)) return "snow";
    if (/rain|drizzle|shower/.test(d)) return "rain";
    if (/fog|mist|haze/.test(d)) return "fog";
    if (/clear|sun|bright/.test(d)) return "sun";
    return "cloud";
  }

  async function loadWeather(force = false) {
    if (!state) return;
    const city = String(state.settings.homeCity || "").trim();
    if (!city) { ui.weather = null; renderWeatherCard(); renderCore(); return; }
    if (weatherFresh() && !force) { renderWeatherCard(); renderCore(); return; }
    if (ui.weatherLoading) return;
    ui.weatherLoading = true;
    ui.weatherError = "";
    renderWeatherCard();
    try {
      const res = await api(`/api/weather?city=${encodeURIComponent(city)}`, { timeout: 15000 });
      if (res && res.ok) {
        ui.weather = { data: res, at: Date.now(), city, units: state.settings.units };
        ui.weatherErrorAt = 0;
      } else {
        ui.weatherError = (res && res.error) || "Weather lookup failed.";
        ui.weatherErrorAt = Date.now();
      }
    } catch (err) {
      ui.weatherError = err.message || "Weather lookup failed.";
      ui.weatherErrorAt = Date.now();
    }
    ui.weatherLoading = false;
    renderWeatherCard();
    renderCore();
  }

  function renderWeatherCard() {
    const card = $("#weatherCard");
    if (!card || !state) return;
    const city = String(state.settings.homeCity || "").trim();
    if (!city) {
      card.innerHTML = `<div class="weather-empty"><div><h2>Weather</h2><p>Set a home city to show weather here.</p></div><button class="btn ghost" type="button" id="weatherCityBtn"><svg class="ico"><use href="#i-settings"/></svg>Set city</button></div>`;
      return;
    }
    const w = weatherFresh() || (ui.weather && ui.weather.city === city && ui.weather.data && ui.weather.data.ok ? ui.weather.data : null);
    if (w) {
      const hi = Number(w.high), lo = Number(w.low);
      const suffix = unitSuffix(w.unit);
      const hilo = Number.isFinite(hi) && Number.isFinite(lo) ? `${Math.round(hi)}${suffix} / ${Math.round(lo)}${suffix}` : "";
      card.innerHTML = `<div class="weather-main"><div class="weather-city">${esc(w.city || city)}</div><div class="weather-temp">${esc(weatherTempText(w))}</div><div class="weather-desc">${esc(w.desc || "Outside")}</div></div><div class="weather-side"><div class="weather-icon">${icon(weatherIconName(w.desc), "ico")}</div>${hilo ? `<div class="weather-hilo">High ${esc(hilo.split(" / ")[0])} · Low ${esc(hilo.split(" / ")[1] || "")}</div>` : ""}</div>`;
      return;
    }
    if (ui.weatherLoading) {
      card.innerHTML = `<div class="weather-empty"><div><h2>Loading weather…</h2><p>Checking the weather for ${esc(city)}.</p></div><div class="weather-icon">${icon("cloud")}</div></div>`;
      return;
    }
    card.innerHTML = `<div class="weather-empty"><div><h2>${esc(city)}</h2><p>${esc(ui.weatherError || "Weather lookup failed.")}</p></div><button class="btn ghost" type="button" id="weatherRetry">${icon("reset")}Try again</button></div>`;
  }

  async function loadSystem(force = false) {
    if (ui.system && !force && Date.now() - ui.systemAt < 45000) return;
    try {
      const res = await api("/api/system", { timeout: 12000 });
      if (res && res.ok !== false) { ui.system = res; ui.systemAt = Date.now(); renderCore(); renderDeviceInfo(); }
    } catch (_) {}
  }

  function renderToday() {
    if (!state) return;
    updateGreetings();
    const now = Date.now();
    const today = dayKey();
    const upcoming = (state.schedule || []).filter((e) => !e.done && toMs(e.when) >= now - 3600000).sort((a, b) => toMs(a.when) - toMs(b.when));
    const habits = state.habits || [];
    const doneHabits = habits.filter((h) => Array.isArray(h.days) && h.days.includes(today)).length;
    const focusToday = (state.focus.sessions || []).filter((s) => dayKey(new Date(toMs(s.endedAt))) === today).length;
    const setText = (sel, v) => { const el = $(sel); if (el) el.textContent = v; };
    setText("#statUpcoming", String(upcoming.length));
    setText("#statHabits", `${doneHabits}/${habits.length}`);
    setText("#statFocus", String(focusToday));
    setText("#statNotes", String((state.notes || []).length));
    renderWeatherCard();
    const weatherNow = weatherFresh();
    if (state.settings.homeCity && !weatherNow && !ui.weatherLoading && (!ui.weatherErrorAt || Date.now() - ui.weatherErrorAt > 60000)) loadWeather();
    const schHost = $("#todaySchedule");
    if (schHost) {
      const items = upcoming.slice(0, 5);
      schHost.innerHTML = items.length ? items.map((e) => `<div class="mini-item"><span class="mini-time">${esc(fmtWhen(e.when))}</span><span class="mini-text">${esc(e.title || "Untitled")}</span></div>`).join("") : `<div class="mini-empty">Nothing scheduled.</div>`;
    }
    const habHost = $("#todayHabits");
    if (habHost) {
      habHost.innerHTML = habits.length ? habits.slice(0, 5).map((h) => {
        const done = Array.isArray(h.days) && h.days.includes(today);
        return `<div class="mini-item"><button class="mini-check ${done ? "on" : ""}" type="button" data-today-habit="${esc(h.id)}" aria-label="Toggle ${esc(h.name)}">${icon("check")}</button><span class="mini-text">${esc(h.name)}</span></div>`;
      }).join("") : `<div class="mini-empty">No habits yet.</div>`;
    }
    renderCore();
  }

  function activeRemainingMs(active) {
    if (!active) return 0;
    const ref = active.pausedAt ? toMs(active.pausedAt) : Date.now();
    return Math.max(0, toMs(active.endsAt) - ref);
  }

  function formatDuration(ms) {
    const total = Math.max(0, Math.ceil(ms / 1000));
    const m = Math.floor(total / 60);
    const s = total % 60;
    return `${pad2(m)}:${pad2(s)}`;
  }

  function updateFocusDisplay() {
    if (!state) return;
    const active = state.focus ? state.focus.active : null;
    const minutes = active ? Number(active.minutes) || ui.presetMin : ui.presetMin;
    const total = minutes * 60000;
    const remaining = active ? activeRemainingMs(active) : total;
    const timeEl = $("#focusTime");
    if (timeEl) timeEl.textContent = formatDuration(remaining);
    const ring = $("#focusRing");
    if (ring) {
      const C = FOCUS_C;
      ring.style.strokeDasharray = String(C);
      const empty = active ? 1 - remaining / total : 0;
      ring.style.strokeDashoffset = String(clamp(empty, 0, 1) * C);
    }
    const paused = !!(active && active.pausedAt);
    const modeEl = $("#focusMode");
    if (modeEl) modeEl.textContent = active ? (paused ? "Paused" : `${active.label || focusName(minutes)} · ${minutes} minutes`) : `${focusName(ui.presetMin)} · ${minutes} minutes`;
    const toggle = $("#focusToggle");
    if (toggle) {
      const label = active ? (paused ? "Resume" : "Pause") : "Start focus";
      const iconName = active && !paused ? "pause" : "play";
      toggle.innerHTML = `${icon(iconName)}<span>${label}</span>`;
      toggle.classList.toggle("primary", !active || paused);
      toggle.classList.toggle("ghost", !!(active && !paused));
    }
    $$(".focus-presets [data-min]").forEach((b) => b.classList.toggle("on", !active && Number(b.dataset.min) === Number(ui.presetMin)));
  }

  function renderFocus() {
    if (!state) return;
    const active = state.focus ? state.focus.active : null;
    const today = dayKey();
    const todays = (state.focus.sessions || []).filter((s) => dayKey(new Date(toMs(s.endedAt))) === today).sort((a, b) => toMs(b.endedAt) - toMs(a.endedAt));
    const count = $("#focusSessionsToday");
    if (count) count.textContent = String(todays.length);
    const list = $("#focusSessionList");
    if (list) {
      list.innerHTML = todays.length ? todays.slice(0, 8).map((s) => `<div class="mini-item"><span class="mini-time">${esc(fmtTime(s.endedAt))}</span><span class="mini-text">${esc(Number(s.minutes) || 25)} minutes</span>${icon("check")}</div>`).join("") : `<div class="mini-empty">No sessions today.</div>`;
    }
    const quote = $("#focusQuote");
    if (quote) quote.textContent = QUOTES[ui.focusQuote % QUOTES.length];
    if (active) {
      ui.presetMin = Number(active.minutes) || ui.presetMin;
    }
    updateFocusDisplay();
  }

  function selectFocusPreset(minutes) {
    if (!state) return;
    if (state.focus && state.focus.active) { toast("Session active", "Finish or reset the current session first."); return; }
    ui.presetMin = Number(minutes) || 25;
    updateFocusDisplay();
  }

  function focusToggle() {
    if (!state) return;
    const f = state.focus;
    if (f.active) {
      if (f.active.pausedAt) {
        const pausedFor = Date.now() - toMs(f.active.pausedAt);
        f.active.endsAt = toMs(f.active.endsAt) + pausedFor;
        delete f.active.pausedAt;
        toast("Resumed", "The timer is running.");
      } else {
        const remaining = activeRemainingMs(f.active);
        f.active.pausedAt = Date.now();
        f.active.endsAt = Date.now() + remaining;
      }
      saveKeys(["focus"]);
      renderFocus();
      renderToday();
      return;
    }
    const minutes = Number(ui.presetMin) || 25;
    const now = Date.now();
    f.active = { id: uid(), label: focusName(minutes), minutes, startedAt: now, endsAt: now + minutes * 60000 };
    saveKeys(["focus"]);
    playChime("soft");
    toast(`${focusName(minutes)} started`, `${minutes} minutes.`);
    renderFocus();
    renderToday();
    renderCore();
  }

  function focusReset() {
    if (!state || !state.focus.active) return;
    state.focus.active = null;
    saveKeys(["focus"]);
    renderFocus();
    renderToday();
    renderCore();
  }

  function clearFocusCount() {
    if (!state) return;
    const today = dayKey();
    const remaining = (state.focus.sessions || []).filter((s) => dayKey(new Date(toMs(s.endedAt))) !== today);
    if (remaining.length === (state.focus.sessions || []).length) { toast("Nothing to clear", "No sessions logged today."); return; }
    if (!confirm("Clear today's focus sessions?")) return;
    state.focus.sessions = remaining;
    saveKeys(["focus"]);
    renderFocus();
    renderToday();
    renderCore();
  }

  function completeFocus(active) {
    if (!state || completingFocusId === active.id) return;
    completingFocusId = active.id;
    const minutes = Number(active.minutes) || 25;
    const endedAt = Date.now();
    state.focus.active = null;
    state.focus.sessions = [...(state.focus.sessions || []), { id: uid(), minutes, endedAt }].slice(-200);
    saveKeys(["focus"]);
    ui.presetMin = 25;
    playChime("focus");
    notify("Focus complete", `${minutes} minutes logged.`);
    toast("Focus complete", `${minutes} minutes logged.`);
    if (state.settings.speakMode === "always") speak("Focus complete.", { force: true });
    renderFocus();
    renderToday();
    renderCore();
    setTimeout(() => { completingFocusId = null; }, 1200);
  }

  function tickFocus() {
    if (!state || !state.focus || !state.focus.active) return;
    const active = state.focus.active;
    if (!active.pausedAt && toMs(active.endsAt) <= Date.now()) { completeFocus(active); return; }
    updateFocusDisplay();
  }

  function habitStreak(habit) {
    const days = new Set(Array.isArray(habit.days) ? habit.days : []);
    let cursor = new Date();
    if (!days.has(dayKey(cursor))) cursor.setDate(cursor.getDate() - 1);
    let streak = 0;
    for (let i = 0; i < 400; i++) {
      if (!days.has(dayKey(cursor))) break;
      streak++;
      cursor.setDate(cursor.getDate() - 1);
    }
    return streak;
  }

  function lastSevenDays() {
    const out = [];
    const base = new Date();
    for (let i = 6; i >= 0; i--) {
      const d = new Date(base.getFullYear(), base.getMonth(), base.getDate() - i, 12);
      out.push({ key: dayKey(d), label: d.toLocaleDateString([], { weekday: "narrow" }) });
    }
    return out;
  }

  function renderHabits() {
    const host = $("#habitList");
    if (!host || !state) return;
    const today = dayKey();
    const list = state.habits || [];
    if (!list.length) {
      host.innerHTML = `<div class="empty-line">No habits yet.</div>`;
      return;
    }
    const week = lastSevenDays();
    host.innerHTML = list.map((h) => {
      const days = new Set(Array.isArray(h.days) ? h.days : []);
      const done = days.has(today);
      const streak = habitStreak(h);
      const dots = week.map((d) => `<i class="${days.has(d.key) ? "on" : ""} ${d.key === today ? "today" : ""}" title="${esc(d.key)}"></i>`).join("");
      return `<div class="habit-row">
        <button class="habit-check ${done ? "on" : ""}" type="button" data-habit-check="${esc(h.id)}" aria-label="Mark ${esc(h.name)} ${done ? "not done" : "done"} today">${icon("check")}</button>
        <div class="habit-main"><div class="habit-name">${esc(h.name)}</div><div class="habit-meta"><span class="streak">${streak === 0 ? "no streak" : `${streak} day${streak === 1 ? "" : "s"} in a row`}</span><span class="dots">${dots}</span></div></div>
        <button class="row-del" type="button" data-habit-del="${esc(h.id)}" aria-label="Delete ${esc(h.name)}">${icon("trash")}</button>
      </div>`;
    }).join("");
  }

  function toggleHabit(id) {
    if (!state) return;
    const h = (state.habits || []).find((x) => x.id === id);
    if (!h) return;
    const today = dayKey();
    const days = new Set(Array.isArray(h.days) ? h.days : []);
    if (days.has(today)) { days.delete(today); toast("Unchecked", h.name); }
    else { days.add(today); playChime("soft"); toast("Checked off", h.name); }
    h.days = [...days].sort();
    saveKeys(["habits"]);
    renderHabits();
    renderToday();
    renderCore();
  }

  function deleteHabit(id) {
    if (!state) return;
    const h = (state.habits || []).find((x) => x.id === id);
    if (!h) return;
    if (!confirm(`Delete the habit “${h.name}”?`)) return;
    state.habits = state.habits.filter((x) => x.id !== id);
    saveKeys(["habits"]);
    renderHabits();
    renderToday();
    renderCore();
  }

  function addHabit(name) {
    if (!state) return false;
    const clean = String(name || "").trim().slice(0, 80);
    if (!clean) return false;
    if ((state.habits || []).some((h) => h.name.toLowerCase() === clean.toLowerCase())) { toast("Habit already exists", clean); return false; }
    state.habits.unshift({ id: uid(), name: clean, days: [], at: Date.now() });
    saveKeys(["habits"]);
    renderHabits();
    renderToday();
    renderCore();
    return true;
  }

  function setJournalMood(mood) {
    if (!MOODS[mood]) return;
    ui.journalMood = mood;
    $$(".mood-btn").forEach((b) => b.classList.toggle("on", b.dataset.mood === mood));
  }

  function renderJournal() {
    if (!state) return;
    updateGreetings();
    $$(".mood-btn").forEach((b) => b.classList.toggle("on", b.dataset.mood === ui.journalMood));
    const entries = [...(state.journal || [])].sort((a, b) => toMs(b.at) - toMs(a.at));
    const count = $("#journalCount");
    if (count) count.textContent = entries.length ? `${entries.length} saved ${entries.length === 1 ? "page" : "pages"}` : "No entries yet.";
    const host = $("#journalList");
    if (!host) return;
    host.innerHTML = entries.length ? entries.map((e) => `<article class="entry-card"><div class="entry-head"><span class="entry-date">${esc(new Date(toMs(e.at)).toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" }))} · ${esc(fmtTime(e.at))}</span><span class="entry-mood">${esc(MOODS[e.mood] || e.mood || "Note")}</span></div><div class="entry-text">${esc(e.text || "")}</div><div class="editor-foot" style="margin-top:8px"><span></span><button class="row-del" type="button" data-journal-del="${esc(e.id)}" aria-label="Delete entry">${icon("trash")}</button></div></article>`).join("") : `<div class="empty-line">No entries yet.</div>`;
  }

  function saveJournalEntry() {
    if (!state) return;
    const textEl = $("#journalText");
    const text = textEl ? textEl.value.trim() : "";
    if (!text) { toast("Empty entry", "Write something first."); if (textEl) textEl.focus(); return; }
    state.journal.unshift({ id: uid(), mood: ui.journalMood, text, at: Date.now() });
    saveKeys(["journal"]);
    if (textEl) textEl.value = "";
    toast("Entry saved");
    renderJournal();
    renderToday();
    renderCore();
  }

  function deleteJournalEntry(id) {
    if (!state || !confirm("Delete this journal entry?")) return;
    state.journal = state.journal.filter((e) => e.id !== id);
    saveKeys(["journal"]);
    renderJournal();
    renderToday();
    renderCore();
  }

  function renderSchedule() {
    const host = $("#schList");
    if (!host || !state) return;
    const list = [...(state.schedule || [])];
    list.sort((a, b) => {
      if (!!a.done !== !!b.done) return a.done ? 1 : -1;
      return a.done ? toMs(b.when) - toMs(a.when) : toMs(a.when) - toMs(b.when);
    });
    if (!list.length) { host.innerHTML = `<div class="empty-line">Nothing on your schedule.</div>`; return; }
    host.innerHTML = list.map((e) => `<div class="habit-row ${e.done ? "done" : ""}" style="${e.done ? "opacity:.6" : ""}"><button class="mini-check ${e.done ? "on" : ""}" type="button" data-sch-toggle="${esc(e.id)}" aria-label="Mark ${esc(e.title || "appointment")} done">${icon("check")}</button><div class="habit-main"><div class="habit-name">${esc(e.title || "Untitled")}</div><div class="habit-meta"><span class="streak">${esc(fmtWhen(e.when))}</span></div></div><button class="row-del" type="button" data-sch-del="${esc(e.id)}" aria-label="Delete appointment">${icon("trash")}</button></div>`).join("");
  }

  function addScheduleEntry(title, whenText) {
    if (!state) return false;
    const clean = String(title || "").trim().slice(0, 120);
    const when = parseWhen(whenText);
    if (!clean) { toast("Missing title", "Add a short title."); return false; }
    if (!when) { toast("Invalid time", "Try “tomorrow at 3 pm”, “today at 18:30” or “in 2 hours”."); return false; }
    state.schedule.push({ id: uid(), title: clean, when, done: false });
    saveKeys(["schedule"]);
    renderSchedule();
    renderToday();
    renderCore();
    return true;
  }

  function toggleSchedule(id) {
    if (!state) return;
    const e = state.schedule.find((x) => x.id === id);
    if (!e) return;
    e.done = !e.done;
    if (e.done) playChime("soft");
    saveKeys(["schedule"]);
    renderSchedule();
    renderToday();
    renderCore();
  }

  function deleteSchedule(id) {
    if (!state) return;
    const e = state.schedule.find((x) => x.id === id);
    if (!e) return;
    state.schedule = state.schedule.filter((x) => x.id !== id);
    saveKeys(["schedule"]);
    renderSchedule();
    renderToday();
    renderCore();
  }

  function sortedNotes() {
    const q = String(($("#noteSearch") || {}).value || "").trim().toLowerCase();
    return [...((state && state.notes) || [])].filter((n) => !q || String(n.text || "").toLowerCase().includes(q)).sort((a, b) => {
      if (!!a.pinned !== !!b.pinned) return a.pinned ? -1 : 1;
      return toMs(b.at) - toMs(a.at);
    });
  }

  function renderNotes() {
    const host = $("#noteList");
    if (!host || !state) return;
    const list = sortedNotes();
    if (!list.length) {
      const hasQuery = String(($("#noteSearch") || {}).value || "").trim();
      host.innerHTML = `<div class="empty-line">${hasQuery ? "No notes match that search." : "No notes yet."}</div>`;
      return;
    }
    host.innerHTML = list.map((n) => `<div class="note-row ${n.pinned ? "pinned" : ""}"><div class="note-body"><div class="note-text">${esc(n.text || "")}</div><div class="note-date">${esc(timeAgo(n.at))}${n.pinned ? " · pinned" : ""}</div></div><button class="note-pin ${n.pinned ? "on" : ""}" type="button" data-note-pin="${esc(n.id)}" aria-label="${n.pinned ? "Unpin" : "Pin"} note">${icon("pin")}</button><button class="row-del" type="button" data-note-del="${esc(n.id)}" aria-label="Delete note">${icon("trash")}</button></div>`).join("");
  }

  function addNote(text) {
    if (!state) return false;
    const clean = String(text || "").trim().slice(0, 1000);
    if (!clean) return false;
    state.notes.unshift({ id: uid(), text: clean, pinned: false, at: Date.now() });
    saveKeys(["notes"]);
    renderNotes();
    renderToday();
    renderCore();
    return true;
  }

  function toggleNotePin(id) {
    if (!state) return;
    const n = state.notes.find((x) => x.id === id);
    if (!n) return;
    n.pinned = !n.pinned;
    saveKeys(["notes"]);
    renderNotes();
  }

  function deleteNote(id) {
    if (!state) return;
    state.notes = state.notes.filter((x) => x.id !== id);
    saveKeys(["notes"]);
    renderNotes();
    renderToday();
    renderCore();
  }

  function exportNotes() {
    if (!state) return;
    const list = sortedNotes();
    const md = `# Raphael Notes\n\n` + (list.length ? list.map((n) => `## ${new Date(toMs(n.at)).toLocaleString()}${n.pinned ? " · pinned" : ""}\n\n${n.text || ""}\n`).join("\n") : "No notes yet.\n");
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `raphael-notes-${dayKey()}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    toast("Notes exported", "Saved as a Markdown file.");
  }

  function renderMemory() {
    const host = $("#memList");
    if (!host || !state) return;
    const list = [...(state.memory || [])].sort((a, b) => toMs(b.at) - toMs(a.at));
    if (!list.length) { host.innerHTML = `<div class="empty-line">No saved facts.</div>`; return; }
    host.innerHTML = list.map((m) => `<div class="mem-row"><div class="mem-text">${esc(m.text || "")}</div><span class="mem-date">${esc(timeAgo(m.at))}</span><button class="row-del" type="button" data-mem-del="${esc(m.id)}" aria-label="Forget this">${icon("trash")}</button></div>`).join("");
  }

  function addMemory(text) {
    if (!state) return false;
    const clean = String(text || "").trim().slice(0, 300);
    if (!clean) return false;
    state.memory.unshift({ id: uid(), text: clean, at: Date.now() });
    saveKeys(["memory"]);
    renderMemory();
    return true;
  }

  function setView(name, options = {}) {
    if (!VIEWS.includes(name)) name = "chat";
    if (name === "focus" && options.rotateQuote !== false) ui.focusQuote = (ui.focusQuote + 1) % QUOTES.length;
    ui.view = name;
    $$(".view").forEach((v) => v.classList.toggle("on", v.dataset.view === name));
    $$("#nav .nav-btn").forEach((b) => b.classList.toggle("on", b.dataset.view === name));
    const history = $("#historyPanel");
    if (history) history.hidden = true;
    if (name === "chat") { renderLog(); const input = $("#input"); if (!options.noFocus && input) setTimeout(() => { if (ui.view === "chat") input.focus(); }, 40); }
    else if (name === "today") { renderToday(); loadWeather(); loadSystem(); }
    else if (name === "focus") renderFocus();
    else if (name === "habits") renderHabits();
    else if (name === "journal") renderJournal();
    else if (name === "schedule") renderSchedule();
    else if (name === "notes") renderNotes();
    else if (name === "memory") renderMemory();
    renderCore();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderAll() {
    if (!state) return;
    document.body.classList.toggle("no-anim", state.settings.animated === false);
    applyThemeDom(state.settings.theme || "arc");
    updateGreetings();
    renderLog();
    renderHistory();
    renderToday();
    renderFocus();
    renderHabits();
    renderJournal();
    renderSchedule();
    renderNotes();
    renderMemory();
    renderCore();
    renderDeviceInfo();
    syncSettingsForm();
    updateBrainUI();
    syncVoiceWake();
  }

  function currentChat() {
    if (!state || !ui.chatId) return null;
    return state.chats.find((c) => c.id === ui.chatId) || null;
  }

  function currentMessages() {
    const chat = currentChat();
    return chat && Array.isArray(chat.messages) ? chat.messages : [];
  }

  function ensureChat() {
    let chat = currentChat();
    if (chat) return chat;
    chat = { id: uid(), title: "New chat", at: Date.now(), messages: [] };
    state.chats = [chat, ...(state.chats || [])].slice(0, 20);
    ui.chatId = chat.id;
    try { localStorage.setItem("raphael.chatId", chat.id); } catch (_) {}
    return chat;
  }

  function restoreChatSelection() {
    let saved = null;
    try { saved = localStorage.getItem("raphael.chatId"); } catch (_) {}
    if (saved && state.chats.some((c) => c.id === saved)) { ui.chatId = saved; return; }
    const sorted = [...state.chats].sort((a, b) => toMs(b.at) - toMs(a.at));
    ui.chatId = sorted.length ? sorted[0].id : null;
  }

  function addMessageToChat(chat, role, text, extra = {}) {
    const msg = { id: uid(), role, text: String(text == null ? "" : text), at: Date.now() };
    if (extra.actions && extra.actions.length) msg.actions = extra.actions;
    if (extra.pending) msg.pending = extra.pending;
    if (extra.error) msg.error = true;
    chat.messages = Array.isArray(chat.messages) ? chat.messages : [];
    chat.messages.push(msg);
    if (chat.messages.length > 60) chat.messages = chat.messages.slice(-60);
    if (role === "user" && (!chat.title || chat.title === "New chat")) chat.title = truncate(text, 46) || "New chat";
    chat.at = Date.now();
    return msg;
  }

  function actionLabel(action) {
    const result = action && action.result != null ? String(action.result).replace(/\s+/g, " ").trim() : "";
    if (action && action.ok === false) return `${prettyTool(action.tool)} failed${result ? ` — ${truncate(result, 64)}` : ""}`;
    return result ? truncate(result, 88) : prettyTool(action && action.tool);
  }

  function messageNode(msg) {
    const row = document.createElement("div");
    row.className = `msg ${msg.role === "user" ? "user" : "assistant"}${msg.error ? " msg-error" : ""}`;
    if (msg.role === "user") {
      const body = document.createElement("div");
      body.className = "msg-body";
      const bubble = document.createElement("div");
      bubble.className = "msg-user-bubble";
      bubble.textContent = msg.text || "";
      const time = document.createElement("div");
      time.className = "msg-time";
      time.textContent = fmtTime(msg.at) || "";
      body.append(bubble, time);
      row.appendChild(body);
      return row;
    }
    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.setAttribute("aria-hidden", "true");
    const body = document.createElement("div");
    body.className = "msg-body";
    const text = document.createElement("div");
    text.className = "msg-text";
    text.innerHTML = markdownLite(msg.text || "");
    const time = document.createElement("div");
    time.className = "msg-time";
    time.textContent = fmtTime(msg.at) || "";
    body.append(text, time);
    if (Array.isArray(msg.actions) && msg.actions.length) {
      const acts = document.createElement("div");
      acts.className = "msg-actions";
      for (const a of msg.actions) {
        const chip = document.createElement("span");
        chip.className = `action-chip${a && a.ok === false ? " fail" : ""}`;
        chip.title = a && a.result != null ? String(a.result) : "";
        chip.innerHTML = `${icon(a && a.ok === false ? "close" : "check")}<span>${esc(actionLabel(a || {}))}</span>`;
        acts.appendChild(chip);
      }
      body.appendChild(acts);
    }
    if (msg.pending) {
      const card = document.createElement("div");
      card.className = "confirm-card";
      card.dataset.pendingId = msg.pending.id || "";
      card.innerHTML = `<div class="confirm-label">Confirmation required</div><div class="confirm-preview">${esc(msg.pending.preview || prettyTool(msg.pending.tool))}</div><div class="confirm-actions"><button class="btn primary tiny" type="button" data-confirm="yes">${icon("check")}Confirm</button><button class="btn ghost tiny" type="button" data-confirm="no">Cancel</button></div>`;
      const yes = $("[data-confirm='yes']", card);
      const no = $("[data-confirm='no']", card);
      yes.addEventListener("click", () => handleConfirm(msg.id, true));
      no.addEventListener("click", () => handleConfirm(msg.id, false));
      body.appendChild(card);
    }
    row.append(avatar, body);
    return row;
  }

  function scrollLog() {
    const log = $("#log");
    if (!log) return;
    requestAnimationFrame(() => { log.scrollTop = log.scrollHeight; });
  }

  function renderLog() {
    if (!state) return;
    const log = $("#log");
    const empty = $("#empty");
    const title = $("#chatTitle");
    if (!log || !empty) return;
    const chat = currentChat();
    const msgs = chat && Array.isArray(chat.messages) ? chat.messages : [];
    if (title) title.textContent = (chat && chat.title) || "New chat";
    log.innerHTML = "";
    if (!msgs.length) {
      log.hidden = true;
      empty.hidden = false;
      updateGreetings();
      return;
    }
    log.hidden = false;
    empty.hidden = true;
    for (const msg of msgs) log.appendChild(messageNode(msg));
    scrollLog();
  }

  function showThinking() {
    const log = $("#log");
    if (!log) return;
    const old = $(".thinking-row", log);
    if (old) old.remove();
    const row = document.createElement("div");
    row.className = "msg assistant thinking-row";
    row.innerHTML = `<div class="msg-avatar" aria-hidden="true"></div><div class="msg-body"><div class="thinking-bubble"><span class="thinking-dots"><i></i><i></i><i></i></span><span>Raphael is thinking…</span></div></div>`;
    log.appendChild(row);
    scrollLog();
    updateOrb();
  }

  function removeThinking() {
    const log = $("#log");
    if (!log) return;
    $$(".thinking-row", log).forEach((n) => n.remove());
  }

  function renderHistory() {
    const host = $("#historyList");
    if (!host || !state) return;
    const chats = [...(state.chats || [])].sort((a, b) => toMs(b.at) - toMs(a.at));
    if (!chats.length) { host.innerHTML = `<div class="history-empty">No saved chats.</div>`; return; }
    host.innerHTML = chats.map((c) => `<div class="history-item ${c.id === ui.chatId ? "on" : ""}"><button class="h-main" type="button" data-chat-open="${esc(c.id)}"><span class="h-title">${esc(c.title || "New chat")}</span><span class="h-date">${esc(timeAgo(c.at))}</span></button><button class="icon-btn xs" type="button" data-chat-del="${esc(c.id)}" aria-label="Delete chat">${icon("trash")}</button></div>`).join("");
  }

  function newChat() {
    if (ui.chatBusy) { toast("Busy", "Wait for the current reply."); return; }
    ui.chatId = null;
    try { localStorage.removeItem("raphael.chatId"); } catch (_) {}
    const history = $("#historyPanel");
    if (history) history.hidden = true;
    setView("chat");
    renderLog();
  }

  function openChat(id) {
    if (!state || !state.chats.some((c) => c.id === id)) return;
    if (ui.chatBusy) { toast("Busy", "Wait for the current reply."); return; }
    ui.chatId = id;
    try { localStorage.setItem("raphael.chatId", id); } catch (_) {}
    const history = $("#historyPanel");
    if (history) history.hidden = true;
    renderLog();
    renderHistory();
  }

  function deleteChat(id) {
    if (!state) return;
    const chat = state.chats.find((c) => c.id === id);
    if (!chat) return;
    if (!confirm(`Delete the chat “${chat.title || "New chat"}”?`)) return;
    state.chats = state.chats.filter((c) => c.id !== id);
    if (ui.chatId === id) {
      const sorted = [...state.chats].sort((a, b) => toMs(b.at) - toMs(a.at));
      ui.chatId = sorted.length ? sorted[0].id : null;
      try { if (ui.chatId) localStorage.setItem("raphael.chatId", ui.chatId); else localStorage.removeItem("raphael.chatId"); } catch (_) {}
      renderLog();
    }
    saveKeys(["chats"]);
    renderHistory();
  }

  function findPending(chat) {
    const msgs = chat && Array.isArray(chat.messages) ? chat.messages : [];
    for (let i = msgs.length - 1; i >= 0; i--) if (msgs[i].pending) return msgs[i];
    return null;
  }

  function quitAfterReply() {
    setTimeout(() => { try { window.close(); } catch (_) {} }, 350);
    setTimeout(() => {
      if ($("#quitOverlay")) return;
      const d = document.createElement("div");
      d.id = "quitOverlay";
      d.className = "quit-overlay";
      d.textContent = "Raphael has quit. You can close this window.";
      document.body.appendChild(d);
    }, 2200);
  }

  async function handleConfirm(msgId, approve) {
    if (!state) return;
    const chatId = ui.chatId;
    const chat = state.chats.find((c) => c.id === chatId);
    const msg = chat && (chat.messages || []).find((m) => m.id === msgId);
    if (!msg || !msg.pending) return;
    const pending = msg.pending;
    const card = Array.from(document.querySelectorAll(".confirm-card")).find((c) => c.dataset.pendingId === String(pending.id));
    const buttons = card ? Array.from(card.querySelectorAll("button")) : [];
    buttons.forEach((b) => { b.disabled = true; });
    await flushSaves();
    try {
      const res = await api("/api/confirm", { method: "POST", body: { id: pending.id, approve: !!approve } });
      if (res && res.state) applyState(res.state, { syncChat: false });
      const liveChat = state.chats.find((c) => c.id === chatId) || ensureChat();
      const liveMsg = (liveChat.messages || []).find((m) => m.id === msgId);
      if (liveMsg) {
        liveMsg.pending = null;
        if (res && res.action) liveMsg.actions = [...(liveMsg.actions || []), res.action];
      }
      const say = (res && res.say) || (approve ? "Done." : "Cancelled.");
      addMessageToChat(liveChat, "assistant", say);
      if (ui.chatId === liveChat.id) renderLog();
      saveKeys(["chats"]);
      renderHistory();
      if (shouldSpeakNow(false)) speak(say);
      if (res && res.action && res.action.tool === "quit_self" && res.action.ok !== false) quitAfterReply();
    } catch (err) {
      buttons.forEach((b) => { b.disabled = false; });
      toast("Couldn't finish that", err.message || "Try again.");
    }
  }

  function shouldSpeakNow(viaVoice) {
    if (!state) return false;
    const mode = state.settings.speakMode;
    return mode === "always" || (mode === "voiceOnly" && !!viaVoice);
  }

  function updateBusyUI() {
    const send = $("#sendBtn");
    if (send) send.disabled = ui.chatBusy;
    const composer = $("#composer");
    if (composer) composer.classList.toggle("busy", ui.chatBusy);
    updateOrb();
  }

  async function submitText(text, options = {}) {
    const cleaned = String(text == null ? "" : text).trim();
    if (!cleaned || !state) return;
    if (ui.chatBusy) { toast("Busy", "Raphael is still answering."); return; }
    if (manualActive) stopManualRec();
    if (ui.view !== "chat") setView("chat", { noFocus: true });
    const viaVoice = !!options.viaVoice;
    ui.voiceInput = viaVoice;
    const chat = ensureChat();
    const priorPending = findPending(chat);
    const yesNo = /^(yes|yeah|yep|sure|okay|ok|do it|go ahead|send it|confirm|no|nope|cancel|don't|stop)\b/i.test(cleaned);
    addMessageToChat(chat, "user", cleaned);
    ui.chatBusy = true;
    stopSpeaking();
    stopWake();
    updateBusyUI();
    renderLog();
    showThinking();
    try {
      saveKeys(["chats"]);
      await flushSaves();
      const messages = (chat.messages || []).filter((m) => (m.role === "user" || m.role === "assistant") && m.text).slice(-16).map((m) => ({ role: m.role, content: m.text }));
      const res = await api("/api/chat", { method: "POST", body: { messages, view: ui.view }, timeout: 150000 });
      removeThinking();
      if (res && res.state) applyState(res.state, { syncChat: false });
      let liveChat = state.chats.find((c) => c.id === chat.id);
      if (!liveChat) liveChat = ensureChat();
      if (priorPending && yesNo) {
        const pm = (liveChat.messages || []).find((m) => m.id === priorPending.id);
        if (pm) pm.pending = null;
      }
      const ok = !!res && res.ok !== false;
      let say = res && typeof res.say === "string" ? res.say.trim() : "";
      if (!say && res && res.error) say = String(res.error);
      if (!say) say = ok ? "Done." : "The request failed. Try again.";
      const extra = {};
      if (res && Array.isArray(res.actions) && res.actions.length) extra.actions = res.actions;
      if (res && res.pending) extra.pending = res.pending;
      if (!ok) extra.error = true;
      addMessageToChat(liveChat, "assistant", say, extra);
      if (ui.chatId === liveChat.id) renderLog();
      saveKeys(["chats"]);
      renderHistory();
      if (ok && shouldSpeakNow(viaVoice)) speak(say);
      if (ok && (extra.actions || []).some((a) => a && a.tool === "quit_self" && a.ok !== false)) quitAfterReply();
    } catch (err) {
      removeThinking();
      let liveChat = state.chats.find((c) => c.id === chat.id) || chat;
      addMessageToChat(liveChat, "assistant", "Could not reach raphLLM. Check the connection or test raphLLM in Settings → Advanced.", { error: true });
      if (ui.chatId === liveChat.id) renderLog();
      saveKeys(["chats"]);
      renderHistory();
    } finally {
      ui.chatBusy = false;
      updateBusyUI();
      updateOrb();
      scheduleWake(400);
      const input = $("#input");
      if (input && ui.view === "chat" && !manualActive) input.focus();
    }
  }

  const SpeechRecognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  const speechSynth = window.speechSynthesis || null;

  function speechSupportText() {
    if (IS_NATIVE) {
      if (speechSynth) return "Voice input isn't available in Raphael's window yet. Speech replies still use your system voices.";
      return "Voice input isn't available in Raphael's window yet. Type your message, or use your computer's dictation.";
    }
    if (!SpeechRecognitionCtor && !speechSynth) return "Voice needs Chrome or Edge.";
    if (SpeechRecognitionCtor && speechSynth) return "Voice input is ready. Speech uses your system voices.";
    if (speechSynth) return "Speech replies are ready. Voice input needs Chrome or Edge.";
    return "Voice input is ready. Speech replies need Chrome or Edge.";
  }

  function voiceUnavailableToast() {
    toast("Voice input isn't available", IS_NATIVE
      ? "Voice input isn't available in Raphael's window yet. Type your message, or use your computer's dictation."
      : "Open Raphael in Chrome or Edge to talk.");
  }

  function loadVoices() {
    if (!speechSynth) return;
    try { voices = speechSynth.getVoices() || []; } catch (_) { voices = []; }
    populateVoiceSelect();
  }

  function chooseVoice() {
    if (!voices.length) loadVoices();
    const wanted = state && state.settings.voiceName ? state.settings.voiceName : "";
    if (wanted) {
      const exact = voices.find((v) => v.name === wanted);
      if (exact) return exact;
    }
    const english = voices.filter((v) => /^en([-_]|$)/i.test(v.lang || ""));
    const pool = english.length ? english : voices;
    const preferred = pool.find((v) => /samantha|ava|aria|jenny|google us english|natural|enhanced|premium/i.test(v.name || ""));
    return preferred || pool[0] || null;
  }

  function plainSpeech(text) {
    return String(text || "")
      .replace(/\[([^\]]+)\]\((?:https?:\/\/)?[^)]+\)/g, "$1")
      .replace(/https?:\/\/\S+/g, "a link")
      .replace(/[`*_#>]/g, "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 700);
  }

  function setSpeakState(on) {
    const next = !!on;
    if (ui.speaking === next) {
      const btn = $("#stopSpeakBtn");
      if (btn) btn.hidden = !next;
      return;
    }
    ui.speaking = next;
    const btn = $("#stopSpeakBtn");
    if (btn) btn.hidden = !next;
    if (next) stopWake();
    updateOrb();
    if (!next && state) scheduleWake(350);
  }

  function speak(text, options = {}) {
    if (!speechSynth || !state) return;
    const mode = state.settings.speakMode;
    if (!options.force) {
      if (mode === "never") return;
      if (mode === "voiceOnly" && !ui.voiceInput) return;
    }
    const clean = plainSpeech(text);
    if (!clean) return;
    try { speechSynth.cancel(); } catch (_) {}
    const utter = new SpeechSynthesisUtterance(clean);
    const voice = chooseVoice();
    if (voice) { utter.voice = voice; utter.lang = voice.lang || "en-US"; } else utter.lang = "en-US";
    utter.rate = clamp(Number(state.settings.voiceRate) || 1, 0.5, 2);
    utter.pitch = clamp(Number(state.settings.voicePitch) || 1, 0, 2);
    speechUtterance = utter;
    utter.onstart = () => { if (speechUtterance === utter) setSpeakState(true); };
    utter.onend = () => { if (speechUtterance === utter) { speechUtterance = null; setSpeakState(false); } };
    utter.onerror = () => { if (speechUtterance === utter) { speechUtterance = null; setSpeakState(false); } };
    setSpeakState(true);
    try { speechSynth.speak(utter); } catch (_) { speechUtterance = null; setSpeakState(false); }
  }

  function stopSpeaking() {
    if (speechSynth) { try { speechSynth.cancel(); } catch (_) {} }
    speechUtterance = null;
    if (ui.speaking) setSpeakState(false);
  }

  function playChime(kind = "soft", force = false) {
    if (!force && state && state.settings.chimes === false) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const notes = kind === "focus" ? [523.25, 659.25, 783.99] : kind === "reminder" ? [587.33, 783.99] : [659.25, 880];
      const now = audioCtx.currentTime + 0.03;
      notes.forEach((freq, i) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "sine";
        osc.frequency.value = freq;
        const t0 = now + i * 0.13;
        gain.gain.setValueAtTime(0, t0);
        gain.gain.linearRampToValueAtTime(0.14, t0 + 0.025);
        gain.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.95);
        osc.connect(gain).connect(audioCtx.destination);
        osc.start(t0);
        osc.stop(t0 + 1.0);
      });
    } catch (_) {}
  }

  function notify(title, body) {
    if (!("Notification" in window) || Notification.permission !== "granted") return;
    try { new Notification(title, { body, silent: true }); } catch (_) {}
  }

  function updateNotifyState() {
    const el = $("#notifyState");
    if (!el) return;
    if (!("Notification" in window)) { el.textContent = "Not supported in this browser"; return; }
    const p = Notification.permission;
    el.textContent = p === "granted" ? "Notifications are on" : p === "denied" ? "Blocked in browser settings" : "Not enabled yet";
  }

  async function askNotify() {
    if (!("Notification" in window)) { toast("Notifications aren't available", "This browser doesn't support them."); return; }
    try {
      const p = await Notification.requestPermission();
      updateNotifyState();
      if (p === "granted") toast("Notifications enabled", "Raphael shows a notification when something is due.");
      else if (p === "denied") toast("Notifications blocked", "You can allow them in your browser's site settings.");
    } catch (_) {}
  }

  function updateOrb() {
    let mode = "idle", label = "Idle";
    if (ui.speaking) { mode = "speaking"; label = "Speaking"; }
    else if (ui.chatBusy) { mode = "thinking"; label = "Thinking"; }
    else if (ui.listening) { mode = "listening"; label = "Listening"; }
    if (orb) orb.setState(mode);
    if (aura) aura.setState(mode);
    const status = $("#orbStatus");
    if (status) status.textContent = label;
  }

  function setListening(on, text) {
    ui.listening = !!on;
    const bar = $("#listenBar");
    if (bar) bar.hidden = !on;
    const label = $("#listenText");
    if (label && text) label.textContent = text;
    const mic = $("#micBtn");
    if (mic) mic.classList.toggle("listening", !!on);
    updateOrb();
  }

  function wakeRegex() {
    const custom = String((state && state.settings.wakeWord) || "raphael").trim().toLowerCase().replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const core = custom === "raphael" ? "raph(?:a|ae)?el" : `(?:${custom}|raph(?:a|ae)?el)`;
    return new RegExp(`(?:^|\\b)(?:hey\\s+|ok(?:ay)?\\s+)?(${core})\\b[\\s,.:;!?-]*(.*)$`, "i");
  }

  function abortWakeRec() {
    clearTimeout(wakeRetry);
    wakeRetry = null;
    if (wakeRec) {
      const rec = wakeRec;
      wakeRec = null;
      rec.onend = null;
      rec.onresult = null;
      rec.onerror = null;
      try { rec.abort(); } catch (_) {}
    }
    wakeActive = false;
  }

  function stopWake() {
    abortWakeRec();
    clearTimeout(wakeTimer);
    wakeTimer = null;
    wakeArmed = false;
    if (!manualActive && ui.listening) setListening(false);
  }

  function scheduleWake(delay = 350) {
    clearTimeout(wakeRetry);
    wakeRetry = null;
    if (!state || !state.settings.handsFree || !SpeechRecognitionCtor) return;
    if (manualActive || wakeActive || wakeHold || ui.chatBusy || ui.speaking || document.hidden || overlayOpen()) return;
    wakeRetry = setTimeout(startWake, delay);
  }

  function handleWakePhrase(text) {
    if (!state || !state.settings.handsFree) return;
    const clean = String(text || "").replace(/\s+/g, " ").trim();
    if (!clean) return;
    if (wakeArmed) {
      const m = clean.match(wakeRegex());
      const phrase = m ? String(m[2] || "").trim() : clean;
      if (phrase.length < 2) return;
      wakeArmed = false;
      clearTimeout(wakeTimer);
      wakeHold = true;
      abortWakeRec();
      setListening(false);
      submitText(phrase, { viaVoice: true }).finally(() => { wakeHold = false; scheduleWake(500); });
      return;
    }
    const m = clean.match(wakeRegex());
    if (!m) return;
    const tail = String(m[2] || "").trim();
    if (tail.length >= 2) {
      wakeHold = true;
      abortWakeRec();
      clearTimeout(wakeTimer);
      wakeArmed = false;
      setListening(false);
      submitText(tail, { viaVoice: true }).finally(() => { wakeHold = false; scheduleWake(500); });
      return;
    }
    wakeArmed = true;
    setListening(true, "Listening…");
    clearTimeout(wakeTimer);
    wakeTimer = setTimeout(() => {
      if (!wakeArmed) return;
      wakeArmed = false;
      if (!manualActive) setListening(false);
      updateOrb();
    }, 8000);
  }

  function startWake() {
    if (!state || !state.settings.handsFree || !SpeechRecognitionCtor) return;
    if (manualActive || wakeActive || wakeHold || ui.chatBusy || ui.speaking || document.hidden || overlayOpen()) return;
    let rec;
    try { rec = new SpeechRecognitionCtor(); } catch (_) { return; }
    wakeRec = rec;
    wakeActive = true;
    rec.lang = "en-US";
    rec.continuous = false;
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (event) => {
      let text = "";
      try { for (let i = 0; i < event.results.length; i++) text += " " + (event.results[i][0] ? event.results[i][0].transcript : ""); } catch (_) {}
      handleWakePhrase(text);
    };
    rec.onerror = (event) => {
      const err = event && event.error;
      if (err === "not-allowed" || err === "service-not-allowed") {
        if (state) state.settings.handsFree = false;
        const box = $("#setHandsFree");
        if (box) box.checked = false;
        toast("Hands-free paused", "Microphone permission is blocked. Allow it in the browser, then turn hands-free on again.");
      }
    };
    rec.onend = () => {
      if (wakeRec === rec) wakeRec = null;
      wakeActive = false;
      if (!wakeHold && !ui.chatBusy && !ui.speaking && !manualActive) scheduleWake(320);
    };
    try { rec.start(); } catch (_) { wakeRec = null; wakeActive = false; scheduleWake(1200); }
  }

  function syncVoiceWake() {
    if (!state) return;
    if (state.settings.handsFree && SpeechRecognitionCtor) scheduleWake(250);
    else stopWake();
  }

  function startManualRec() {
    if (!SpeechRecognitionCtor) { voiceUnavailableToast(); return; }
    let rec;
    try { rec = new SpeechRecognitionCtor(); } catch (_) { toast("Voice input didn't start", "Try again."); return; }
    manualCancelRequested = false;
    manualRec = rec;
    manualActive = true;
    let finalText = "", interimText = "";
    setListening(true, "Listening…");
    rec.lang = "en-US";
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.onresult = (event) => {
      let fin = "", inter = "";
      try {
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const r = event.results[i];
          if (!r[0]) continue;
          if (r.isFinal) fin += r[0].transcript;
          else inter += r[0].transcript;
        }
      } catch (_) {}
      if (fin) finalText += fin;
      interimText = inter;
      setListening(true, (finalText || interimText || "Listening…").trim());
    };
    rec.onerror = (event) => {
      const err = event && event.error;
      if (err === "aborted") return;
      if (err === "not-allowed" || err === "service-not-allowed") toast("Microphone is blocked", "Allow microphone access for Raphael in your browser settings.");
      else if (err === "no-speech") toast("No speech detected", "Try again.");
      else toast("Voice input stopped", err || "Try again.");
    };
    rec.onend = () => {
      if (manualCancelRequested) { manualCancelRequested = false; if (manualRec === rec) manualRec = null; return; }
      if (manualRec === rec) manualRec = null;
      manualActive = false;
      const said = (finalText || interimText || "").trim();
      setListening(false);
      updateOrb();
      if (said && !ui.chatBusy) submitText(said, { viaVoice: true });
      else scheduleWake(320);
    };
    try { rec.start(); } catch (_) {
      manualActive = false;
      manualRec = null;
      setListening(false);
      toast("Voice input didn't start", "Try again.");
      scheduleWake(320);
    }
  }

  function stopManualRec() {
    if (!manualActive && !manualRec) return;
    manualCancelRequested = true;
    const rec = manualRec;
    manualRec = null;
    manualActive = false;
    if (rec) { try { rec.abort(); } catch (_) {} }
    setListening(false);
    updateOrb();
    scheduleWake(350);
  }

  function toggleManualMic() {
    if (ui.chatBusy) { toast("Busy", "Wait for the current reply."); return; }
    if (!SpeechRecognitionCtor) { voiceUnavailableToast(); return; }
    if (manualActive) { stopManualRec(); return; }
    if (ui.speaking) stopSpeaking();
    stopWake();
    startManualRec();
  }

  function tick() {
    if (!state) return;
    const now = Date.now();
    const due = (state.timers || []).filter((t) => { const end = toMs(t.endsAt); return end && end <= now; });
    if (due.length) {
      state.timers = (state.timers || []).filter((t) => { const end = toMs(t.endsAt); return !(end && end <= now); });
      for (const t of due) {
        const isReminder = t.kind === "reminder";
        const text = isReminder ? (t.what || t.label || "Reminder") : `${t.label || "Timer"} finished`;
        playChime("reminder");
        toast(isReminder ? "Reminder" : "Timer", text, "focus");
        notify(isReminder ? "Raphael reminder" : "Timer done", text);
        if (state.settings.speakMode === "always") speak(text, { force: true });
      }
      saveKeys(["timers"]);
      renderCore();
    }
    tickFocus();
    const minute = new Date().getMinutes();
    if (minute !== minuteMark) {
      minuteMark = minute;
      updateGreetings();
      renderCore();
    }
  }

  const VIEW_META = {
    chat: ["Chat", "chat"], today: ["Today", "today"], focus: ["Focus", "focus"], habits: ["Habits", "habits"],
    journal: ["Journal", "journal"], schedule: ["Schedule", "schedule"], notes: ["Notes", "notes"], memory: ["Memory", "memory"]
  };

  function updateBrainUI() {
    const chip = $("#brainChip");
    if (chip) {
      chip.dataset.state = ui.brain.ok ? "ok" : "bad";
      chip.title = ui.brain.detail || (ui.brain.ok ? "raphLLM is ready." : "raphLLM is not answering.");
    }
    const label = $("#brainLabel");
    if (label) label.textContent = MODEL_LABEL;
    renderCore();
  }

  async function refreshBrainStatus(showDetail = false) {
    const mode = state && state.settings ? state.settings.brainMode : "online";
    try {
      const res = await api(showDetail ? "/api/brain/status?deep=1" : "/api/brain/status", { timeout: showDetail ? 60000 : 10000 });
      ui.brain = {
        ok: !!(res && res.ok),
        mode: (res && res.mode) || mode,
        label: (res && res.label) || MODEL_LABEL,
        detail: (res && res.detail) || ""
      };
    } catch (err) {
      ui.brain = { ok: false, mode, label: MODEL_LABEL, detail: err.message || "raphLLM is not answering." };
    }
    updateBrainUI();
    if (showDetail) {
      const out = $("#brainTestOut");
      if (out) out.textContent = ui.brain.ok ? `Connected — ${ui.brain.detail || "raphLLM 2.0 is ready."}` : (ui.brain.detail || "Couldn't reach raphLLM.");
    }
  }

  function scheduleBrainRefresh() {
    clearTimeout(brainTimer);
    const sub = $("#coreSub");
    if (sub) sub.textContent = `${state && state.settings.brainMode === "local" ? "local" : "online"} · checking…`;
    brainTimer = setTimeout(() => refreshBrainStatus(false), 900);
  }

  async function checkUpdates() {
    const btn = $("#updateBtn");
    const out = $("#updateOut");
    if (!out) return;
    if (btn) btn.disabled = true;
    out.textContent = "Checking…";
    try {
      const res = await api("/api/update", { timeout: 15000 });
      if (res.ok === false) { out.textContent = res.error || "Couldn't check for updates."; return; }
      if (res.newer) {
        const latest = esc(res.latest || "new");
        const link = /^https?:\/\//i.test(res.link || "") ? res.link : "";
        const canInstall = !!res.canInstall && !!res.file;
        out.innerHTML = `Version ${latest} is ready. ` +
          (canInstall ? `<button class="btn primary tiny" id="updateInstallBtn" type="button"><svg class="ico"><use href="#i-download"/></svg>Download and install</button> ` : "") +
          (link ? `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer">Open download ${icon("arrow")}</a>` : "") +
          (res.notes ? `<div class="hint">${esc(res.notes)}</div>` : "");
        const installBtn = $("#updateInstallBtn");
        if (installBtn) installBtn.addEventListener("click", () => installUpdate(res.latest || "", installBtn, out));
      } else {
        out.textContent = `You have the newest version (${res.current || VERSION}).`;
      }
    } catch (err) {
      out.textContent = err.message || "Couldn't check for updates.";
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function installUpdate(latest, btn, out) {
    if (btn) btn.disabled = true;
    out.textContent = `Downloading Raphael ${latest}…`;
    try {
      const res = await api("/api/update/install", { method: "POST", body: {}, timeout: 300000 });
      if (!res || res.ok === false) throw new Error((res && (res.error || res.say)) || "The update did not finish.");
      out.textContent = res.say || `Raphael ${latest} is installing. It will reopen on its own.`;
    } catch (err) {
      out.textContent = err.message || "The update did not finish.";
      if (btn) btn.disabled = false;
    }
  }

  async function runBackup() {
    const out = $("#dataOut");
    try {
      const res = await api("/api/backup", { timeout: 15000 });
      if (!res || !res.backup) throw new Error("No backup data came back.");
      const blob = new Blob([JSON.stringify(res.backup, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `raphael-backup-${dayKey()}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      if (out) out.textContent = "Backup saved.";
    } catch (err) {
      if (out) out.textContent = err.message || "Couldn't save a backup.";
    }
  }

  async function restoreFromFile(file) {
    const out = $("#dataOut");
    if (!file) return;
    try {
      const raw = await file.text();
      const data = JSON.parse(raw);
      const backup = data && data.backup && typeof data.backup === "object" ? data.backup : data;
      if (!backup || typeof backup !== "object") throw new Error("That file is not a Raphael backup.");
      if (!confirm("Restore this backup? It will replace your notes, days, memory and settings.")) return;
      const res = await api("/api/restore", { method: "POST", body: { backup }, timeout: 30000 });
      if (res && res.state) applyState(res.state);
      renderAll();
      setView(VIEWS.includes(ui.view) ? ui.view : "chat", { rotateQuote: false, noFocus: true });
      if (out) out.textContent = "Backup restored.";
      toast("Backup restored", "Data replaced.");
    } catch (err) {
      if (out) out.textContent = err.message || "Couldn't restore that backup.";
      toast("Restore didn't finish", err.message || "Check that the file is a Raphael backup.");
    }
  }

  function clearChatHistory() {
    if (!state) return;
    if (!confirm("Clear all saved chats? Your notes and memory stay put.")) return;
    state.chats = [];
    ui.chatId = null;
    try { localStorage.removeItem("raphael.chatId"); } catch (_) {}
    saveKeys(["chats"]);
    renderLog();
    renderHistory();
    const out = $("#dataOut");
    if (out) out.textContent = "Chat history cleared.";
    toast("Chat history cleared");
  }

  async function resetRaphael() {
    if (!confirm("Reset Raphael to defaults? Notes, memory, habits, journal entries and settings on this computer will be removed.")) return;
    try {
      const res = await api("/api/reset", { method: "POST", body: { confirm: true } });
      if (res && res.state) applyState(res.state);
      stopWake();
      stopSpeaking();
      ui.chatId = null;
      try { localStorage.removeItem("raphael.chatId"); } catch (_) {}
      renderAll();
      setView("chat", { rotateQuote: false });
      closeSettings();
      toast("Reset complete", "Raphael is back to defaults.");
    } catch (err) {
      toast("Reset didn't finish", err.message || "Try again.");
    }
  }

  async function saveGmail() {
    const emailEl = $("#gmailEmail");
    const passEl = $("#gmailPass");
    const out = $("#gmailOut");
    const email = emailEl ? emailEl.value.trim() : "";
    const pass = passEl ? passEl.value : "";
    if (!email) { toast("Add a Gmail address first", "Your address is needed to sign in."); if (emailEl) emailEl.focus(); return; }
    const btn = $("#gmailSave");
    if (btn) btn.disabled = true;
    try {
      const body = pass ? { email, appPassword: pass } : { email };
      const res = await api("/api/gmail", { method: "POST", body });
      ui.settingsDirty.delete("gmailEmail");
      if (passEl) passEl.value = "";
      if (res && res.state) applyState(res.state);
      if (out) out.textContent = pass ? "Saved. Run the connection test to verify." : "Email saved. The saved app password was kept.";
    } catch (err) {
      if (out) out.textContent = err.message || "Couldn't save Gmail details.";
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function testGmail() {
    const out = $("#gmailOut");
    const btn = $("#gmailTest");
    if (btn) btn.disabled = true;
    if (out) out.textContent = "Testing the connection…";
    try {
      const res = await api("/api/gmail/test", { method: "POST", body: {}, timeout: 25000 });
      if (out) out.textContent = (res && res.detail) || (res && res.ok ? "Connected." : "Couldn't connect.");
    } catch (err) {
      if (out) out.textContent = err.message || "Couldn't connect to Gmail.";
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function clearGmail() {
    if (!confirm("Forget the saved Gmail login on this computer?")) return;
    const out = $("#gmailOut");
    try {
      const res = await api("/api/gmail", { method: "POST", body: { clear: true } });
      ui.settingsDirty.delete("gmailEmail");
      const passEl = $("#gmailPass");
      if (passEl) passEl.value = "";
      if (res && res.state) applyState(res.state);
      if (out) out.textContent = "Gmail login cleared.";
    } catch (err) {
      if (out) out.textContent = err.message || "Couldn't clear Gmail details.";
    }
  }

  function devLockVisible() {
    const lock = $("#devLock");
    return !!(lock && !lock.hidden);
  }

  function hideDevLock() {
    const lock = $("#devLock");
    if (lock) lock.hidden = true;
  }

  function relockDev() {
    devUnlocked = false;
    const tab = $('.stab[data-stab="advanced"]');
    if (tab) tab.hidden = true;
  }

  function switchSettingsTab(tab) {
    let target = $(`.stab[data-stab="${tab}"]`) ? tab : "general";
    if (target === "advanced" && !devUnlocked) target = "general";
    if (target !== "advanced" && devUnlocked) relockDev();
    $$(".stab").forEach((b) => { const on = b.dataset.stab === target; b.classList.toggle("on", on); b.setAttribute("aria-selected", on ? "true" : "false"); });
    $$(".stab-panel").forEach((p) => p.classList.toggle("on", p.dataset.panel === target));
    if (target === "look") updateThemeCards();
    if (target === "general") { updateNotifyState(); renderDeviceInfo(); }
    if (target === "voice") loadVoices();
  }

  function openSettings(tab = "general") {
    closePalette();
    const overlay = $("#settings");
    if (!overlay) return;
    if (tab === "advanced" && !devUnlocked) tab = "general";
    overlay.hidden = false;
    ui.settingsOpen = true;
    hideDevLock();
    switchSettingsTab(tab);
    syncSettingsForm();
    loadVoices();
    loadSystem();
    updateNotifyState();
    renderDeviceInfo();
    stopWake();
    setTimeout(() => { if (ui.settingsOpen) { const first = $(".stab.on"); if (first) first.focus(); } }, 40);
  }

  function closeSettings() {
    const overlay = $("#settings");
    if (!overlay || overlay.hidden) return;
    overlay.hidden = true;
    ui.settingsOpen = false;
    hideDevLock();
    relockDev();
    scheduleWake(300);
    const btn = $("#settingsBtn");
    if (btn) btn.focus();
  }

  function showDevLock() {
    if (!$("#settings")) return;
    if (!devUnlocked) openSettings("general");
    const pass = $("#devPass");
    const msg = $("#devMsg");
    if (pass) pass.value = "";
    if (msg) msg.textContent = "Enter the password.";
    const lock = $("#devLock");
    if (lock) lock.hidden = false;
    setTimeout(() => { const p = $("#devPass"); if (p && devLockVisible()) p.focus(); }, 40);
  }

  function unlockDev() {
    const pass = $("#devPass");
    const msg = $("#devMsg");
    if (!pass) return;
    if (pass.value.trim() !== DEV_PASSWORD) {
      if (msg) msg.textContent = "Wrong password.";
      pass.value = "";
      pass.focus();
      return;
    }
    devUnlocked = true;
    const tab = $('.stab[data-stab="advanced"]');
    if (tab) tab.hidden = false;
    hideDevLock();
    switchSettingsTab("advanced");
  }

  function devTap() {
    clearTimeout(devTapTimer);
    devTapTimer = setTimeout(() => { devTaps = 0; }, 1400);
    devTaps += 1;
    if (devTaps < 7) return;
    devTaps = 0;
    clearTimeout(devTapTimer);
    if (devUnlocked) switchSettingsTab("advanced");
    else showDevLock();
  }

  function handleSetting(el) {
    if (!state || !el || !el.id) return;
    const cfg = SETTING_FIELDS[el.id];
    if (!cfg) return;
    let value = cfg.type === "check" ? !!el.checked : cfg.type === "range" ? Number(el.value) : el.value;
    if (cfg.key === "handsFree" && value && !SpeechRecognitionCtor) {
      el.checked = false;
      state.settings.handsFree = false;
      toast("Voice input isn't available", IS_NATIVE
        ? "Hands-free needs microphone speech input, which Raphael's window doesn't have yet. You can still chat by typing."
        : "Open Raphael in Chrome or Edge to use hands-free.");
      queueSetting("handsFree", false);
      return;
    }
    state.settings[cfg.key] = value;
    ui.settingsDirty.add(cfg.key);
    if (cfg.out) { const o = $(cfg.out); if (o) o.textContent = cfg.fmt ? cfg.fmt(value) : value; }
    if (cfg.key === "animated") {
      document.body.classList.toggle("no-anim", !value);
      if (orb) orb.setAnimated(!!value);
      if (aura) aura.setAnimated(!!value);
    } else if (cfg.key === "userName") {
      updateGreetings();
      renderCore();
    } else if (cfg.key === "homeCity") {
      ui.weather = null;
      ui.weatherError = "";
      ui.weatherErrorAt = 0;
      renderCore();
      if (ui.view === "today") {
        renderWeatherCard();
        const wc = $("#weatherCard");
        const city = String(value || "").trim();
        if (wc && city) wc.innerHTML = `<div class="weather-empty"><div><h2>${esc(city)}</h2><p>Press Enter or click away to check the sky.</p></div></div>`;
      }
    } else if (cfg.key === "units") {
      ui.weather = null;
      ui.weatherError = "";
      ui.weatherErrorAt = 0;
      if (ui.view === "today") { renderToday(); loadWeather(true); }
      renderCore();
    } else if (cfg.key === "handsFree") {
      if (value) {
        toast("Hands-free enabled", `Say “${state.settings.wakeWord || "raphael"}” to start a request.`);
        scheduleWake(200);
      } else stopWake();
    } else if (cfg.key === "chimes" && value) {
      playChime("soft", true);
    } else if (["brainMode", "hostedUrl", "hostedModel", "ollamaUrl", "localModel"].includes(cfg.key)) {
      scheduleBrainRefresh();
    }
    queueSetting(cfg.key, value, 420);
  }

  function bindSettingFields() {
    if (settingsBound) return;
    settingsBound = true;
    for (const [id, cfg] of Object.entries(SETTING_FIELDS)) {
      const el = document.getElementById(id);
      if (!el) continue;
      const ev = cfg.type === "check" || cfg.type === "select" ? "change" : "input";
      el.addEventListener(ev, () => handleSetting(el));
    }
    const ge = $("#gmailEmail");
    if (ge) ge.addEventListener("input", () => ui.settingsDirty.add("gmailEmail"));
    const city = $("#setCity");
    if (city) city.addEventListener("change", () => {
      if (!state) return;
      ui.weather = null;
      ui.weatherError = "";
      ui.weatherErrorAt = 0;
      if (ui.view === "today") renderToday();
      if (String(state.settings.homeCity || "").trim()) loadWeather(true);
    });
  }

  function buildPaletteCommands() {
    const cmds = [];
    for (const view of VIEWS) {
      const [label, iconName] = VIEW_META[view];
      cmds.push({ icon: iconName, group: "Go", title: `Go to ${label}`, run: () => setView(view) });
    }
    cmds.push({ icon: "plus", group: "Chat", title: "New chat", run: () => newChat() });
    cmds.push({ icon: "notes", group: "Create", title: "New note", run: () => { setView("notes"); setTimeout(() => { const el = $("#noteText"); if (el) el.focus(); }, 80); } });
    cmds.push({ icon: "journal", group: "Create", title: "Write in journal", run: () => { setView("journal"); setTimeout(() => { const el = $("#journalText"); if (el) el.focus(); }, 80); } });
    cmds.push({ icon: "focus", group: "Start", title: "Start a 25 minute focus session", run: () => { setView("focus"); if (!(state && state.focus && state.focus.active)) { ui.presetMin = 25; focusToggle(); } } });
    cmds.push({ icon: "mic", group: "Voice", title: state && state.settings.handsFree ? "Turn hands-free off" : "Turn hands-free on", run: () => { const el = $("#setHandsFree"); if (el) { el.checked = !el.checked; handleSetting(el); } } });
    cmds.push({ icon: "stop", group: "Voice", title: "Stop speaking", run: () => stopSpeaking() });
    cmds.push({ icon: "settings", group: "App", title: "Open Settings", run: () => openSettings("general") });
    for (const t of THEMES) cmds.push({ icon: "spark", group: "Theme", title: `Theme: ${t.name}`, run: () => selectTheme(t.id) });
    return cmds;
  }

  function openPalette() {
    if (ui.settingsOpen) closeSettings();
    const overlay = $("#palette");
    const input = $("#paletteInput");
    if (!overlay || !input) return;
    overlay.hidden = false;
    input.value = "";
    ui.paletteIndex = 0;
    stopWake();
    renderPalette();
    setTimeout(() => input.focus(), 30);
  }

  function closePalette() {
    const overlay = $("#palette");
    if (!overlay || overlay.hidden) return;
    overlay.hidden = true;
    scheduleWake(300);
  }

  function renderPalette() {
    const input = $("#paletteInput");
    const host = $("#paletteList");
    if (!input || !host) return;
    const q = input.value.trim();
    const ql = q.toLowerCase();
    let items = buildPaletteCommands();
    if (q) {
      items = items.filter((it) => it.title.toLowerCase().includes(ql) || it.group.toLowerCase().includes(ql));
      items.unshift({ icon: "spark", group: "Ask", title: `Ask Raphael: “${q}”`, run: () => { setView("chat"); submitText(q); } });
    }
    ui.paletteItems = items.slice(0, 40);
    ui.paletteIndex = clamp(ui.paletteIndex, 0, Math.max(0, ui.paletteItems.length - 1));
    if (!ui.paletteItems.length) {
      host.innerHTML = `<div class="palette-empty">No commands match. Type a question and press Enter to ask Raphael.</div>`;
      return;
    }
    host.innerHTML = ui.paletteItems.map((it, i) => `<div class="palette-item ${i === ui.paletteIndex ? "sel" : ""}" role="option" data-idx="${i}" aria-selected="${i === ui.paletteIndex ? "true" : "false"}"><span class="p-ico">${icon(it.icon)}</span><span class="p-title">${esc(it.title)}</span><span class="p-group">${esc(it.group)}</span></div>`).join("");
    const sel = host.querySelector(".palette-item.sel");
    if (sel && sel.scrollIntoView) sel.scrollIntoView({ block: "nearest" });
  }

  function movePalette(delta) {
    if (!ui.paletteItems.length) return;
    ui.paletteIndex = (ui.paletteIndex + delta + ui.paletteItems.length) % ui.paletteItems.length;
    renderPalette();
  }

  function runPaletteItem(index) {
    const item = ui.paletteItems[index];
    if (!item) return;
    closePalette();
    item.run();
  }

  function overlayOpen() {
    const p = $("#palette");
    const s = $("#settings");
    return !!((p && !p.hidden) || (s && !s.hidden));
  }

  function autoGrow(el) {
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(150, Math.max(36, el.scrollHeight)) + "px";
  }

  async function toggleFullscreen() {
    try {
      if (!document.fullscreenElement) await document.documentElement.requestFullscreen();
      else await document.exitFullscreen();
    } catch (_) { toast("Full screen isn't available", "Your browser refused the request."); }
  }

  function handleGlobalKeys(e) {
    if (e.key === "Escape") {
      if (devLockVisible()) return;
      const palette = $("#palette");
      const settings = $("#settings");
      const history = $("#historyPanel");
      if (palette && !palette.hidden) { closePalette(); return; }
      if (settings && !settings.hidden) { closeSettings(); return; }
      if (history && !history.hidden) { history.hidden = true; return; }
      if (ui.speaking) { stopSpeaking(); return; }
      if (manualActive) { stopManualRec(); return; }
      return;
    }
    const mod = e.metaKey || e.ctrlKey;
    if (mod && !e.altKey && e.key.toLowerCase() === "k") {
      e.preventDefault();
      const p = $("#palette");
      if (p && !p.hidden) { closePalette(); return; }
      openPalette();
      return;
    }
    if (mod && e.shiftKey && e.key.toLowerCase() === "o") { e.preventDefault(); newChat(); return; }
    if (mod && !e.shiftKey && e.key === "/") { e.preventDefault(); if (!ui.chatBusy) { setView("chat"); const i = $("#input"); if (i) i.focus(); } return; }
    if (e.altKey && !mod && /^[1-8]$/.test(e.key)) { e.preventDefault(); setView(VIEWS[Number(e.key) - 1]); }
  }

  function initAura() {
    const canvas = $("#aura");
    if (!canvas || !window.RaphaelAura) return;
    aura = new window.RaphaelAura(canvas);
  }

  function initOrb() {
    const canvas = $("#orb");
    if (!canvas || !window.RaphaelOrb) return;
    orb = new window.RaphaelOrb(canvas);
    canvas.addEventListener("click", toggleManualMic);
  }

  function bindEvents() {
    $("#nav")?.addEventListener("click", (e) => { const b = e.target.closest(".nav-btn[data-view]"); if (b) setView(b.dataset.view); });
    $("#brandBtn")?.addEventListener("click", () => { setView("chat"); devTap(); });
    $("#paletteBtn")?.addEventListener("click", openPalette);
    $("#settingsBtn")?.addEventListener("click", () => openSettings("general"));
    $("#brainChip")?.addEventListener("click", () => showDevLock());
    $("#fsBtn")?.addEventListener("click", toggleFullscreen);
    $("#chatHistoryBtn")?.addEventListener("click", (e) => { e.stopPropagation(); const hp = $("#historyPanel"); if (!hp) return; hp.hidden = !hp.hidden; if (!hp.hidden) renderHistory(); });
    $("#historyClose")?.addEventListener("click", () => { const hp = $("#historyPanel"); if (hp) hp.hidden = true; });
    $("#newChatBtn")?.addEventListener("click", newChat);
    $("#historyList")?.addEventListener("click", (e) => {
      const del = e.target.closest("[data-chat-del]");
      if (del) { e.stopPropagation(); deleteChat(del.dataset.chatDel); return; }
      const open = e.target.closest("[data-chat-open]");
      if (open) openChat(open.dataset.chatOpen);
    });
    $("#chips")?.addEventListener("click", (e) => { const b = e.target.closest("[data-send]"); if (b) submitText(b.dataset.send); });
    $("#composer")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#input");
      if (!input) return;
      const value = input.value;
      if (!value.trim()) return;
      input.value = "";
      autoGrow(input);
      submitText(value);
    });
    $("#input")?.addEventListener("input", (e) => autoGrow(e.target));
    $("#input")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); const form = $("#composer"); if (form) form.requestSubmit(); }
    });
    $("#micBtn")?.addEventListener("click", toggleManualMic);
    $("#stopSpeakBtn")?.addEventListener("click", stopSpeaking);
    $("#listenCancel")?.addEventListener("click", () => {
      if (manualActive) stopManualRec();
      else { wakeArmed = false; clearTimeout(wakeTimer); setListening(false); updateOrb(); }
    });

    document.addEventListener("click", (e) => {
      const jump = e.target.closest("[data-jump]");
      if (!jump) return;
      const target = jump.dataset.jump;
      if (target === "chat") { setView("chat"); setTimeout(() => { const i = $("#input"); if (i) i.focus(); }, 70); }
      else if (target === "notes") { setView("notes"); setTimeout(() => { const n = $("#noteText"); if (n) n.focus(); }, 70); }
      else setView(target);
    });

    $("#weatherCard")?.addEventListener("click", (e) => {
      if (e.target.closest("#weatherCityBtn")) { openSettings("general"); setTimeout(() => { const c = $("#setCity"); if (c) c.focus(); }, 90); }
      else if (e.target.closest("#weatherRetry")) loadWeather(true);
    });
    $("#todayHabits")?.addEventListener("click", (e) => { const b = e.target.closest("[data-today-habit]"); if (b) toggleHabit(b.dataset.todayHabit); });
    $("#todayAsk")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#todayInput");
      if (!input) return;
      const value = input.value.trim();
      if (!value) return;
      input.value = "";
      setView("chat", { noFocus: true });
      submitText(value);
    });

    $$(".focus-presets [data-min]").forEach((b) => b.addEventListener("click", () => selectFocusPreset(Number(b.dataset.min))));
    $("#focusToggle")?.addEventListener("click", focusToggle);
    $("#focusReset")?.addEventListener("click", focusReset);
    $("#focusClear")?.addEventListener("click", clearFocusCount);

    $("#addHabit")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#habitName");
      if (!input) return;
      if (addHabit(input.value)) { input.value = ""; toast("Habit added"); }
      else input.focus();
    });
    $("#habitList")?.addEventListener("click", (e) => {
      const c = e.target.closest("[data-habit-check]");
      if (c) { toggleHabit(c.dataset.habitCheck); return; }
      const d = e.target.closest("[data-habit-del]");
      if (d) deleteHabit(d.dataset.habitDel);
    });

    $("#moodRow")?.addEventListener("click", (e) => { const b = e.target.closest(".mood-btn[data-mood]"); if (b) setJournalMood(b.dataset.mood); });
    $("#saveJournal")?.addEventListener("click", saveJournalEntry);
    $("#journalList")?.addEventListener("click", (e) => { const d = e.target.closest("[data-journal-del]"); if (d) deleteJournalEntry(d.dataset.journalDel); });

    $("#addSchedule")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const t = $("#schTitle"), w = $("#schWhen");
      if (!t || !w) return;
      if (addScheduleEntry(t.value, w.value)) { t.value = ""; w.value = ""; toast("Added to schedule"); t.focus(); }
    });
    $("#schList")?.addEventListener("click", (e) => {
      const t = e.target.closest("[data-sch-toggle]");
      if (t) { toggleSchedule(t.dataset.schToggle); return; }
      const d = e.target.closest("[data-sch-del]");
      if (d) deleteSchedule(d.dataset.schDel);
    });

    $("#addNote")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#noteText");
      if (!input) return;
      if (addNote(input.value)) { input.value = ""; toast("Note saved"); }
      else input.focus();
    });
    $("#noteSearch")?.addEventListener("input", renderNotes);
    $("#noteList")?.addEventListener("click", (e) => {
      const p = e.target.closest("[data-note-pin]");
      if (p) { toggleNotePin(p.dataset.notePin); return; }
      const d = e.target.closest("[data-note-del]");
      if (d) deleteNote(d.dataset.noteDel);
    });
    $("#exportNotes")?.addEventListener("click", exportNotes);

    $("#addMemory")?.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = $("#memText");
      if (!input) return;
      if (addMemory(input.value)) { input.value = ""; toast("Saved"); }
      else input.focus();
    });
    $("#memList")?.addEventListener("click", (e) => {
      const d = e.target.closest("[data-mem-del]");
      if (!d || !state) return;
      if (!confirm("Forget this?")) return;
      state.memory = (state.memory || []).filter((x) => x.id !== d.dataset.memDel);
      saveKeys(["memory"]);
      renderMemory();
    });

    $("#closeSettings")?.addEventListener("click", closeSettings);
    $("#settings")?.addEventListener("click", (e) => { if (e.target === e.currentTarget && !devLockVisible()) closeSettings(); });
    $("#settingsTabs")?.addEventListener("click", (e) => { const b = e.target.closest(".stab[data-stab]"); if (b) switchSettingsTab(b.dataset.stab); });
    $("#devForm")?.addEventListener("submit", (e) => { e.preventDefault(); unlockDev(); });
    $("#devClose")?.addEventListener("click", () => { hideDevLock(); closeSettings(); });
    bindSettingFields();
    $("#testVoiceBtn")?.addEventListener("click", () => {
      if (!speechSynth) { toast("Speech isn't available", IS_NATIVE ? "This computer doesn't offer speech in Raphael's window." : "Open Raphael in Chrome or Edge."); return; }
      speak("Raphael voice test.", { force: true });
    });
    $("#testChimeBtn")?.addEventListener("click", () => playChime("focus", true));
    $("#notifyBtn")?.addEventListener("click", askNotify);
    $("#updateBtn")?.addEventListener("click", checkUpdates);
    $("#gmailSave")?.addEventListener("click", saveGmail);
    $("#gmailTest")?.addEventListener("click", testGmail);
    $("#gmailClear")?.addEventListener("click", clearGmail);
    $("#backupBtn")?.addEventListener("click", runBackup);
    $("#restoreBtn")?.addEventListener("click", () => { const f = $("#restoreFile"); if (f) { f.value = ""; f.click(); } });
    $("#restoreFile")?.addEventListener("change", (e) => { const f = e.target.files && e.target.files[0]; if (f) restoreFromFile(f); });
    $("#clearChatsBtn")?.addEventListener("click", clearChatHistory);
    $("#resetBtn")?.addEventListener("click", resetRaphael);
    $("#brainTestBtn")?.addEventListener("click", async () => {
      const out = $("#brainTestOut");
      const btn = $("#brainTestBtn");
      if (out) out.textContent = "Checking…";
      if (btn) btn.disabled = true;
      await refreshBrainStatus(true);
      if (btn) btn.disabled = false;
    });
    $("#copyModelfile")?.addEventListener("click", async () => {
      const cmd = $("#modelfileCmd");
      const text = cmd ? cmd.textContent : "";
      try { await navigator.clipboard.writeText(text); toast("Copied", "Paste it in a terminal when you want local raphLLM."); }
      catch (_) { toast("Couldn't copy", "Select the command and copy it by hand."); }
    });

    $("#palette")?.addEventListener("click", (e) => { if (e.target === e.currentTarget) closePalette(); });
    $("#paletteInput")?.addEventListener("input", () => { ui.paletteIndex = 0; renderPalette(); });
    $("#paletteInput")?.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); movePalette(1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); movePalette(-1); }
      else if (e.key === "Enter") { e.preventDefault(); runPaletteItem(ui.paletteIndex); }
    });
    $("#paletteList")?.addEventListener("click", (e) => { const it = e.target.closest(".palette-item[data-idx]"); if (it) runPaletteItem(Number(it.dataset.idx)); });

    document.addEventListener("click", (e) => {
      const hp = $("#historyPanel");
      if (hp && !hp.hidden && !e.target.closest(".chat-head-actions")) hp.hidden = true;
    });
    document.addEventListener("keydown", handleGlobalKeys);
    document.addEventListener("visibilitychange", () => { if (document.hidden) stopWake(); else scheduleWake(500); });
    window.addEventListener("beforeunload", () => { try { stopSpeaking(); stopWake(); if (manualRec) manualRec.abort(); if (speechSynth) speechSynth.cancel(); } catch (_) {} });
  }

  function startWindowPresence() {
    const id = WINDOW_ID || ("w" + Math.random().toString(36).slice(2, 10));
    const post = (path) => {
      try {
        fetch(path, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Raphael-Token": TOKEN },
          body: JSON.stringify({ id }),
          keepalive: true,
        }).catch(() => {});
      } catch (_) {}
    };
    post("/api/window/ping");
    setInterval(() => post("/api/window/ping"), 4000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) post("/api/window/ping"); });
    window.addEventListener("pagehide", (e) => { if (!e.persisted) post("/api/window/bye"); });
    window.addEventListener("pageshow", (e) => { if (e.persisted) post("/api/window/ping"); });
    window.addEventListener("beforeunload", () => post("/api/window/bye"));
  }

  async function boot() {
    buildThemeGrid();
    startWindowPresence();
    bindEvents();
    initAura();
    initOrb();
    const kbd = $("#paletteKbd");
    if (kbd) kbd.textContent = IS_MAC ? "⌘K" : "Ctrl K";
    updateNotifyState();
    try {
      const res = await api("/api/state");
      if (res.meta) metaInfo = { ...metaInfo, ...res.meta };
      if (!res.state) throw new Error("No state came back from Raphael.");
      applyState(res.state);
      restoreChatSelection();
      renderAll();
      const start = VIEWS.includes(state.settings.startView) ? state.settings.startView : "chat";
      setView(start, { rotateQuote: false });
      loadSystem();
      refreshBrainStatus(false);
    } catch (err) {
      state = fallbackState();
      applyState(state);
      restoreChatSelection();
      renderAll();
      setView("chat", { rotateQuote: false, noFocus: true });
      toast("Raphael couldn't reach its local server", err.message || "Reload the page or restart the app.");
    }
    if (orb) orb.setAnimated(state ? state.settings.animated !== false : true);
    if (aura) aura.setAnimated(state ? state.settings.animated !== false : true);
    updateOrb();
    if (speechSynth) {
      try {
        speechSynth.onvoiceschanged = loadVoices;
        loadVoices();
      } catch (_) {}
    }
    clearInterval(tickTimer);
    tickTimer = setInterval(tick, 500);
    minuteMark = new Date().getMinutes();
    if (state.settings.handsFree) scheduleWake(500);
    if (ui.view === "today") { loadWeather(); loadSystem(); }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
