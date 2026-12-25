// Drive the running Raphael page in a headless Chrome, like a person would,
// and print what happened. tests/app.py starts the page and this file.
//
//   bun tests/drive.mjs <debug-port> <page-url>
//
// It prints one JSON line: {"checks":[{"name":..., "ok":..., "detail":...}]}

const [port, pageUrl] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const checks = [];
const note = (name, ok, detail = "") => checks.push({ name, ok, detail: String(detail).slice(0, 300) });

async function openTab(url) {
  for (let i = 0; i < 80; i++) {
    try {
      const r = await fetch(`${base}/json/new?${encodeURIComponent(url)}`, { method: "PUT" });
      if (r.ok) return await r.json();
    } catch {}
    await sleep(250);
  }
  throw new Error("headless Chrome did not answer on " + base);
}

const tab = await openTab(pageUrl);
const ws = new WebSocket(tab.webSocketDebuggerUrl);
let nextId = 0;
const waiting = new Map();
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) { waiting.get(m.id)(m); waiting.delete(m.id); }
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

async function until(code, ms = 20000) {
  const end = Date.now() + ms;
  let last;
  while (Date.now() < end) {
    try { last = await js(code); if (last) return last; } catch (e) { last = String(e.message); }
    await sleep(200);
  }
  return false;
}

const reply = (text) => `(() => { const b = [...document.querySelectorAll('#log .bot .bubble')].map((x) => x.textContent); return b.find((t) => t.includes(${JSON.stringify(text)})) || ''; })()`;
const ask = (text) => `(() => { const i = document.querySelector('#input'); i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event('input', { bubbles: true })); document.querySelector('#composer').requestSubmit(); return true; })()`;

try {
  // 1. The window opens on the chat.
  const loaded = await until("!!document.querySelector('#input') && !!document.querySelector('#composer')", 30000);
  note("the window opens", !!loaded, loaded ? "" : "no chat box after 30 s");

  // 2. It says which system it is on.
  const plat = await js("window.__raphPlat");
  note("it knows this is a Mac", plat === "darwin", plat);
  const qs = await until("(() => { const q = document.querySelector('#quickstart'); return q && !q.hidden && document.querySelectorAll('#qsThemes button').length === 8 && document.querySelectorAll('#qsVoices button').length >= 4 ? true : false; })()", 8000);
  note("the welcome card offers themes and voices", !!qs);
  const qvoice = await js("(() => { const b = [...document.querySelectorAll('#qsVoices button')]; const t = b.find((x) => x.dataset.cast === 'tsundere'); if (!t) return ''; t.click(); return 'ok'; })()");
  const castSet = await until("window.raphael.getSettings().then((s) => s.voiceCast === 'tsundere')", 5000);
  note("a welcome voice pick is saved", qvoice === "ok" && !!castSet, qvoice);
  await js("window.raphael.setSettings({ voiceCast: 'system' })");

  // 3. A normal message goes to the model and comes back.
  await js(ask("hello from the test"));
  const answer = await until(reply("ok from the fake model"), 25000);
  note("the model answers", !!answer, answer || "no answer after 25 s");
  note("the answer keeps the Notice label", /^Notice: /.test(String(answer || "")) || !answer, answer);
  const saved = await js("localStorage.getItem('rph_chat') || ''");
  note("the chat is saved on this computer", saved.includes("ok from the fake model"), saved.slice(0, 120));

  // 4. A plain command skips the model.
  await js(ask("what can you do"));
  const helped = await until(reply("Here are a few things I can do"), 15000);
  note("a plain command answers without the model", !!helped, helped || "no help text");

  // 5. Settings opens, says the version, and shows this device.
  await js("document.querySelector('#settingsBtn').click()");
  const open = await until("document.querySelector('#drawer').classList.contains('open')", 8000);
  note("Settings opens", !!open);
  const ver = await until("(() => { const v = document.querySelector('#verNow'); return v && v.textContent.includes('0.9.0') ? v.textContent : ''; })()", 8000);
  note("Settings names the version", !!ver, ver || "no version line");
  note("Settings has the Crunchyroll login button", await js("!!document.getElementById('crLogin')"));
  const dev = await js("(document.querySelector('#devOs') || {}).textContent || ''");
  note("This device names the Mac and the browser", /^Mac · \w+ · notifications/.test(dev), dev);
  const swatches = await js("document.querySelectorAll('#swatches button').length");
  note("Settings has eight themes", swatches === 8, swatches);
  await js("document.querySelector('#tabs button[data-tab=\"look\"]').click(); document.querySelector('#swatches button[data-theme=\"sakura\"]').click(); true");
  const themed = await until("document.documentElement.dataset.theme === 'sakura' && (document.querySelector('#themeName') || {}).textContent === 'Sakura'", 5000);
  note("a theme applies from its swatch", !!themed, await js("document.documentElement.dataset.theme"));
  await js("document.querySelector('#swatches button[data-theme=\"midnight\"]').click(); true");
  await js("document.querySelector('#tabs button[data-tab=\"voice\"]').click(); true");
  const casts = await js("[...document.querySelectorAll('#voiceCast option')].map((o) => o.textContent)");
  note("the Voice tab offers anime casts", Array.isArray(casts) && casts.length >= 9 && casts.includes("Shonen Hero") && casts.includes("Tsundere Rival"), (casts || []).join(", "));
  await js("(() => { const c = document.querySelector('#voiceCast'); c.value = 'shonen'; c.dispatchEvent(new Event('change', { bubbles: true })); return true; })()");
  const castHint = await until("(() => { const h = document.querySelector('#castHint'); return h && h.textContent.indexOf('All right') >= 0 ? h.textContent : ''; })()", 5000);
  note("a voice cast shows its sample line", !!castHint, castHint || "no hint");
  await js("(() => { const c = document.querySelector('#voiceCast'); c.value = 'system'; c.dispatchEvent(new Event('change', { bubbles: true })); return true; })()");

  // 6. The update button reads /update.json and names the newer build.
  await js("document.querySelector('#updateBtn').click()");
  const upd = await until("(() => { const t = (document.querySelector('#updateOut') || {}).textContent || ''; return /9\\.9\\.9|newest version/.test(t) ? t : ''; })()", 15000);
  note("Check for updates names the new version", !!upd && upd.includes("9.9.9"), upd || "no answer from the update check");
  note("the update answer keeps the version it has", !!upd && upd.includes("0.9.0"), upd);
  const link = await js("(() => { const a = document.querySelector('#updateOut a'); return a ? a.href : ''; })()");
  note("the update answer has the download link", link.includes("example.com/download"), link);

  // 7. A wrong password never opens Advanced.
  await js("(() => { const c = document.querySelector('#closeSettings'); if (c) c.click(); return true; })()");
  const shut = await until("!document.querySelector('#drawer').classList.contains('open')", 8000);
  note("Settings closes", !!shut);
  // 8. The Crunchyroll count uses made-up shows: six at a time, and a slow or
  // broken request cannot stop the rest.
  const counted = await js("(async () => { const sleep = (ms) => new Promise((r) => setTimeout(r, ms)); const get = async (p) => { if (p.includes('FAIL')) throw new Error('no answer'); await sleep(120); if (p.includes('playheads')) return { data: [{ content_id: 'a1', fully_watched: true }] }; if (p.includes('/seasons/')) return { data: [{ id: 'a1', sequence_number: 1, episode_air_date: '2020-01-01' }, { id: 'a2', sequence_number: 2, episode_air_date: '2020-01-01' }, { id: 'a3', sequence_number: 3, episode_air_date: '2099-01-01' }] }; return null; }; const shows = Array.from({ length: 12 }, (_, i) => ({ title: 'Show ' + i, season: 'S' + i, from: 1, count: 1 })); shows.push({ title: 'No season', from: 1, count: 7 }, { title: 'Bad answer', season: 'FAIL', from: 1, count: 2 }); const t0 = performance.now(); await window.__cr.count(shows, 'acct', get); return { first: shows[0].count, last: shows[11].count, blank: shows[12].count, bad: shows[13].count, ms: Math.round(performance.now() - t0) }; })()");
  note("the Crunchyroll count finds the unwatched episodes", !!counted && counted.first === 1 && counted.last === 1, JSON.stringify(counted));
  note("a show with no season keeps its count", !!counted && counted.blank === 7, JSON.stringify(counted));
  note("a broken request keeps the count", !!counted && counted.bad === 2, JSON.stringify(counted));
  note("the Crunchyroll count runs six at a time", !!counted && counted.ms < 1500, JSON.stringify(counted));

  // 9. Full screen keeps the top bar: no tuck-away, so Settings and New chat stay put.
  await js("document.body.classList.add('fs')");
  const bar = await js("(() => { const b = document.getElementById('bar'); const r = b.getBoundingClientRect(); const s = getComputedStyle(b); return { top: Math.round(r.top), h: Math.round(r.height), pos: s.position, tf: s.transform, btn: !!document.getElementById('fsBtn') }; })()");
  note("full screen keeps the top bar", !!bar && bar.top >= 0 && bar.h >= 40 && bar.pos !== "fixed" && bar.tf === "none", JSON.stringify(bar));
  note("full screen has its button", !!bar && bar.btn, JSON.stringify(bar));
  await js("document.body.classList.remove('fs')");
  const spot = await js("(() => { const r = document.getElementById('fsBtn').getBoundingClientRect(); return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }; })()");
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x: spot.x, y: spot.y, button: "left", clickCount: 1 });
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: spot.x, y: spot.y, button: "left", clickCount: 1 });
  const entered = await until("!!document.fullscreenElement", 5000);
  note("the full-screen button enters full screen", !!entered);
  const barFs = await until("(() => { const b = document.getElementById('bar').getBoundingClientRect(); return b.top >= 0 && b.height >= 40 ? 'ok' : ''; })()", 3000);
  note("the top bar stays visible in the real full screen", !!barFs);
  await js("document.fullscreenElement && document.exitFullscreen().catch(() => {})");
  const leftFs = await until("!document.fullscreenElement", 5000);
  note("full screen turns off again", !!leftFs);

  // 10. "saying hello" is the text of the mail, not a subject.
  await js(ask("send an email to example@gmail.com, saying hello"));
  const draft = await until(reply("Send this email?"), 15000);
  note("an email draft appears", !!draft, draft || "no draft");
  note("the draft address has no comma", !!draft && draft.includes("To: example@gmail.com\n"), draft);
  note("the draft has no subject", !!draft && draft.includes("Subject: (none)"), draft);
  note("the draft has the words as the body", !!draft && /\n\nhello\n\nReply yes/.test(draft), draft);

  // 11. The model's duplicate subject is dropped too.
  await js(ask("send an email now to example@gmail.com saying hello"));
  const draft2 = await until("(() => { const d = [...document.querySelectorAll('#log .bot .bubble')].filter((x) => x.textContent.includes('Send this email?')); return d.length >= 2 ? d[d.length - 1].textContent : ''; })()", 20000);
  note("the model's email draft appears", !!draft2, draft2 || "no second draft");
  note("the model's duplicate subject is dropped", !!draft2 && draft2.includes("Subject: (none)"), draft2);
  await js(ask("no"));
  const cancelled = await until(reply("I did not send the email"), 15000);
  note("no cancels the email", !!cancelled, cancelled || "no cancel message");

  // 12. New chat works while Raphael is thinking, and the chat is usable after it.
  await js(ask("slow hello"));
  const thinking = await until("!!document.querySelector('#log .bubble.typing')", 5000);
  note("the app shows that it is thinking", !!thinking);
  await js("window.__beforeReload = 1; document.querySelector('#clearBtn').click(); true");
  const reloaded = await until("(() => !window.__beforeReload && !!document.querySelector('#input'))()", 20000);
  note("New chat reloads while thinking", !!reloaded);
  const left = await js("document.querySelectorAll('#log .msg').length");
  note("the new chat is empty", left === 0, left);
  await js(ask("what can you do"));
  const helped2 = await until(reply("Here are a few things I can do"), 15000);
  note("the chat works after the new chat", !!helped2, helped2 || "no help text");

  // 13. The chat comes back after a reload.
  await js("window.__beforeReload2 = 1; location.reload(); true");
  const back = await until("(() => !window.__beforeReload2 && !!document.querySelector('#input'))()", 20000);
  note("the page reloads", !!back);
  const kept = await until("(() => { const b = [...document.querySelectorAll('#log .bot .bubble')].map((x) => x.textContent); return b.some((t) => t.includes('Here are a few things I can do')); })()", 10000);
  note("the chat comes back after a reload", !!kept);

} catch (e) {
  note("the page stayed usable", false, e.message);
} finally {
  try { ws.close(); } catch {}
  console.log(JSON.stringify({ checks }));
  process.exit(0);
}
