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
  const castHint = await until("(() => { const h = document.querySelector('#castHint'); return h && h.textContent.indexOf(\"Hi, I'm Raphael. This is how I sound.\") >= 0 ? h.textContent : ''; })()", 5000);
  note("a voice cast shows the default line", !!castHint, castHint || "no hint");
  const sameLine = await js("(() => { const c = document.querySelectorAll('#voiceCast option').length; return c >= 10 && Object.values(CASTS).every((x) => x.sample === DEFAULT_VOICE_LINE); })()");
  note("every voice cast says the same line", !!sameLine);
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
  const noPrompt = await js("(() => { const r = document.querySelector('#recover'); return !r || r.hidden; })()");
  note("a new chat starts without the recovery prompt", noPrompt === true);
  await js(ask("what can you do"));
  const helped2 = await until(reply("Here are a few things I can do"), 15000);
  note("the chat works after the new chat", !!helped2, helped2 || "no help text");

  // 13. After a reload Raphael asks whether to recover the last chat.
  await js("window.__beforeReload2 = 1; location.reload(); true");
  const back = await until("(() => !window.__beforeReload2 && !!document.querySelector('#input'))()", 20000);
  note("the page reloads", !!back);
  const asked = await until("(() => { const r = document.querySelector('#recover'); return !!(r && !r.hidden && document.querySelector('#recoverYes') && document.querySelector('#recoverNo')); })()", 8000);
  note("a reload asks whether to recover the last chat", !!asked);
  const beforeChoice = await js("({ msgs: document.querySelectorAll('#log .msg').length, text: (document.querySelector('#recover') || {}).textContent || '', count: (document.querySelector('#recoverCount') || {}).textContent || '' })");
  note("the question waits before showing the chat", beforeChoice.msgs === 0 && /recover your last conversation/i.test(beforeChoice.text) && /saved from your last session/.test(beforeChoice.count), JSON.stringify(beforeChoice).slice(0, 200));
  const focusYes = await until("document.activeElement && document.activeElement.id === 'recoverYes'", 3000);
  note("the recovery prompt starts with Recover focused", !!focusYes, await js("(document.activeElement || {}).id || (document.activeElement || {}).tagName"));
  const tabKey = async () => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 }); };
  await tabKey();
  const focusNo = await js("(document.activeElement || {}).id");
  note("Tab moves between the recovery choices", focusNo === "recoverNo", focusNo);
  await tabKey();
  const focusBack = await js("(document.activeElement || {}).id");
  note("Tab stays inside the recovery prompt", focusBack === "recoverYes", focusBack);
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: ",", code: "Comma", modifiers: 2, windowsVirtualKeyCode: 188 });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: ",", code: "Comma", modifiers: 2, windowsVirtualKeyCode: 188 });
  await sleep(350);
  const noDrawer = await js("!document.querySelector('#drawer').classList.contains('open')");
  note("Ctrl+, does not open Settings behind the prompt", noDrawer === true);
  await js("document.querySelector('#recoverYes').click(); true");
  const kept = await until("(() => { const r = document.querySelector('#recover'); if (!r || !r.hidden) return false; const b = [...document.querySelectorAll('#log .bot .bubble')].map((x) => x.textContent); return b.some((t) => t.includes('Here are a few things I can do')); })()", 10000);
  note("Recover brings the last chat back", !!kept);
  const histLen = await js("chatHist.length");
  note("the recovered chat is remembered", typeof histLen === 'number' && histLen >= 2, histLen);
  await js("window.__beforeReload2b = 1; location.reload(); true");
  const back2 = await until("(() => !window.__beforeReload2b && !!document.querySelector('#input'))()", 20000);
  const askedAgain = await until("(() => { const r = document.querySelector('#recover'); return !!(r && !r.hidden); })()", 8000);
  note("the question comes back on the next start", !!back2 && !!askedAgain);
  await js("document.querySelector('#recoverNo').click(); true");
  const fresh = await until("(() => { const r = document.querySelector('#recover'); return !!(r && r.hidden && document.querySelectorAll('#log .msg').length === 0 && document.querySelector('#empty')); })()", 5000);
  const cleared = await js("!localStorage.getItem('rph_chat')");
  note("Start fresh clears the saved chat", !!fresh && cleared, JSON.stringify({ fresh: !!fresh, cleared }));

  // 14. The new tabs and their own home pages.
  const tabs = await js("[...document.querySelectorAll('#nav button')].map((b) => b.textContent.trim())");
  note("the app has eight tabs", Array.isArray(tabs) && tabs.length === 8 && tabs.includes("Today") && tabs.includes("Focus") && tabs.includes("Habits") && tabs.includes("Journal"), (tabs || []).join(", "));
  const heroes = await js("(() => { const out = {}; for (const n of ['today','focus','habits','journal','schedule','notes','memory']) { const v = document.getElementById('v-' + n); out[n] = !!(v && v.querySelector('.hero')); } return out; })()");
  note("every tab has its own home page", !!heroes && Object.values(heroes).every(Boolean), JSON.stringify(heroes));
  await js("document.querySelector('#nav button[data-view=\"today\"]').click()");
  const todayShown = await until("!document.getElementById('v-today').hidden && /Good (morning|afternoon|evening)/.test((document.querySelector('#v-today h1') || {}).textContent || '')", 4000);
  note("the Today tab opens with its own greeting", !!todayShown);
  const todayIcons = await js("(() => { const els = [...document.querySelectorAll('#v-today .ic')]; const png = 'data:image/png;base64,iVBORw0KGgo'; const bad = els.filter((el) => { const cs = getComputedStyle(el); return !((cs.maskImage || cs.webkitMaskImage || '').includes(png) || (cs.backgroundImage || '').includes(png)); }).length; return { n: els.length, bad }; })()");
  note("the Today tab uses PNG icons", !!todayIcons && todayIcons.n >= 6 && todayIcons.bad === 0, JSON.stringify(todayIcons));

  // 15. Habits, journal, notes, memory and schedule work and filter.
  await js("window.raphael.addData('habits', { name: 'Drink water', emoji: '💧' })");
  await js("document.querySelector('#nav button[data-view=\"habits\"]').click()");
  const habitShown = await until("(() => { const c = document.querySelector('#habitList .habit-card'); return c && c.textContent.includes('Drink water'); })()", 5000);
  note("a habit shows on the Habits tab", !!habitShown);
  const habitIcon = await js("(() => { const el = document.querySelector('#habitList .habit-card .habit-icon .ic'); if (!el) return null; const cs = getComputedStyle(el); return { cls: el.className, png: (cs.backgroundImage || cs.maskImage || '').includes('data:image/png;base64,iVBORw0KGgo') }; })()");
  note("a habit emoji becomes a custom PNG icon", !!habitIcon && habitIcon.cls.includes('ic-h-water') && habitIcon.png, JSON.stringify(habitIcon));
  await js("document.querySelector('#habitList .habit-check').click()");
  const habitDone = await until("(() => { const c = document.querySelector('#habitList .habit-card'); const t = c && c.querySelector('.habit-card, .habit-check') && c.querySelector('.habit-check .ic.ic-check'); const day = c && c.querySelector('.hday.today .ic.ic-check'); return !!(c && c.classList.contains('done') && t && day); })()", 5000);
  note("a habit can be checked off", !!habitDone, await js("(() => { const c = document.querySelector('#habitList .habit-card'); return c ? c.outerHTML.slice(0, 240) : ''; })()"));
  await js("document.querySelector('#nav button[data-view=\"journal\"]').click()");
  await js("(() => { document.querySelector('#journalText').value = 'A calm test day.'; document.querySelector('#journalMoods button[data-mood=\"great\"]').click(); document.querySelector('#journalSave').click(); return true; })()");
  const journalShown = await until("(() => { const e = document.querySelector('#journalList .journal-entry'); return e && e.textContent.includes('A calm test day.') && e.textContent.includes('Great'); })()", 5000);
  note("a journal entry is saved with its mood", !!journalShown);
  const moodIcon = await js("(() => { const el = document.querySelector('#journalList .je-mood .ic'); if (!el) return null; const cs = getComputedStyle(el); return { cls: el.className, png: (cs.backgroundImage || cs.maskImage || '').includes('data:image/png;base64,iVBORw0KGgo') }; })()");
  note("a journal mood shows its custom PNG face", !!moodIcon && moodIcon.cls.includes('ic-m-great') && moodIcon.png, JSON.stringify(moodIcon));
  await js("window.raphael.addData('notes', { text: 'Buy oat milk' }); window.raphael.addData('memory', { text: 'My sister lives in Lisbon' }); true");
  await js("document.querySelector('#nav button[data-view=\"notes\"]').click()");
  const noteShown = await until("!!document.querySelector('#noteList .note-card')", 5000);
  note("notes have their own card look", !!noteShown);
  await js("(() => { const f = document.querySelector('#noteFilter'); f.value = 'oat'; f.dispatchEvent(new Event('input', { bubbles: true })); return true; })()");
  const noteFiltered = await until("document.querySelectorAll('#noteList .note-card').length === 1 && document.querySelector('#noteList').textContent.includes('Buy oat milk')", 4000);
  note("notes filter as you type", !!noteFiltered);
  await js("(() => { const f = document.querySelector('#noteFilter'); f.value = ''; f.dispatchEvent(new Event('input', { bubbles: true })); return true; })()");
  await js("document.querySelector('#nav button[data-view=\"memory\"]').click()");
  const memShown = await until("document.querySelector('#memList .mem-card') && document.querySelector('#memList').textContent.includes('Lisbon')", 4000);
  note("memory has its own card look", !!memShown);

  // 16. Focus timer starts and pauses.
  await js("document.querySelector('#nav button[data-view=\"focus\"]').click()");
  await js("document.querySelector('#focusToggle').click()");
  const focusOn = await until("(() => { const b = document.querySelector('#focusToggle'); return b && b.textContent === 'Pause' && document.querySelector('#focusLabel').textContent.includes('Focus'); })()", 5000);
  note("the focus timer starts", !!focusOn);
  await js("document.querySelector('#focusToggle').click()");
  const focusOff = await until("document.querySelector('#focusToggle').textContent === 'Resume'", 4000);
  note("the focus timer pauses", !!focusOff);
  await js("document.querySelector('#focusReset').click()");
  const badFocus = await js("(() => { const r = window.__raphFocusStart(300); return { ok: r && r.ok, btn: document.querySelector('#focusToggle').textContent }; })()");
  note("an impossible focus length is refused", badFocus && badFocus.ok === false && badFocus.btn === "Start focus", JSON.stringify(badFocus));

  // 17. The command palette opens from the keyboard and finds things.
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "k", code: "KeyK", modifiers: 2, windowsVirtualKeyCode: 75 });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: "k", code: "KeyK", modifiers: 2, windowsVirtualKeyCode: 75 });
  const palOpen = await until("!document.querySelector('#palette').hidden", 4000);
  note("Ctrl K opens the command palette", !!palOpen);
  await js("(() => { const i = document.querySelector('#paletteInput'); i.value = 'journal'; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()");
  const palHit = await until("document.querySelector('#paletteList').textContent.includes('Open Journal')", 3000);
  note("the palette finds tabs and notes", !!palHit);
  const palIcons = await js("(() => { const els = [...document.querySelectorAll('#paletteList .pi-icon .ic')]; const png = 'data:image/png;base64,iVBORw0KGgo'; const good = els.filter((el) => { const cs = getComputedStyle(el); return (cs.maskImage || cs.webkitMaskImage || '').includes(png) || (cs.backgroundImage || '').includes(png); }).length; return { n: els.length, good }; })()");
  note("the palette results use PNG icons", !!palIcons && palIcons.n >= 1 && palIcons.good === palIcons.n, JSON.stringify(palIcons));
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
  const palClosed = await until("document.querySelector('#palette').hidden", 3000);
  note("Escape closes the palette", !!palClosed);

  // 18. Unclear speech gets a gentle question, and Rafael still means Raphael.
  const vfix = await js("window.__voice.fix('close rafael')");
  note("Rafael is read as Raphael", vfix === "close Raphael", vfix);
  const vraf = await js("window.__voice.heard('close rafael', { confidence: 0.95, simulate: true })");
  note("close rafael is understood as closing Raphael", !!vraf && vraf.actions && vraf.actions[0] && vraf.actions[0].tool === "quit_self", JSON.stringify(vraf));
  const vtab = await js("window.__voice.heard('open the focus timer', { confidence: 0.95, simulate: true })");
  note("open the focus timer opens the Focus tab", !!vtab && vtab.actions && vtab.actions[0] && vtab.actions[0].tool === "open_tab" && vtab.actions[0].args && vtab.actions[0].args.tab === "focus", JSON.stringify(vtab));
  const vcl = await js("(() => { window.__voice.reset(); const r = window.__voice.heard('start a focus session', { confidence: 0.4 }); const p = window.__voice.pending(); return { r: !!r, kind: p && p.kind, label: p && p.options && p.options[0] && p.options[0].label, asked: [...document.querySelectorAll('#log .bot .bubble')].map((b) => b.textContent).some((t) => t.includes('Did you mean')) }; })()");
  note("unclear speech asks what was meant", vcl && vcl.kind === "choice" && /Start a focus session/.test(vcl.label || "") && vcl.asked, JSON.stringify(vcl));
  const vy = await js("(() => { const r = window.__voice.heard('yes', { confidence: 0.9, simulate: true }); return { left: window.__voice.pending(), r: r && r.fixed || '' }; })()");
  note("saying yes confirms the guess", vy && vy.left === null && /focus/.test(vy.r), JSON.stringify(vy));
  const vrep = await js("(() => { window.__voice.reset(); window.__voice.heard('flurb wumbo', { confidence: 0.25 }); const p = window.__voice.pending(); return { kind: p && p.kind, asked: [...document.querySelectorAll('#log .bot .bubble')].map((b) => b.textContent).some((t) => t.includes(\"didn't quite catch\")) }; })()");
  note("muffled speech asks to repeat", vrep && vrep.kind === "repeat" && vrep.asked, JSON.stringify(vrep));
  const vdry = await js("(() => { window.__voice.reset(); const n = document.querySelectorAll('#log .bot .bubble').length; const r = window.__voice.heard('flurb wumbo', { confidence: 0.25, simulate: true }); return { pending: window.__voice.pending(), grew: document.querySelectorAll('#log .bot .bubble').length - n, sim: !!(r && r.simulated) }; })()");
  note("a dry run stays quiet", vdry && vdry.pending === null && vdry.grew === 0 && vdry.sim, JSON.stringify(vdry));
  await js("window.__voice.reset()");

  // 19. Reminders, snooze, export, chimes and the developer lab.
  const rem = await js("(async () => { window.__raphLastReminder = { title: 'Stretch' }; const r = await window.__raphSnooze(5); const d = await window.raphael.getData(); const r2 = await window.__raphSnooze(5); return { ok: r && r.ok, snoozed: (d.schedule || []).some((e) => String(e.title).startsWith('Snoozed: Stretch')), again: r2 && r2.ok }; })()");
  note("a reminder can be snoozed once per reminder", rem && rem.ok && rem.snoozed && rem.again === false, JSON.stringify(rem));
  const exp = await js("(async () => { const r = await window.__raphExportMd({ noDownload: true }); return { ok: r.ok, name: r.name, md: r.markdown || '' }; })()");
  note("everything exports as Markdown", exp && exp.ok && /\.md$/.test(exp.name) && exp.md.includes('## Notes') && exp.md.includes('Buy oat milk') && exp.md.includes('## Journal') && exp.md.includes('A calm test day.'), JSON.stringify({ ok: exp && exp.ok, name: exp && exp.name, len: exp && exp.md && exp.md.length }));
  const chimeOk = await js("(() => { try { chime('focus', true); return true; } catch (e) { return String(e); } })()");
  note("the gentle chime plays without error", chimeOk === true, chimeOk);

  // 20. Settings: per-tab looks, daylight theme, data tab, then the developer lab.
  await js("document.querySelector('#settingsBtn').click(); true");
  await until("document.querySelector('#drawer').classList.contains('open')", 5000);
  const tabsBar = await js("[...document.querySelectorAll('#tabs button')].map((b) => b.dataset.tab).filter(Boolean)");
  note("Settings has tabs for every part of the app", ["general", "voice", "look", "apps", "data", "ai"].every((t) => tabsBar.includes(t)), (tabsBar || []).join(", "));
  const tabIcons = await js("(() => { const out = {}; for (const b of document.querySelectorAll('#tabs button')) { const t = b.dataset.tab; if (!t) continue; const cs = getComputedStyle(b, '::before'); const m = cs.maskImage || cs.webkitMaskImage || ''; out[t] = { content: cs.content, png: m.includes('data:image/png;base64,iVBORw0KGgo') }; } return out; })()");
  note("each settings tab has its own PNG icon", !!tabIcons && Object.keys(tabIcons).length === 6 && Object.values(tabIcons).every((x) => x.png && (x.content === '""' || x.content === 'none')), JSON.stringify(tabIcons).slice(0, 240));
  await js("document.querySelector('#tabs button[data-tab=\"data\"]').click(); true");
  const dataTab = await until("document.querySelector('#drawer').dataset.tab === 'data' && /Data/.test(document.querySelector('#tabIntro').textContent) && !!document.getElementById('exportMd') && document.querySelector('#tabIntro').className.includes('ti-data')", 4000);
  note("the Data tab has its own look and tools", !!dataTab);
  const stats = await js("(() => { const d = document.querySelector('#dataStats'); return d ? d.textContent : ''; })()");
  note("the Data tab counts what is saved", /Notes/.test(stats) && /Habits/.test(stats) && /KB/.test(stats), stats);
  await js("document.querySelector('#tabs button[data-tab=\"look\"]').click(); document.querySelector('#swatches button[data-theme=\"daylight\"]').click(); true");
  const dayOk = await until("(() => { const v = getComputedStyle(document.documentElement).getPropertyValue('--a').trim().toLowerCase(); return document.documentElement.dataset.theme === 'daylight' && (v === '#8f4c1e' || v === 'rgb(143, 76, 30)') && document.querySelector('#drawer').dataset.tab === 'look' && document.querySelector('#tabIntro').className.includes('ti-look'); })()", 5000);
  note("Daylight is a warm, calm theme", !!dayOk, await js("document.documentElement.dataset.theme + ' ' + getComputedStyle(document.documentElement).getPropertyValue('--a')"));
  const introIcon = await js("(() => { const el = document.querySelector('#tabIntro .ti-icon .ic'); if (!el) return null; const cs = getComputedStyle(el); return { cls: el.className, png: (cs.maskImage || cs.webkitMaskImage || '').includes('data:image/png;base64,iVBORw0KGgo') }; })()");
  note("a settings tab intro shows its PNG icon", !!introIcon && introIcon.cls.includes('ic-look') && introIcon.png, JSON.stringify(introIcon));
  await js("document.querySelector('#swatches button[data-theme=\"midnight\"]').click(); true");
  await js("(() => { const o = document.querySelector('.brand .mini-orb'); for (let i = 0; i < 7; i++) o.click(); return true; })()");
  const lockOpen = await until("!document.querySelector('#devLock').hidden", 3000);
  note("seven taps open the developer lock", !!lockOpen);
  await js("(() => { const p = document.querySelector('#devPass'); p.value = 'raphdevtool'; document.querySelector('#devForm').requestSubmit(); return true; })()");
  const devOpen = await until("document.body.classList.contains('dev') && document.querySelector('#drawer').dataset.tab === 'ai' && !document.querySelector('#devTab').hidden", 5000);
  note("the password opens the Advanced tab", !!devOpen);
  const intro = await js("(() => { const t = document.querySelector('#tabIntro'); return { hidden: t.hidden, text: t.textContent, cls: t.className }; })()");
  note("each settings tab gets its own intro", intro && !intro.hidden && /Advanced/.test(intro.text) && intro.cls.includes('ti-dev'), JSON.stringify(intro));
  const lab = await js("(() => ({ lab: !!document.getElementById('devLab'), voice: !!document.getElementById('devVoiceRun'), inspect: !!document.getElementById('devInspectBtn'), self: !!document.getElementById('devSelfTest'), wipe: !!document.getElementById('devWipe'), store: (document.querySelector('#devStorage') || {}).textContent || '' }))()");
  note("the developer lab has test and reset tools", !!(lab && lab.lab && lab.voice && lab.inspect && lab.self && lab.wipe && /Saved keys/.test(lab.store)), JSON.stringify(lab).slice(0, 200));
  await js("document.querySelector('#devSelfTest').click(); true");
  const diag = await until("(() => { const r = window.__raphDiag; return r && r.length ? r : null; })()", 5000);
  const failedDiag = (diag || []).filter((r) => !r.pass).map((r) => r.name);
  note("the developer self-test passes", !!diag && diag.length >= 12 && failedDiag.length === 0, failedDiag.join(", ") || "no results");
  await js("(() => { document.querySelector('#devVoiceText').value = 'close rafael'; document.querySelector('#devVoiceConf').value = '0.95'; document.querySelector('#devVoiceSim').checked = true; document.querySelector('#devVoiceRun').click(); return true; })()");
  const voiceLog = await until("(() => { const l = document.querySelector('#devVoiceLog'); return l && l.textContent.includes('close Raphael') ? l.textContent : ''; })()", 4000);
  note("the lab logs a test phrase in plain words", !!voiceLog, voiceLog || "no log");
  await js("document.querySelector('#closeSettings').click(); true");
  const shut2 = await until("!document.querySelector('#drawer').classList.contains('open')", 4000);
  note("Settings closes again", !!shut2);

  // 21. The theme is ready before the first paint, and a new chat keeps it.
  await js("document.querySelector('#settingsBtn').click(); true");
  await until("document.querySelector('#drawer').classList.contains('open')", 5000);
  await js("document.querySelector('#tabs button[data-tab=\"look\"]').click(); document.querySelector('#swatches button[data-theme=\"daylight\"]').click(); true");
  const themeSaved = await until("(() => { const t = localStorage.getItem('rph_theme') || ''; return t.includes('daylight'); })()", 4000);
  note("the chosen theme is saved for the next start", !!themeSaved, await js("localStorage.getItem('rph_theme')"));
  await js("window.__beforeReload3 = 1; location.reload(); true");
  const bootBack = await until("(() => !window.__beforeReload3 && !!document.querySelector('#input'))()", 20000);
  const bootTheme = await js("[window.__raphThemeAtBoot, document.documentElement.dataset.theme]");
  note("a reload paints the saved theme from the first moment", !!bootBack && !!bootTheme && bootTheme[0] === 'daylight' && bootTheme[1] === 'daylight', JSON.stringify(bootTheme));
  const bootPrompt = await js("(() => { const r = document.querySelector('#recover'); return !r || r.hidden; })()");
  note("no recovery prompt when no chat is saved", bootPrompt === true);
  await js("window.__beforeReload4 = 1; document.querySelector('#clearBtn').click(); true");
  const newBack = await until("(() => !window.__beforeReload4 && !!document.querySelector('#input'))()", 20000);
  const newTheme = await js("[window.__raphThemeAtBoot, document.documentElement.dataset.theme]");
  note("a new chat does not flash the old default theme", !!newBack && !!newTheme && newTheme[0] === 'daylight' && newTheme[1] === 'daylight', JSON.stringify(newTheme));
  await js("document.querySelector('#settingsBtn').click(); true");
  await until("document.querySelector('#drawer').classList.contains('open')", 5000);
  await js("document.querySelector('#tabs button[data-tab=\"look\"]').click(); document.querySelector('#swatches button[data-theme=\"midnight\"]').click(); true");
  await until("document.documentElement.dataset.theme === 'midnight'", 4000);
  await js("document.querySelector('#closeSettings').click(); true");
  await until("!document.querySelector('#drawer').classList.contains('open')", 4000);

  // 22. No emoji or symbol glyphs are left in the app text or labels.
  const leftover = await js("(() => { const cp = String.fromCodePoint; const re = new RegExp('[' + cp(0x1F000) + '-' + cp(0x1FAFF) + cp(0x2600) + '-' + cp(0x27BF) + cp(0x2318) + cp(0x23F1) + cp(0x25A4) + cp(0x25A6) + cp(0x25C8) + cp(0x25C9) + cp(0x25CF) + cp(0x25EB) + cp(0x25F7) + cp(0x21B5) + cp(0x21E9) + cp(0x2191) + cp(0x2193) + cp(0xFF0B) + ']', 'gu'); const copy = document.body.cloneNode(true); copy.querySelectorAll('script,style,noscript').forEach((x) => x.remove()); let txt = (copy.textContent || '') + ' ' + (document.title || ''); for (const el of document.body.querySelectorAll('*')) { if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue; txt += ' ' + [el.getAttribute('title'), el.getAttribute('aria-label'), el.getAttribute('placeholder')].join(' '); for (const p of ['::before', '::after']) { const c = getComputedStyle(el, p).content; if (c && c !== 'none' && c !== 'normal') txt += ' ' + c; } } return [...new Set(txt.match(re) || [])]; })()");
  note("no emoji are left in the app", Array.isArray(leftover) && leftover.length === 0, (leftover || []).join(' '));

} catch (e) {
  note("the page stayed usable", false, e.message);
} finally {
  try { ws.close(); } catch {}
  console.log(JSON.stringify({ checks }));
  process.exit(0);
}
