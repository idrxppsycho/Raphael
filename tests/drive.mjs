// Drives the Raphael HUD in headless Chrome and prints one JSON line of checks.
// Usage: bun tests/drive.mjs <debug-port> <page-url>

const [port, pageUrl] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const checks = [];
const note = (name, ok, detail = "") => checks.push({ name, ok: !!ok, detail: String(detail).slice(0, 300) });

async function openTab(url) {
  for (let i = 0; i < 80; i++) {
    try {
      const r = await fetch(`${base}/json/new?${encodeURIComponent(url)}`, { method: "PUT" });
      if (r.ok) return await r.json();
    } catch {}
    await sleep(200);
  }
  throw new Error("headless Chrome did not answer on " + base);
}

const tab = await openTab("about:blank");
const ws = new WebSocket(tab.webSocketDebuggerUrl);
let nextId = 0;
const waiting = new Map();
const pageErrors = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); return; }
  if (m.method === "Runtime.exceptionThrown") {
    const d = m.params && m.params.exceptionDetails;
    pageErrors.push((d && d.exception && d.exception.description) || (d && d.text) || "page exception");
  } else if (m.method === "Log.entryAdded") {
    const en = m.params && m.params.entry;
    if (en && en.level === "error") pageErrors.push(`${en.source || "log"}: ${en.text || ""}`);
  } else if (m.method === "Runtime.consoleAPICalled" && m.params && m.params.type === "error") {
    pageErrors.push("console: " + (m.params.args || []).map((a) => a.value || a.description || "").join(" "));
  }
};
await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = () => bad(new Error("cannot talk to the page")); });

function send(method, params = {}) {
  const id = ++nextId;
  return new Promise((ok, bad) => {
    waiting.set(id, (m) => (m.error ? bad(new Error(m.error.message)) : ok(m.result)));
    ws.send(JSON.stringify({ id, method, params }));
    setTimeout(() => { if (waiting.has(id)) { waiting.delete(id); bad(new Error(method + " took too long")); } }, 30000);
  });
}

async function js(code) {
  const r = await send("Runtime.evaluate", { expression: code, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || r.exceptionDetails.text);
  return r.result.value;
}

async function until(code, ms = 15000) {
  const end = Date.now() + ms;
  let last;
  while (Date.now() < end) {
    try { last = await js(code); if (last) return last; } catch (e) { last = String(e.message); }
    await sleep(150);
  }
  return false;
}

const textOfAll = (selector) => `Array.from(document.querySelectorAll(${JSON.stringify(selector)})).map((e) => e.textContent || "")`;
const countReplies = (needle) => `(${textOfAll("#log .msg.assistant:not(.thinking-row) .msg-text")}).filter((t) => t.includes(${JSON.stringify(needle)})).length`;
const waitReply = (needle, ms = 20000) => until(`(() => { const a = ${textOfAll("#log .msg.assistant:not(.thinking-row) .msg-text")}; return a.find((t) => t.includes(${JSON.stringify(needle)})) || ""; })()`, ms);
const isIdle = `(() => { const b = document.querySelector("#sendBtn"); return !!b && !b.disabled && !document.querySelector(".thinking-row"); })()`;
const waitIdle = (ms = 15000) => until(isIdle, ms);
const ask = (text) => js(`(() => { const i = document.querySelector("#input"); if (!i) return false; i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event("input", { bubbles: true })); const f = document.querySelector("#composer"); if (f.requestSubmit) f.requestSubmit(); else f.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })); return true; })()`);
const click = (selector) => js(`(() => { const el = document.querySelector(${JSON.stringify(selector)}); if (!el) return false; el.click(); return true; })()`);
const booted = `(() => { const chip = document.querySelector("#brainChip"); return !!document.querySelector("#input") && !!document.querySelector("#composer") && chip && chip.dataset.state === "ok"; })()`;

try {
  await send("Runtime.enable");
  await send("Log.enable");
  await send("Page.enable");
  await send("Page.navigate", { url: pageUrl });
  const up = await until(booted, 30000);
  note("the HUD boots and raphLLM status turns ready", !!up, up ? "" : "page or brain status did not become ready");
  if (!up) throw new Error("HUD did not boot");

  note("page title is Raphael", (await js("document.title")) === "Raphael");
  const meta = await js(`(() => { const m = (n) => (document.querySelector('meta[name="' + n + '"]') || {}).content || ""; return { version: m("raphael-version"), platform: m("raphael-platform"), token: m("raphael-token") }; })()`);
  note("version and platform metadata are filled in", meta.version === "2.0.0" && !!meta.platform && meta.token.length > 10, JSON.stringify(meta));
  note("brain label names raphLLM 2.0", ((await js(`(document.querySelector("#brainLabel") || {}).textContent || ""`)) || "").includes("raphLLM 2.0"));
  const coreNote = await js(`(document.querySelector(".core-note") || {}).textContent || ""`);
  note("core panel states raphLLM's real shape and promise",
    /hosted upstream/i.test(coreNote) && /2 fallbacks/i.test(coreNote) && /qwen3\.5:4b/.test(coreNote)
    && /not trained weights/i.test(coreNote) && /one day/i.test(coreNote), coreNote);
  const emptyNote = await js(`(document.querySelector(".empty-note") || {}).textContent || ""`);
  note("chat empty state explains online sharing and raphLLM honestly",
    /online mode sends chat text/i.test(emptyNote) && /hosted raphLLM engine/i.test(emptyNote)
    && /not trained weights/i.test(emptyNote) && /two fallbacks/i.test(emptyNote), emptyNote);

  const classic = await js(`(() => {
    const cs = getComputedStyle(document.documentElement);
    const aura = document.getElementById("aura");
    const orb = document.getElementById("orb");
    const spacer = document.querySelector("#empty .empty-orb");
    const hudL = document.querySelector(".hud.l");
    const hudR = document.querySelector(".hud.r");
    let auraColors = 0;
    if (aura && aura.width && aura.getContext) {
      const g = aura.getContext("2d");
      const seen = new Set();
      for (let y = 0; y < aura.height; y += Math.max(1, Math.floor(aura.height / 40))) {
        for (let x = 0; x < aura.width; x += Math.max(1, Math.floor(aura.width / 40))) {
          const d = g.getImageData(x, y, 1, 1).data;
          seen.add(d[0] + "," + d[1] + "," + d[2]);
        }
      }
      auraColors = seen.size;
    }
    let orbPixels = 0;
    if (orb && orb.width && orb.getContext) {
      const g = orb.getContext("2d");
      const d = g.getImageData(0, 0, orb.width, orb.height).data;
      for (let i = 3; i < d.length; i += 400) if (d[i] > 0) orbPixels++;
    }
    return {
      bg: cs.getPropertyValue("--bg").trim(), accent: cs.getPropertyValue("--accent").trim(),
      serif: cs.getPropertyValue("--serif"), ringTwo: cs.getPropertyValue("--ring-2").trim(),
      auraW: aura ? aura.width : 0, auraH: aura ? aura.height : 0, auraColors, orbPixels,
      spacer: spacer ? Math.round(spacer.getBoundingClientRect().width) : 0,
      hud: !!hudL && !!hudR && (hudL.textContent || "").trim().startsWith("(") && (hudR.textContent || "").trim().startsWith("("),
      auraClass: !!window.RaphaelAura, orbClass: !!window.RaphaelOrb,
    };
  })()`);
  note("HUD uses the classic ink-and-gold palette and serif display",
    classic.bg === "#03070d" && classic.accent === "#f0c860" && /Optima|Palatino/.test(classic.serif) && classic.ringTwo === "#6fe3c4",
    JSON.stringify(classic));
  note("classic aura canvas paints the room behind the HUD",
    classic.auraClass && classic.auraW > 600 && classic.auraH > 300 && classic.auraColors > 12,
    JSON.stringify(classic));
  note("orb canvas draws the golden orb and its ring text",
    classic.orbClass && classic.orbPixels > 20 && classic.spacer > 100, JSON.stringify(classic));
  note("edge HUD digit strips tick like the original Raphael", classic.hud, JSON.stringify(classic));

  const plat = await js("navigator.platform");
  note("platform meta matches this computer", (meta.platform === "macOS" && /Mac/i.test(plat)) || (meta.platform === "Windows" && /Win/i.test(plat)) || meta.platform === "Linux", `${meta.platform} / ${plat}`);

  await ask("hello from the test");
  const answer = await waitReply("Hey from the fake raphLLM.", 25000);
  await waitIdle();
  note("a normal message gets a raphLLM answer", !!answer, answer || "no assistant reply");
  const userBubbles = await js(textOfAll("#log .msg.user .msg-user-bubble"));
  note("the user message is shown", userBubbles.some((t) => t.includes("hello from the test")), JSON.stringify({ bubbles: userBubbles, rows: await js(`document.querySelectorAll("#log .msg").length`) }).slice(0, 250));

  await ask("what time is it?");
  const timeReply = await waitReply("It's ", 15000);
  await waitIdle();
  note("an instant command answers fast", !!timeReply && /It's \d{1,2}:\d{2} (AM|PM)\./.test(timeReply), timeReply || "no time reply");

  await ask("change theme to sakura");
  const themeReply = await waitReply("Switched to the Sakura theme.", 15000);
  await waitIdle();
  note("chat theme command applies instantly", !!themeReply && (await js("document.documentElement.dataset.theme")) === "sakura", await js("document.documentElement.dataset.theme"));

  await ask("remember that I love Jazz");
  await waitReply("I'll remember that", 15000);
  await waitIdle();
  await click('.nav-btn[data-view="memory"]');
  const memOn = await until(`document.querySelector("#view-memory")?.classList.contains("on")`, 5000);
  note("Memory view opens", !!memOn);
  const memText = await js(`(document.querySelector("#memList") || {}).textContent || ""`);
  note("memory keeps the original wording and case", memText.includes("I love Jazz"), memText);
  await click('.nav-btn[data-view="chat"]');
  await until(`document.querySelector("#view-chat")?.classList.contains("on")`, 5000);

  await ask("shut down computer");
  const card = await until(`(() => { const c = document.querySelector(".confirm-card"); return c ? { preview: (c.querySelector(".confirm-preview") || {}).textContent || "", hasCancel: !!c.querySelector('[data-confirm="no"]') } : null; })()`, 10000);
  note("a risky command asks first", !!card && card.preview.includes("Shut down this computer") && card.hasCancel, JSON.stringify(card));
  await click('.confirm-card [data-confirm="no"]');
  const cancelled = await until(`${countReplies("Cancelled.")} >= 1`, 10000);
  await waitIdle();
  note("Cancel dismisses the pending action", !!cancelled && (await js(`document.querySelectorAll(".confirm-card").length`)) === 0, cancelled || "no cancel reply");

  await ask("restart computer");
  const card2 = await until(`!!document.querySelector(".confirm-card")`, 10000);
  note("second risky command raises a card", !!card2);
  await ask("no");
  const cancelled2 = await until(`${countReplies("Cancelled.")} >= 2`, 15000);
  await waitIdle();
  note("typing no cancels a pending action", !!cancelled2 && (await js(`document.querySelectorAll(".confirm-card").length`)) === 0, cancelled2 || "no typed cancel reply");

  await ask("Could you jot this down for me: buy bread");
  const toolReply = await waitReply("Noted it for you.", 25000);
  await waitIdle();
  note("a model tool round finishes with a reply", !!toolReply, toolReply || "no tool reply");
  const chips = await js(textOfAll("#log .msg.assistant .action-chip"));
  note("the tool action chip is shown", chips.some((c) => c.includes("Note saved")), JSON.stringify(chips));
  await click('.nav-btn[data-view="notes"]');
  await until(`document.querySelector("#view-notes")?.classList.contains("on")`, 5000);
  const notesText = await js(`(document.querySelector("#noteList") || {}).textContent || ""`);
  note("the tool note appears in Notes", notesText.includes("Tool note from fake model"), notesText);
  await click('.nav-btn[data-view="chat"]');
  await until(`document.querySelector("#view-chat")?.classList.contains("on")`, 5000);

  await ask("break the engine");
  const errText = await waitReply("hiccup", 20000);
  await waitIdle();
  note("a model failure is shown as a friendly error", !!errText, errText || "no error text");
  note("the error bubble is marked as an error", (await js(`document.querySelectorAll("#log .msg.assistant.msg-error").length`)) >= 1);

  await ask("compose a test email for my friend");
  const mailCard = await until(`(() => { const c = document.querySelector(".confirm-card"); return c ? (c.querySelector(".confirm-preview") || {}).textContent || "" : ""; })()`, 20000);
  note("an email draft asks for confirmation", !!mailCard && mailCard.includes("friend@example.com") && mailCard.includes("Hello"), mailCard || "no email card");
  await click('.confirm-card [data-confirm="no"]');
  const mailCancelled = await until(`${countReplies("Cancelled.")} >= 3`, 10000);
  await waitIdle();
  note("cancelling the email draft works", !!mailCancelled);

  await click("#settingsBtn");
  const opened = await until(`!document.querySelector("#settings").hidden`, 8000);
  note("Settings opens", !!opened);
  note("Settings shows version 2.0.0", ((await js(`(document.querySelector("#versionPill") || {}).textContent || ""`)) || "").includes("2.0.0"));
  note("Settings has six sections", (await js(`document.querySelectorAll("#settingsTabs .stab").length`)) === 6);

  await click('.stab[data-stab="look"]');
  const lookOn = await until(`document.querySelector('.stab-panel[data-panel="look"]')?.classList.contains("on")`, 5000);
  note("Look tab opens", !!lookOn);
  note("all nine themes are shown", (await js(`document.querySelectorAll("#themeGrid .theme-card").length`)) === 9);
  await click('.theme-card[data-theme="ocean"]');
  note("theme card switches the theme", (await js("document.documentElement.dataset.theme")) === "ocean");
  await sleep(800);

  await click('.stab[data-stab="apps"]');
  await until(`document.querySelector('.stab-panel[data-panel="apps"]')?.classList.contains("on")`, 5000);
  const gmail = await js(`(() => ({ state: (document.querySelector("#gmailState") || {}).textContent || "", email: (document.querySelector("#gmailEmail") || {}).value || "" }))()`);
  note("Apps tab shows Gmail connected without the password", gmail.state.includes("Connected") && gmail.email === "tester@gmail.com", JSON.stringify(gmail));

  await click('.stab[data-stab="advanced"]');
  await until(`document.querySelector('.stab-panel[data-panel="advanced"]')?.classList.contains("on")`, 5000);
  note("Advanced tab shows local mode and the Modelfile command", (await js(`(document.querySelector("#setBrainMode") || {}).value`)) === "local" && ((await js(`(document.querySelector("#modelfileCmd") || {}).textContent || ""`)) || "").includes("ollama create raphllm:2.0"));
  const advText = await js(`(document.querySelector('.stab-panel[data-panel="advanced"]') || {}).textContent || ""`);
  note("Advanced explains raphLLM, fallbacks, local base and privacy",
    /hosted upstream/i.test(advText) && /default gateway uses a primary plus two fallbacks/i.test(advText)
    && /qwen3\.5:4b/.test(advText)
    && /not trained weights/i.test(advText) && /weight-trained raphLLM is the goal one day/i.test(advText)
    && /online mode sends chat text and relevant context to the hosted raphLLM engine/i.test(advText),
    advText.slice(0, 240));
  await click("#brainTestBtn");
  const tested = await until(`((document.querySelector("#brainTestOut") || {}).textContent || "").includes("Connected")`, 12000);
  note("Test connection reports raphLLM ready", !!tested, await js(`(document.querySelector("#brainTestOut") || {}).textContent || ""`));

  await click('.stab[data-stab="data"]');
  await until(`document.querySelector('.stab-panel[data-panel="data"]')?.classList.contains("on")`, 5000);
  const dataText = await js(`(document.querySelector('.stab-panel[data-panel="data"]') || {}).textContent || ""`);
  note("Data panel explains local storage and online chat sharing",
    /live on this computer/i.test(dataText) && /online mode sends chat text and relevant context to the hosted raphLLM engine/i.test(dataText)
    && /local mode keeps chat in ollama/i.test(dataText), dataText.slice(0, 240));

  await click('.stab[data-stab="general"]');
  await until(`document.querySelector('.stab-panel[data-panel="general"]')?.classList.contains("on")`, 5000);
  const deviceText = await js(`(document.querySelector("#deviceInfo") || {}).textContent || ""`);
  note("General settings shows raphLLM's real shape",
    /not trained weights yet/i.test(deviceText) && /(qwen3\.5:4b|hosted upstream)/i.test(deviceText)
    && /online chat goes to hosted raphLLM/i.test(deviceText), deviceText);
  await click("#updateBtn");
  const upd = await until(`(() => { const t = ((document.querySelector("#updateOut") || {}).textContent || ""); const a = document.querySelector("#updateOut a"); return t.includes("9.9.9") ? { text: t, href: a ? a.href : "", html: (document.querySelector("#updateOut") || {}).innerHTML || "" } : null; })()`, 15000);
  note("Check for updates names the newer version", !!upd && upd.text.includes("Version 9.9.9 is ready."), upd && upd.text);
  note("the update link points at the download", !!upd && upd.href.startsWith("https://example.com/"), upd && upd.href);
  note("the update check does not claim the current build is newest", !!upd && !upd.text.includes("newest version"), upd && upd.text);

  await click("#closeSettings");
  const closed = await until(`document.querySelector("#settings").hidden`, 8000);
  note("Settings closes", !!closed);

  await click('.nav-btn[data-view="today"]');
  await until(`document.querySelector("#view-today")?.classList.contains("on")`, 5000);
  const today = await js(`(() => ({ greeting: (document.querySelector("#todayGreeting") || {}).textContent || "", weather: (document.querySelector("#weatherCard") || {}).textContent || "", stats: (document.querySelector("#coreStats") || {}).textContent || "" }))()`);
  note("Today view opens with the Today heading and weather home", today.greeting.length > 2 && today.weather.toLowerCase().includes("city"), JSON.stringify(today).slice(0, 200));

  await sleep(600);
  await js("window.__preReload = true; true");
  await send("Page.reload", {});
  const rebooted = await until(`!window.__preReload && ${booted}`, 30000);
  note("the HUD reloads cleanly", !!rebooted);
  if (rebooted) {
    note("theme choice persists after reload", (await js("document.documentElement.dataset.theme")) === "ocean", await js("document.documentElement.dataset.theme"));
    const savedReply = await waitReply("Noted it for you.", 15000);
    note("chat history comes back after reload", !!savedReply, savedReply || "chat missing");
    await click('.nav-btn[data-view="memory"]');
    await until(`document.querySelector("#view-memory")?.classList.contains("on")`, 5000);
    const memAfter = await js(`(document.querySelector("#memList") || {}).textContent || ""`);
    note("memory persists after reload", memAfter.includes("I love Jazz"), memAfter);
  }

  await sleep(250);
  note("no page errors or CSP violations", pageErrors.length === 0, pageErrors.slice(0, 4).join(" | "));
} catch (e) {
  note("the page stayed usable", false, e.message);
} finally {
  try { ws.close(); } catch {}
  console.log(JSON.stringify({ checks }));
  process.exit(0);
}
