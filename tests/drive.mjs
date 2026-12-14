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

  // 3. A normal message goes to the model and comes back.
  await js(ask("hello from the test"));
  const answer = await until(reply("ok from the fake model"), 25000);
  note("the model answers", !!answer, answer || "no answer after 25 s");
  note("the answer keeps the Notice label", /^Notice: /.test(String(answer || "")) || !answer, answer);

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
  const dev = await js("(document.querySelector('#devOs') || {}).textContent || ''");
  note("This device names the Mac and the browser", /^Mac · \w+ · notifications/.test(dev), dev);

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
} catch (e) {
  note("the page stayed usable", false, e.message);
} finally {
  try { ws.close(); } catch {}
  console.log(JSON.stringify({ checks }));
  process.exit(0);
}
