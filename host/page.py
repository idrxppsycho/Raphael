"""
The one page the gateway shows.

It lives apart from the routing in app.py so the server file stays about
requests and the look of the page stays in one place.

The page follows the Raphael app: the same serif letterspacing and lit orb,
the same dark glass, plus a warm paper look for people whose system prefers
light mode. Its copy stays plain and human.
"""

import html
import time

STATUS_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#050d10">
<title>Raphael is online</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.35' cy='.3'%3E%3Cstop offset='0' stop-color='white'/%3E%3Cstop offset='.45' stop-color='%23f0c860'/%3E%3Cstop offset='1' stop-color='%23d98a1f'/%3E%3C/radialGradient%3E%3C/defs%3E%3Ccircle cx='16' cy='16' r='14' fill='url(%23g)'/%3E%3C/svg%3E">
<style>
:root{
  --a:#f0c860; --b:#d98a1f; --ink:#050d10;
  --glass:rgba(8,22,24,.78); --panel:rgba(8,22,24,.6); --line:rgba(240,200,96,.26);
  --text:#f8f0dc; --dim:#a9b9b0; --soft:rgba(240,200,96,.10);
  --on:#1c1000; --shadow:0 22px 60px rgba(0,0,0,.45);
  --disp:"Optima","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;
  --bgfg:rgba(0,0,0,.62);
}
@media(prefers-color-scheme:light){
  :root{
    --a:#8f4c1e; --b:#b87434; --ink:#faf5ec;
    --glass:rgba(255,253,249,.9); --panel:rgba(255,253,249,.72); --line:rgba(143,76,30,.22);
    --text:#2d2620; --dim:#6f6459; --soft:rgba(143,76,30,.07);
    --on:#fffaf2; --shadow:0 18px 44px rgba(90,70,45,.12);
    --bgfg:rgba(96,80,58,.14);
  }
}
*{box-sizing:border-box}
html,body{min-height:100%}
body{
  margin:0; background:var(--ink); color:var(--text);
  font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  display:flex; flex-direction:column; align-items:center;
  padding:38px 20px 34px; overflow-x:hidden;
}
body::after{
  content:""; position:fixed; inset:0; z-index:0; pointer-events:none;
  background:radial-gradient(ellipse at 50% 28%,transparent 40%,var(--bgfg) 100%);
}
#aura{position:fixed; inset:0; width:100%; height:100%; z-index:0; pointer-events:none; opacity:.9}
.hud{
  position:fixed; top:50%; z-index:1; writing-mode:vertical-rl;
  font:10.5px/1 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  letter-spacing:.34em; color:var(--dim); opacity:.5; white-space:nowrap; pointer-events:none;
}
.hud.l{left:8px; transform:translateY(-50%) rotate(180deg)}
.hud.r{right:8px; transform:translateY(-50%)}
@media(max-width:1000px){.hud{display:none}}

main{position:relative; z-index:2; width:min(820px,100%); min-width:0}

/* ---- top ---- */
.hero{text-align:center; margin-bottom:22px}
.orb{position:relative; width:104px; height:104px; margin:0 auto 18px}
.orb .core{
  position:absolute; inset:13px; border-radius:50%;
  background:radial-gradient(circle at 34% 28%,#fffdf2 0%,#fff0b4 12%,var(--a) 40%,var(--b) 70%,#6d3b05 100%);
  box-shadow:inset 0 -7px 20px rgba(120,60,0,.4),inset 0 9px 18px rgba(255,255,255,.45),0 0 30px rgba(240,200,96,.4),0 0 90px rgba(217,138,31,.22);
  animation:breathe 6.5s ease-in-out infinite;
}
.orb .core::after{
  content:""; position:absolute; left:17%; top:13%; width:47%; height:35%;
  border-radius:50%; filter:blur(3px); background:radial-gradient(circle,rgba(255,255,255,.9),transparent 70%);
}
.orb .ring{position:absolute; inset:0; border-radius:50%; border:1px solid var(--line); box-shadow:inset 0 0 22px var(--soft)}
.orb .ring.two{inset:-12px; border-color:var(--line); opacity:.6; animation:halo 9s ease-in-out infinite}
@keyframes breathe{0%,100%{transform:scale(1); filter:brightness(1)}50%{transform:scale(1.035); filter:brightness(1.06)}}
@keyframes halo{0%,100%{transform:scale(1); opacity:.7}50%{transform:scale(1.04); opacity:.4}}
h1{
  margin:0; font:600 clamp(24px,4.2vw,36px)/1.15 var(--disp);
  letter-spacing:.18em; word-spacing:-.06em; text-transform:uppercase; color:var(--text);
}
.lede{margin:10px auto 0; max-width:520px; color:var(--dim); font-size:14.5px}
.lede b{color:var(--text); font-weight:500}
.pill{
  display:inline-flex; align-items:center; gap:9px; margin-top:16px;
  border:1px solid var(--a); border-radius:99px; padding:5px 15px;
  font-size:11.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--a);
  background:var(--glass); box-shadow:0 0 18px var(--soft);
}
.pill .dot{width:7px; height:7px; border-radius:50%; background:var(--a); animation:blink 1.8s ease-in-out infinite}
.pill.bad{border-color:#c65360; color:#b83b4a; background:var(--glass)}
.pill.bad .dot{background:#c65360}
@keyframes blink{50%{opacity:.32}}

/* ---- shared cards ---- */
.card{
  margin-top:16px; border-radius:18px; padding:18px 20px; text-align:left;
  background:var(--glass); border:1px solid var(--line); box-shadow:var(--shadow);
  backdrop-filter:blur(9px); -webkit-backdrop-filter:blur(9px);
}
.eyebrow{font:600 10px var(--disp); letter-spacing:.24em; text-transform:uppercase; color:var(--a)}
.card h2{margin:5px 0 0; font:600 19px/1.25 var(--disp); letter-spacing:.06em; color:var(--text)}
.card p.sub{margin:6px 0 0; color:var(--dim); font-size:13.5px}

/* ---- facts ---- */
.facts{padding:4px 20px; display:grid; grid-template-columns:1fr 1fr; gap:0 28px}
.row{display:flex; justify-content:space-between; align-items:baseline; gap:14px; padding:10px 0; border-bottom:1px solid var(--line); font-size:13.5px; min-width:0}
.row span{flex:0 0 auto; color:var(--dim); font-size:10.5px; letter-spacing:.15em; text-transform:uppercase; white-space:nowrap}
.row b{flex:1 1 auto; min-width:0; font-weight:500; text-align:right; overflow-wrap:anywhere}
.ok{color:var(--a)}
.warn{color:#c65360}
@media(max-width:640px){.facts{grid-template-columns:1fr; padding:4px 18px}}

/* ---- address ---- */
.addr{margin-top:16px; text-align:left}
.addr .lbl{display:block; margin-bottom:8px; color:var(--dim); font-size:10.5px; letter-spacing:.17em; text-transform:uppercase}
.addr .box{display:flex; align-items:center; gap:8px; padding:8px 8px 8px 15px; border-radius:13px; background:var(--glass); border:1px solid var(--line); box-shadow:var(--shadow)}
.addr code{flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font:13px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; color:var(--text)}
.addr button, .btn{
  flex:none; border:0; border-radius:10px; padding:8px 16px; cursor:pointer; display:inline-block; text-decoration:none;
  background:linear-gradient(135deg,var(--a),var(--b)); color:var(--on);
  font-family:inherit; font-size:13px; font-weight:600; line-height:1.5; letter-spacing:.03em;
  box-shadow:0 6px 16px var(--soft); transition:.16s;
}
.addr button:hover, .btn:hover{filter:brightness(1.07); transform:translateY(-1px)}
.addr .hint{margin:8px 0 0; color:var(--dim); font-size:12px}

/* ---- what's new ---- */
.new-head{display:flex; justify-content:space-between; align-items:flex-end; gap:12px; flex-wrap:wrap}
.tag{font:600 10px var(--disp); letter-spacing:.12em; color:var(--a); border:1px solid var(--line); padding:5px 10px; border-radius:99px; background:var(--soft); white-space:nowrap}
.features{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin-top:14px}
.feat{border:1px solid var(--line); border-radius:14px; padding:11px 12px; background:var(--panel)}
.feat .fi{display:inline-flex; width:26px; height:26px; align-items:center; justify-content:center; border-radius:9px; color:var(--a); border:1px solid var(--line); background:var(--soft); font-size:13px; margin-bottom:7px}
.feat b{display:block; font-size:13px; font-weight:600; color:var(--text)}
.feat small{display:block; margin-top:2px; color:var(--dim); font-size:11.5px; line-height:1.45}
@media(max-width:680px){.features{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:420px){.features{grid-template-columns:1fr}}

/* ---- in the app ---- */
.inapp{display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; margin-top:14px}
.ia{border:1px solid var(--line); border-radius:14px; padding:11px 13px; background:var(--panel)}
.ia small{display:block; font-size:10px; letter-spacing:.16em; text-transform:uppercase; color:var(--dim)}
.ia b{display:block; margin-top:4px; font-size:13px; font-weight:500; line-height:1.5; color:var(--text)}
@media(max-width:560px){.inapp{grid-template-columns:1fr}}

/* ---- downloads ---- */
.dl{display:flex; gap:9px; flex-wrap:wrap; margin-top:14px}
.dl .btn.ghost{background:var(--soft); color:var(--text); border:1px solid var(--line); box-shadow:none}
.dl .btn.ghost:hover{border-color:var(--a)}
#newNote{margin:10px 0 0; color:var(--dim); font-size:12.5px; line-height:1.55; white-space:pre-line}

footer{margin-top:22px; color:var(--dim); opacity:.75; font-size:11px; letter-spacing:.22em; text-transform:uppercase; text-align:center}

@media(prefers-reduced-motion:reduce){.orb .core,.orb .ring.two,.pill .dot{animation:none}}
</style>
</head>
<body>
<canvas id="aura" aria-hidden="true"></canvas>
<div class="hud l" aria-hidden="true">RAPHAEL &middot; YOUR ASSISTANT</div>
<div class="hud r" aria-hidden="true"><span id="hudState">ONLINE</span> &middot; __VERSION__</div>

<main>
  <div class="hero">
    <div class="orb" aria-hidden="true"><div class="ring two"></div><div class="ring"></div><div class="core"></div></div>
    <h1>Raphael is online</h1>
    <p class="lede">Your assistant is awake and ready. <b>Nothing to install. Nothing to set up.</b></p>
    <div class="pill" id="status" aria-live="polite"><span class="dot"></span>Checking</div>
  </div>

  <section class="card facts" aria-label="Server">
    <div class="row"><span>Thinking with</span><b>__MODEL__</b></div>
    <div class="row"><span>App asks for</span><b>__ADVERTISE__</b></div>
    <div class="row"><span>Provider</span><b>__PROVIDER__</b></div>
    <div class="row"><span>Model key</span><b class="__KEYCLASS__">__KEY__</b></div>
    <div class="row"><span>Round trip</span><b id="rtt">&mdash;</b></div>
    <div class="row"><span>Awake for</span><b>__UPTIME__</b></div>
    <div class="row"><span>Latest app</span><b id="latestVer">__VERSION__</b></div>
    <div class="row"><span>Gateway</span><b id="latestGate">__VERSION__</b></div>
    <div class="row"><span>Backups</span><b>__BACKUPS__</b></div>
  </section>

  <div class="addr">
    <span class="lbl">Paste this in the app</span>
    <div class="box">
      <code id="url">__HOST__</code>
      <button id="copy" type="button" aria-label="Copy the address">Copy</button>
    </div>
    <p class="hint">Settings &rarr; Model server address. If you set a secret path, add it.
      Keep the address to yourself: it works as the password.</p>
  </div>

  <section class="card" aria-label="What is new">
    <div class="new-head">
      <div><div class="eyebrow">Fresh in this build</div><h2>More ways to get through your day</h2></div>
      <span class="tag" id="verTag">New in Raphael</span>
    </div>
    <p class="sub">A calm home for your day, plus the small things that make the app feel like yours.</p>
    <div class="features">
      <div class="feat"><span class="fi">&#9728;</span><b>Today, at a glance</b><small>Next up, habits, focus sessions and notes in one gentle home screen.</small></div>
      <div class="feat"><span class="fi">&#9719;</span><b>Focus timer</b><small>A 25 minute ring with short and long breaks, plus a count of today's sessions.</small></div>
      <div class="feat"><span class="fi">&#10022;</span><b>Habits</b><small>Seven day check-ins for each habit, with streaks that build quietly.</small></div>
      <div class="feat"><span class="fi">&#9998;</span><b>Journal</b><small>Pick a mood, write a few lines, and search past entries whenever you like.</small></div>
      <div class="feat"><span class="fi">&#8984;</span><b>Search everything</b><small>Press Ctrl or Cmd and K to jump to tabs, notes, memories and actions.</small></div>
      <div class="feat"><span class="fi">&#9906;</span><b>Search on every tab</b><small>Find a note, a memory, an appointment or a journal line as you type.</small></div>
      <div class="feat"><span class="fi">&#9834;</span><b>Natural voices</b><small>Ten voice choices, softer pitch and pace, and every one speaks the same friendly line.</small></div>
      <div class="feat"><span class="fi">&#8635;</span><b>Asks when unsure</b><small>If a word sounds muffled, Raphael reads it back or asks you to say it again.</small></div>
      <div class="feat"><span class="fi">&#9200;</span><b>Snooze reminders</b><small>Reminders arrive as a card with snooze buttons for five or ten more minutes.</small></div>
      <div class="feat"><span class="fi">&#8681;</span><b>Export as Markdown</b><small>Take your notes, memory, schedule, habits and journal anywhere in one file.</small></div>
      <div class="feat"><span class="fi">&#9000;</span><b>Keyboard shortcuts</b><small>Open tabs, notes and settings from the keys, and press a question mark for the full sheet.</small></div>
      <div class="feat"><span class="fi">&#9881;</span><b>Developer lab</b><small>Test spoken phrases, inspect saved data, run a self-test and reset when you need to.</small></div>
    </div>
  </section>

  <section class="card" aria-label="In the app">
    <div class="eyebrow">Inside the app</div>
    <h2>Eight tabs, each with its own feel</h2>
    <div class="inapp">
      <div class="ia"><small>Tabs</small><b>Chat, Today, Focus, Habits, Journal, Schedule, Notes, Memory</b></div>
      <div class="ia"><small>Look</small><b>Eight themes, including a softer Daylight with warm paper and calm ink</b></div>
      <div class="ia"><small>Voice</small><b>Ten casts, one default line, and a clarity check for unclear speech</b></div>
      <div class="ia"><small>Data</small><b>Notes, memory, appointments, habits, journal, focus count and chat history stay on your computer</b></div>
    </div>
    <div class="dl">
      <a class="btn" id="dlMac" href="https://github.com/idrxppsycho/Raphael/releases/latest/download/Raphael.dmg">Raphael for Mac</a>
      <a class="btn ghost" id="dlWin" href="https://github.com/idrxppsycho/Raphael/releases/latest/download/Raphael.exe">Raphael for Windows</a>
      <a class="btn ghost" id="dlSetup" href="https://github.com/idrxppsycho/Raphael/releases/latest/download/RaphaelSetup.exe">Windows setup</a>
      <a class="btn ghost" id="dlPage" href="https://github.com/idrxppsycho/Raphael/releases/latest">All releases</a>
    </div>
    <p id="newNote"></p>
  </section>

  <footer>Raphael &middot; your assistant, hosted</footer>
</main>

<script>
/* A slow aura behind the page: drifting motes and one breathing glow.
   It stops on its own for people who ask for less motion. */
(function () {
  var cv = document.getElementById('aura');
  if (!cv) return;
  var ctx = cv.getContext('2d');
  var light = window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches;
  var quiet = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var W = 0, H = 0, motes = [], t = 0;

  function spawn(anywhere) {
    return { x: Math.random() * W, y: anywhere ? Math.random() * H : H + 12, r: 0.6 + Math.random() * 1.6, s: 0.10 + Math.random() * 0.28, a: 0.05 + Math.random() * 0.16, ph: Math.random() * Math.PI * 2 };
  }
  function resize() {
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    W = cv.clientWidth; H = cv.clientHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var n = Math.max(20, Math.min(54, Math.round(W * H / 30000)));
    motes = [];
    for (var i = 0; i < n; i++) motes.push(spawn(true));
  }
  function frame(now) {
    t = now / 1000;
    ctx.clearRect(0, 0, W, H);
    var cx = W / 2, cy = Math.min(H * 0.26, 190), breathe = 1 + Math.sin(t * 0.55) * 0.05;
    var glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.5 * breathe);
    if (light) { glow.addColorStop(0, 'rgba(143,76,30,.07)'); glow.addColorStop(0.45, 'rgba(184,116,52,.035)'); glow.addColorStop(1, 'rgba(250,245,236,0)'); }
    else { glow.addColorStop(0, 'rgba(240,200,96,.12)'); glow.addColorStop(0.45, 'rgba(217,138,31,.045)'); glow.addColorStop(1, 'rgba(5,13,16,0)'); }
    ctx.fillStyle = glow; ctx.fillRect(0, 0, W, H);
    for (var i = 0; i < motes.length; i++) {
      var m = motes[i];
      if (!quiet) { m.y -= m.s; m.x += Math.sin(t * 0.5 + m.ph) * 0.12; if (m.y < -12) motes[i] = m = spawn(false); }
      var tw = 0.55 + 0.45 * Math.sin(t * 1.1 + m.ph);
      ctx.beginPath();
      ctx.fillStyle = light ? 'rgba(143,76,30,' + (m.a * 0.7 * tw).toFixed(3) + ')' : 'rgba(240,200,96,' + (m.a * tw).toFixed(3) + ')';
      ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2); ctx.fill();
    }
    if (!quiet) requestAnimationFrame(frame);
  }
  window.addEventListener('resize', function () { resize(); if (quiet) frame(0); });
  resize();
  requestAnimationFrame(frame);
})();

/* Say hello to the server and time the answer. */
(function () {
  var pill = document.getElementById('status'), rtt = document.getElementById('rtt'), hud = document.getElementById('hudState');
  if (!pill) return;
  var start = performance.now();
  fetch('__API__', { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (j) {
      var ms = Math.round(performance.now() - start);
      pill.innerHTML = '<span class="dot"></span>Online';
      if (rtt) rtt.textContent = ms + ' ms';
      var gate = document.getElementById('latestGate');
      if (gate && j && j.version) gate.textContent = j.version;
    })
    .catch(function () {
      pill.className = 'pill bad';
      pill.innerHTML = '<span class="dot"></span>Not answering';
      if (hud) hud.textContent = 'NO ANSWER';
      if (rtt) { rtt.textContent = 'no answer'; rtt.className = 'warn'; }
    });
})();

/* One click puts the address on the clipboard. */
(function () {
  var btn = document.getElementById('copy'), code = document.getElementById('url');
  if (!btn || !code) return;
  btn.addEventListener('click', function () {
    var text = code.textContent.trim();
    var done = function () { var old = btn.textContent; btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = old; }, 1400); };
    function fallback() {
      var range = document.createRange(); range.selectNode(code);
      var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
      try { document.execCommand('copy'); } catch (e) {}
      done();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  });
})();

/* Read the newest app release so the buttons and notes stay current. */
(function () {
  var api = '__API__';
  var here = api.replace(/api\/version$/, 'update.json');
  var note = document.getElementById('newNote');
  fetch(here, { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (j) {
      if (!j || !j.version) return;
      var ver = document.getElementById('latestVer'), tag = document.getElementById('verTag');
      if (ver) ver.textContent = j.version;
      if (tag) tag.textContent = 'Version ' + j.version;
      var map = { dlMac: j.mac, dlWin: j.win, dlSetup: j.win_setup, dlPage: j.page };
      Object.keys(map).forEach(function (id) { var a = document.getElementById(id); if (a && map[id]) a.href = map[id]; });
      if (note) note.textContent = j.notes ? 'What is new in ' + j.version + ': ' + j.notes : '';
    })
    .catch(function () {});
})();
</script>
</body>
</html>
"""


def human_time(seconds):
    """Turn seconds into words a person reads quickly."""
    s = int(max(0, seconds))
    if s < 60:
        return "%d second%s" % (s, "" if s == 1 else "s")
    minutes = s // 60
    if minutes < 60:
        return "%d minute%s" % (minutes, "" if minutes == 1 else "s")
    hours = minutes // 60
    if hours < 24:
        return "%d hour%s %d min" % (hours, "" if hours == 1 else "s", minutes % 60)
    days = hours // 24
    return "%d day%s %d hr" % (days, "" if days == 1 else "s", hours % 24)


def render(model, advertise, provider, key_set, uptime, url, api, version, backups="none"):
    """Fill the page with this server's facts. Every value is escaped."""
    e = html.escape
    return (
        STATUS_PAGE
        .replace("__API__", e(str(api)))
        .replace("__BACKUPS__", e(str(backups)))
        .replace("__MODEL__", e(str(model)))
        .replace("__ADVERTISE__", e(str(advertise)))
        .replace("__PROVIDER__", e(str(provider)))
        .replace("__KEY__", "set" if key_set else "missing")
        .replace("__KEYCLASS__", "ok" if key_set else "warn")
        .replace("__UPTIME__", e(human_time(uptime)))
        .replace("__HOST__", e(str(url)))
        .replace("__VERSION__", e(str(version)))
    )
